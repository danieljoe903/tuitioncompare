# Year-scoped scholarship provenance, safe to resume after partial MySQL DDL.
import django.db.models.deletion
from django.db import migrations, models
from django.db.migrations.operations.base import Operation
from django.db.migrations.state import ModelState


def _audit_model(apps):
    """Render the new audit model against the pre-migration app registry."""
    state = ModelState(
        app_label="app",
        name="ScholarshipRefreshAudit",
        fields=[
            (
                "id",
                models.BigAutoField(
                    auto_created=True,
                    primary_key=True,
                    serialize=False,
                    verbose_name="ID",
                ),
            ),
            ("academic_year", models.CharField(max_length=7)),
            (
                "status",
                models.CharField(
                    choices=[
                        ("updated", "Offer data updated"),
                        ("no_offers", "No applicable offer confirmed"),
                        ("unchanged", "Offer data unchanged"),
                        ("pending", "Evidence needs review"),
                        ("failed", "Source refresh failed"),
                    ],
                    max_length=12,
                ),
            ),
            ("source_url", models.URLField(blank=True, max_length=500)),
            ("source_sha256", models.CharField(blank=True, default="", max_length=64)),
            ("before", models.JSONField(default=dict)),
            ("after", models.JSONField(default=dict)),
            ("details", models.JSONField(default=dict)),
            ("checked_at", models.DateTimeField(auto_now_add=True)),
            (
                "scholarship",
                models.ForeignKey(
                    blank=True,
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name="refresh_audits",
                    to="app.scholarship",
                ),
            ),
            (
                "university",
                models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="scholarship_refresh_audits",
                    to="app.university",
                ),
            ),
        ],
        options={"ordering": ["-checked_at", "university_id", "academic_year"]},
    )
    return state.render(apps)


class EnsureScholarshipRefreshSchema(Operation):
    """Create/repair this migration's schema, including MySQL key collation."""

    reduces_to_sql = True
    reversible = True

    def state_forwards(self, app_label, state):
        pass

    def database_forwards(self, app_label, schema_editor, from_state, to_state):
        # SeparateDatabaseAndState invokes database ops against the prior app
        # registry. Render the new audit model from its explicit migration
        # state rather than trying to load it from that prior registry.
        apps = from_state.apps
        scholarship = apps.get_model("app", "Scholarship")
        audit = _audit_model(apps)
        connection = schema_editor.connection

        tables = set(connection.introspection.table_names())
        scholarship_table = scholarship._meta.db_table
        if scholarship_table not in tables:
            raise RuntimeError(f"Expected existing scholarship table {scholarship_table!r}.")

        def existing_columns(model):
            with connection.cursor() as cursor:
                return {
                    column.name
                    for column in connection.introspection.get_table_description(
                        cursor, model._meta.db_table
                    )
                }

        def add_field(model, field, name):
            field.set_attributes_from_name(name)
            field.model = model
            schema_editor.add_field(model, field)

        def ensure_scholarship_columns():
            existing = existing_columns(scholarship)
            definitions = {
                "academic_year": models.CharField(max_length=7, blank=True, default=""),
                "source_status": models.CharField(
                    max_length=12,
                    choices=[
                        ("legacy", "Legacy / year untracked"),
                        ("active", "Confirmed offered"),
                        ("withdrawn", "Confirmed withdrawn"),
                    ],
                    default="legacy",
                ),
                "source_sha256": models.CharField(max_length=64, blank=True, default=""),
                "source_checked_at": models.DateTimeField(null=True, blank=True),
            }
            for name, field in definitions.items():
                field.set_attributes_from_name(name)
                column = field.column
                if column not in existing:
                    add_field(scholarship, field, name)
                    existing.add(column)

        def ensure_audit_columns():
            existing = existing_columns(audit)
            for field in audit._meta.local_fields:
                if field.column not in existing:
                    was_constrained = getattr(field, "db_constraint", None)
                    try:
                        if was_constrained is not None:
                            field.db_constraint = False
                        schema_editor.add_field(audit, field)
                    finally:
                        if was_constrained is not None:
                            field.db_constraint = was_constrained
                    existing.add(field.column)

        # A previous MySQL attempt may have committed these columns before
        # failing while creating the audit table's foreign key.
        ensure_scholarship_columns()

        if audit._meta.db_table not in tables:
            if connection.vendor == "mysql":
                university_field = audit._meta.get_field("university")
                scholarship_field = audit._meta.get_field("scholarship")
                university_constraint = university_field.db_constraint
                scholarship_constraint = scholarship_field.db_constraint
                try:
                    university_field.db_constraint = False
                    scholarship_field.db_constraint = False
                    schema_editor.create_model(audit)
                finally:
                    university_field.db_constraint = university_constraint
                    scholarship_field.db_constraint = scholarship_constraint
            else:
                schema_editor.create_model(audit)
            tables.add(audit._meta.db_table)
        else:
            ensure_audit_columns()

        if connection.vendor == "mysql":
            university_field = audit._meta.get_field("university")
            quote = connection.ops.quote_name
            schema_editor.execute(
                f"ALTER TABLE {quote(audit._meta.db_table)} "
                f"MODIFY COLUMN {quote(university_field.column)} "
                "varchar(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL"
            )

            with connection.cursor() as cursor:
                constraints = connection.introspection.get_constraints(
                    cursor, audit._meta.db_table
                )
            for field_name in ("scholarship", "university"):
                field = audit._meta.get_field(field_name)
                target_table = field.target_field.model._meta.db_table
                target_column = field.target_field.column
                exists = any(
                    info.get("columns") == [field.column]
                    and info.get("foreign_key") == (target_table, target_column)
                    for info in constraints.values()
                )
                if not exists:
                    statement = schema_editor._create_fk_sql(
                        audit, field, "_fk_" + field_name
                    )
                    if statement:
                        schema_editor.execute(statement)

    def database_backwards(self, app_label, schema_editor, from_state, to_state):
        apps = from_state.apps
        scholarship = apps.get_model("app", "Scholarship")
        audit = apps.get_model("app", "ScholarshipRefreshAudit")
        connection = schema_editor.connection
        tables = set(connection.introspection.table_names())
        if audit._meta.db_table in tables:
            schema_editor.delete_model(audit)
        if scholarship._meta.db_table in tables:
            with connection.cursor() as cursor:
                existing = {
                    column.name
                    for column in connection.introspection.get_table_description(
                        cursor, scholarship._meta.db_table
                    )
                }
            for field_name in ("source_checked_at", "source_sha256", "source_status", "academic_year"):
                field = scholarship._meta.get_field(field_name)
                if field.column in existing:
                    schema_editor.remove_field(scholarship, field)

    def describe(self):
        return "Ensure year-aware scholarship fields and audit table with compatible foreign keys"


class Migration(migrations.Migration):

    dependencies = [
        ("app", "0018_depositpolicy"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[EnsureScholarshipRefreshSchema()],
            state_operations=[
                migrations.AddField(
                    model_name="scholarship",
                    name="academic_year",
                    field=models.CharField(blank=True, default="", max_length=7),
                ),
                migrations.AddField(
                    model_name="scholarship",
                    name="source_status",
                    field=models.CharField(
                        choices=[
                            ("legacy", "Legacy / year untracked"),
                            ("active", "Confirmed offered"),
                            ("withdrawn", "Confirmed withdrawn"),
                        ],
                        default="legacy",
                        max_length=12,
                    ),
                ),
                migrations.AddField(
                    model_name="scholarship",
                    name="source_sha256",
                    field=models.CharField(blank=True, default="", max_length=64),
                ),
                migrations.AddField(
                    model_name="scholarship",
                    name="source_checked_at",
                    field=models.DateTimeField(blank=True, null=True),
                ),
                migrations.CreateModel(
                    name="ScholarshipRefreshAudit",
                    fields=[
                        (
                            "id",
                            models.BigAutoField(
                                auto_created=True,
                                primary_key=True,
                                serialize=False,
                                verbose_name="ID",
                            ),
                        ),
                        ("academic_year", models.CharField(max_length=7)),
                        (
                            "status",
                            models.CharField(
                                choices=[
                                    ("updated", "Offer data updated"),
                                    ("no_offers", "No applicable offer confirmed"),
                                    ("unchanged", "Offer data unchanged"),
                                    ("pending", "Evidence needs review"),
                                    ("failed", "Source refresh failed"),
                                ],
                                max_length=12,
                            ),
                        ),
                        ("source_url", models.URLField(blank=True, max_length=500)),
                        ("source_sha256", models.CharField(blank=True, default="", max_length=64)),
                        ("before", models.JSONField(default=dict)),
                        ("after", models.JSONField(default=dict)),
                        ("details", models.JSONField(default=dict)),
                        ("checked_at", models.DateTimeField(auto_now_add=True)),
                        (
                            "scholarship",
                            models.ForeignKey(
                                blank=True,
                                null=True,
                                on_delete=django.db.models.deletion.SET_NULL,
                                related_name="refresh_audits",
                                to="app.scholarship",
                            ),
                        ),
                        (
                            "university",
                            models.ForeignKey(
                                on_delete=django.db.models.deletion.CASCADE,
                                related_name="scholarship_refresh_audits",
                                to="app.university",
                            ),
                        ),
                    ],
                    options={"ordering": ["-checked_at", "university_id", "academic_year"]},
                ),
            ],
        ),
    ]
