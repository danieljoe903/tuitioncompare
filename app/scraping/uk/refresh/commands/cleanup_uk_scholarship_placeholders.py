"""Remove only confirmed parser artifacts from the December 2026 refresh runs."""

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from app.models import Scholarship, ScholarshipRule, Tuition


# Hashes and university IDs are copied from the affected run's audit report.
# No other source capture or scholarship row is in scope.
AFFECTED_SOURCE_HASHES = {
    "UK002": "a3af30d56f6647019476b0bfdc92ce1f729781a298154fa94babc2dd6ca8bb62",
    "UK005": "f24cc2f84ed5d80651fbb9be0486d54c050836df69f10d6ac67a15f4907d40c9",
    "UK006": "f5da6bac67bfc06c4142dcfe561a6038863d7d393cff809ce90b8e60fe779bb8",
    "UK008": "2380ebb2e2572a74480499a017f2910e879f3a5d970d91b424b04d0119aee205",
    "UK009": "6d3cc9de0d9a3a513264f513047e5682db5478f5bad46f8f9841a24e28bc0a95",
    # Exact source capture that incorrectly treated a Brunel page heading as an award.
    "UK015": "26488f546e9eb4d5dde3bff7d3cc9761bab5e3d1e8ac6714417f96ca882e4f18",
}
PLACEHOLDER_TYPE = "Tuition award - review required"
PLACEHOLDER_VALUE = "Amount needs review"
PLACEHOLDER_RULE_VALUE = "0.00"
FALSE_HEADING_ROWS = {
    "Scholarship amount": "20%",
    "Scholarship amount:": "10%",
}


def _is_target(award):
    expected_hash = AFFECTED_SOURCE_HASHES.get(award.university_id)
    if not expected_hash:
        return False
    if award.source_sha256 != expected_hash or award.source_status != "active":
        return False
    if award.award_type == PLACEHOLDER_TYPE and award.award_value == PLACEHOLDER_VALUE:
        return award.academic_year in {"2026/27", "2027/28"}
    return bool(
        award.university_id == "UK008"
        and award.academic_year == "2026/27"
        and award.name in FALSE_HEADING_ROWS
        and award.award_type == "Tuition fee discount"
        and award.award_value == FALSE_HEADING_ROWS[award.name]
    ) or bool(
        award.university_id == "UK015"
        and award.pk == 350
        and award.academic_year == "2027/28"
        and award.name == "Award details"
        and award.level == "PG"
        and award.award_type == "Tuition fee discount"
        and award.award_value == "£6000 maximum"
        and award.currency == "GBP"
    )


def _assert_safe(award):
    if not _is_target(award):
        raise CommandError(
            f"Safety check failed for scholarship {award.pk} ({award.name}); no records were deleted."
        )
    rule = ScholarshipRule.objects.filter(scholarship=award).first()
    if (
        rule is None
        or rule.verified
        or not isinstance(rule.rules, dict)
        or rule.rules.get("evidence_complete") is not False
    ):
        raise CommandError(
            f"Rule safety check failed for scholarship {award.pk} ({award.name}); no records were deleted."
        )
    if award.award_value == PLACEHOLDER_VALUE and str(rule.rules.get("value")) != PLACEHOLDER_RULE_VALUE:
        raise CommandError(
            f"Placeholder amount check failed for scholarship {award.pk}; no records were deleted."
        )
    if Tuition.objects.filter(scholarship_source=award).exists():
        raise CommandError(
            f"Scholarship {award.pk} is linked to tuition; no records were deleted."
        )


class Command(BaseCommand):
    help = "Safely remove exact placeholder rows and two generic heading artifacts from the 2026-12-17 parser regression."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Delete only the strictly matched parser artifacts.")

    def handle(self, *args, **options):
        matches = []
        for university_id, source_hash in AFFECTED_SOURCE_HASHES.items():
            query = Scholarship.objects.filter(
                university_id=university_id,
                academic_year__in=("2026/27", "2027/28"),
                source_status="active",
                source_sha256=source_hash,
            )
            matches.extend(query.filter(
                award_type=PLACEHOLDER_TYPE,
                award_value=PLACEHOLDER_VALUE,
            ).order_by("pk"))
            if university_id == "UK008":
                for name, amount in FALSE_HEADING_ROWS.items():
                    matches.extend(query.filter(
                        academic_year="2026/27",
                        name=name,
                        award_type="Tuition fee discount",
                        award_value=amount,
                    ).order_by("pk"))
            if university_id == "UK015":
                matches.extend(query.filter(
                    pk=350,
                    academic_year="2027/28",
                    name="Award details",
                    level="PG",
                    award_type="Tuition fee discount",
                    award_value="£6000 maximum",
                    currency="GBP",
                ).order_by("pk"))
        matches = list({award.pk: award for award in matches}.values())

        if not matches:
            self.stdout.write("No known parser artifacts found; nothing to remove.")
            return

        for award in matches:
            _assert_safe(award)

        self.stdout.write(f"Matched {len(matches)} exact parser artifacts in {len({row.university_id for row in matches})} universities:")
        for award in matches:
            self.stdout.write(f"{award.university_id} | {award.pk} | {award.academic_year} | {award.name}")

        if not options["apply"]:
            self.stdout.write("Dry run only; no database changes made. Re-run with --apply after reviewing the exact rows.")
            return

        with transaction.atomic():
            # Re-lock and re-check the exact matched rows before deletion.
            locked = list(Scholarship.objects.select_for_update().filter(
                pk__in=[row.pk for row in matches],
            ).order_by("pk"))
            if len(locked) != len(matches):
                raise CommandError("Matched rows changed during cleanup; nothing was deleted.")
            for award in locked:
                _assert_safe(award)
            Scholarship.objects.filter(pk__in=[row.pk for row in locked]).delete()

        self.stdout.write(f"Removed {len(locked)} exact parser artifact rows. Refresh audit entries are retained.")
