"""Apply year-scoped scholarship snapshots from university-local adapters.

Adapters must extract and normalize official-page evidence. This module owns
the shared validation, persistence, audit, and safe deduction rules.
"""

import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit

from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone as django_timezone

from app.models import (
    Course,
    Scholarship,
    ScholarshipRefreshAudit,
    ScholarshipRule,
    Tuition,
    University,
)


RULE_KEYS = {
    "benefit", "kind", "value", "academic_year", "study_years",
    "conditions", "award_status", "stacking", "compatible_ids",
    "percentage_basis", "fee_basis_confirmed", "currency",
    "evidence_complete",
}
YEAR_PATTERN = re.compile(r"^20\d{2}/\d{2}$")
HASH_PATTERN = re.compile(r"^[a-f0-9]{64}$")


class ScholarshipEvidenceError(ValueError):
    """A scholarship snapshot is incomplete or unsafe to apply."""


def _official_host(website):
    value = website if "://" in website else "https://" + website
    return (urlsplit(value).hostname or "").lower().removeprefix("www.")


def _check_source(university, source_url, source_sha256):
    parts = urlsplit(source_url or "")
    official = _official_host(university.website or "")
    source_host = (parts.hostname or "").lower().removeprefix("www.")
    if (
        parts.scheme != "https"
        or not official
        or not source_host
        or (source_host != official and not source_host.endswith("." + official))
        or parts.username
        or parts.password
        or parts.port not in (None, 443)
    ):
        raise ScholarshipEvidenceError("Scholarship source is not on the university's official HTTPS domain.")
    if not HASH_PATTERN.fullmatch(str(source_sha256 or "")):
        raise ScholarshipEvidenceError("Snapshot must include the SHA-256 of the source content.")


def _is_official_offer_url(university, url):
    parts = urlsplit(url or "")
    official = _official_host(university.website or "")
    host = (parts.hostname or "").lower().removeprefix("www.")
    return bool(
        parts.scheme == "https"
        and official
        and host
        and (host == official or host.endswith("." + official))
        and not parts.username
        and not parts.password
        and parts.port in (None, 443)
    )


def _valid_rule(rules, academic_year, currency):
    if not isinstance(rules, dict) or not RULE_KEYS.issubset(rules):
        return False
    valid = bool(
        rules.get("benefit") == "tuition"
        and rules.get("academic_year") == academic_year
        and rules.get("currency") == currency
        and rules.get("fee_basis_confirmed") is True
        and rules.get("evidence_complete") is True
        and isinstance(rules.get("conditions"), dict)
        and isinstance(rules.get("study_years"), list)
        and bool(rules.get("study_years"))
        and all(isinstance(year, int) and year > 0 for year in rules.get("study_years", []))
        and rules.get("award_status") in {"automatic", "competitive", "conditional"}
        and rules.get("stacking") in {"exclusive", "explicit"}
        and isinstance(rules.get("compatible_ids"), list)
        and isinstance(rules.get("compatible_names", []), list)
        and all(isinstance(value, str) and value.strip() for value in rules.get("compatible_names", []))
        and rules.get("kind") in {"fixed", "fixed_maximum", "percentage"}
    )
    if not valid:
        return False
    supported_conditions = {
        "fee_status", "level", "course_id", "country", "nationality",
        "study_mode", "new_student", "new_entrant", "self_funded",
        "external_funding", "full_time", "offer_received",
        "applied_by_deadline", "academic_conditions_met", "entry_year",
        "award_letter_confirmed", "deposit_paid_by_deadline",
        "award_confirmed", "award_amount_confirmed", "ibdp_30_points",
        "registration_conditions_met", "bcu_graduate_eligible_award",
        "bcu_first_eligible_postgraduate_enrolment",
        "bcu_graduated_2012_or_later", "bcu_course_eligible",
        "abertay_region_eligible", "abertay_turkiye_domicile_or_nationality",
        "abertay_turkiye_qualification_confirmed",
        "pg_2_1_equivalent_met", "brunel_bursary_qualification_confirmed",
        "aber_subject_group", "aber_degree_band", "aber_course_eligible",
        "aru_alumnus", "aru_student_finance_eligible", "aru_course_excluded",
        "aru_external_fee_discount", "aru_social_work_nhs_bursary",
        "aru_mba_scholarship", "aru_course_type", "aru_pg_taught_2_2_met",
        "aru_qualifying_previous_award", "aru_first_semester",
        "aru_alumni_award_confirmed",
        "aberystwyth_graduated_2027", "aberystwyth_grade_2_2_or_above",
        "aberystwyth_staff_candidate", "aber_grad_course_eligible",
    }
    conditions = rules.get("conditions", {})
    if (
        not conditions
        or not set(conditions).issubset(supported_conditions)
        or any(
            not isinstance(allowed, list)
            or not allowed
            or any(not isinstance(value, (str, int, bool)) for value in allowed)
            for allowed in conditions.values()
        )
    ):
        return False
    try:
        value = _money(rules.get("value"))
    except ScholarshipEvidenceError:
        return False
    if value <= 0:
        return False
    if rules["kind"] == "percentage" and (
        rules.get("percentage_basis") != "original_tuition" or value > Decimal("100")
    ):
        return False
    tiers = rules.get("amount_tiers")
    if tiers is not None:
        if not isinstance(tiers, list) or not tiers:
            return False
        for tier in tiers:
            if (
                not isinstance(tier, dict)
                or tier.get("kind") not in {"fixed", "fixed_maximum", "percentage"}
                or not isinstance(tier.get("conditions"), dict)
                or not tier["conditions"]
                or not set(tier["conditions"]).issubset(supported_conditions)
                or any(
                    not isinstance(allowed, list)
                    or not allowed
                    or any(not isinstance(item, (str, int, bool)) for item in allowed)
                    for allowed in tier["conditions"].values()
                )
            ):
                return False
            try:
                tier_value = _money(tier.get("value"))
            except ScholarshipEvidenceError:
                return False
            if tier_value <= 0:
                return False
            if tier["kind"] == "percentage" and (
                tier_value > Decimal("100")
                or tier.get("percentage_basis", rules["percentage_basis"]) != "original_tuition"
            ):
                return False
    if "max_combined_percentage" in rules:
        try:
            combined_cap = Decimal(str(rules["max_combined_percentage"]))
        except (InvalidOperation, ValueError, TypeError):
            return False
        if not combined_cap.is_finite() or not Decimal("0") < combined_cap <= Decimal("100"):
            return False
    return True


def _money(value):
    try:
        amount = Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError, TypeError):
        raise ScholarshipEvidenceError("Award amount is not a valid decimal amount.")
    if not amount.is_finite() or amount < 0:
        raise ScholarshipEvidenceError("Award amount must be finite and non-negative.")
    return amount


def _award_state(award):
    return {
        "name": award.name,
        "level": award.level,
        "award_type": award.award_type,
        "award_value": award.award_value,
        "currency": award.currency,
        "academic_year": award.academic_year,
        "source_status": award.source_status,
        "source_sha256": award.source_sha256,
    }


def _audit(university, academic_year, status, source_url="", source_sha256="", *, scholarship=None, before=None, after=None, details=None):
    return ScholarshipRefreshAudit.objects.create(
        university=university,
        scholarship=scholarship,
        academic_year=academic_year,
        status=status,
        source_url=source_url or "",
        source_sha256=source_sha256 or "",
        before=before or {},
        after=after or {},
        details=details or {},
    )


def _save_guaranteed_deductions(university, academic_year, scholarship, offer, source_url, source_sha256):
    changed = []
    pending = []
    for row in offer.get("guaranteed_deductions", []):
        try:
            course_id = str(row["course_id"])
            residency = row["residency"]
            amount = _money(row["amount"])
            if residency not in {"HOME", "EU", "INTL"}:
                raise ScholarshipEvidenceError("Unsupported residency scope.")
            course = Course.objects.get(pk=course_id, university=university)
            tuition = Tuition.objects.select_for_update().get(course=course, residency=residency)
            if not (offer.get("rules") or {}).get("award_status") == "automatic":
                raise ScholarshipEvidenceError("Only automatic awards can update a universal tuition deduction.")
            rules = offer.get("rules") or {}
            conditions = rules.get("conditions") or {}
            if (
                rules.get("kind") != "fixed"
                or not isinstance(conditions, dict)
                or not set(conditions).issubset({"level", "fee_status", "course_id"})
                or (conditions.get("level") and course.level not in conditions["level"])
                or (conditions.get("fee_status") and residency not in conditions["fee_status"])
                or (conditions.get("course_id") and course_id not in {str(value) for value in conditions["course_id"]})
            ):
                raise ScholarshipEvidenceError("A universal deduction must be fixed and unconditional.")
            if rules.get("academic_year") != academic_year:
                raise ScholarshipEvidenceError("Deduction rule does not match the tuition year.")
            if _money(rules.get("value")) != amount or rules.get("currency") != offer["currency"]:
                raise ScholarshipEvidenceError("Deduction amount or currency does not match its verified award rule.")
            if tuition.currency != offer["currency"]:
                raise ScholarshipEvidenceError("Scholarship and tuition currencies differ.")
            if amount > Decimal(str(tuition.tuition_fee)):
                raise ScholarshipEvidenceError("Deduction exceeds the saved tuition fee.")
            if tuition.scholarship_source_id and tuition.scholarship_source_id != scholarship.pk:
                old_source = tuition.scholarship_source
                if old_source.name != scholarship.name or old_source.university_id != university.pk:
                    raise ScholarshipEvidenceError("Tuition already links to a different scholarship; refusing to overwrite it.")
            elif tuition.scholarship and not tuition.scholarship_source_id:
                raise ScholarshipEvidenceError("A legacy deduction has no linked scholarship; manual reconciliation is required.")

            before = {
                "scholarship": str(tuition.scholarship),
                "net_tuition_fee": str(tuition.net_tuition_fee),
                "scholarship_source_id": tuition.scholarship_source_id,
            }
            if Decimal(str(tuition.scholarship)) != amount or tuition.scholarship_source_id != scholarship.pk:
                tuition.scholarship = amount
                tuition.scholarship_source = scholarship
                tuition.save(update_fields=["scholarship", "scholarship_source"])
                after = {
                    "scholarship": str(tuition.scholarship),
                    "net_tuition_fee": str(tuition.net_tuition_fee),
                    "scholarship_source_id": scholarship.pk,
                }
                _audit(
                    university, academic_year, "updated", source_url, source_sha256,
                    scholarship=scholarship, before=before, after=after,
                    details={"course_id": course_id, "residency": residency, "kind": "guaranteed_deduction"},
                )
                changed.append({"course_id": course_id, "residency": residency, "before": before, "after": after})
        except (KeyError, Course.DoesNotExist, Tuition.DoesNotExist, ObjectDoesNotExist, ScholarshipEvidenceError) as exc:
            pending.append({"course_id": row.get("course_id"), "residency": row.get("residency"), "reason": str(exc)})
    return changed, pending


def _clear_confirmed_zero_scope(university, academic_year, snapshot, source_url, source_sha256):
    changed = []
    pending = []
    for row in snapshot.get("confirmed_zero_scope", []):
        try:
            course_id = str(row["course_id"])
            residency = row["residency"]
            prior_award_name = str(row["prior_award_name"])
            course = Course.objects.get(pk=course_id, university=university)
            tuition = Tuition.objects.select_for_update().get(course=course, residency=residency)
            if not tuition.scholarship:
                continue
            linked = tuition.scholarship_source
            if linked is None or linked.name != prior_award_name or linked.university_id != university.pk:
                raise ScholarshipEvidenceError("Existing deduction is not linked to the confirmed withdrawn award.")
            before = {"scholarship": str(tuition.scholarship), "scholarship_source_id": linked.pk}
            tuition.scholarship = Decimal("0.00")
            tuition.scholarship_source = None
            tuition.save(update_fields=["scholarship", "scholarship_source"])
            after = {"scholarship": "0.00", "net_tuition_fee": str(tuition.net_tuition_fee), "scholarship_source_id": None}
            _audit(
                university, academic_year, "updated", source_url, source_sha256,
                scholarship=linked, before=before, after=after,
                details={"course_id": course_id, "residency": residency, "kind": "confirmed_zero_deduction"},
            )
            changed.append({"course_id": course_id, "residency": residency, "before": before, "after": after})
        except (KeyError, Course.DoesNotExist, Tuition.DoesNotExist, ScholarshipEvidenceError) as exc:
            pending.append({"course_id": row.get("course_id"), "residency": row.get("residency"), "reason": str(exc)})
    return changed, pending


def _clear_linked_deductions(university, academic_year, award, source_url, source_sha256):
    changed = []
    rows = Tuition.objects.select_for_update().filter(
        course__university=university,
        scholarship_source=award,
    )
    for tuition in rows:
        before = {
            "course_id": tuition.course_id,
            "residency": tuition.residency,
            "scholarship": str(tuition.scholarship),
            "net_tuition_fee": str(tuition.net_tuition_fee),
            "scholarship_source_id": award.pk,
        }
        tuition.scholarship = Decimal("0.00")
        tuition.scholarship_source = None
        tuition.save(update_fields=["scholarship", "scholarship_source"])
        after = {
            "course_id": tuition.course_id,
            "residency": tuition.residency,
            "scholarship": "0.00",
            "net_tuition_fee": str(tuition.net_tuition_fee),
            "scholarship_source_id": None,
        }
        _audit(
            university, academic_year, "updated", source_url, source_sha256,
            scholarship=award, before=before, after=after,
            details={"kind": "clear_deduction_linked_to_confirmed_unavailable_award"},
        )
        changed.append({"course_id": tuition.course_id, "residency": tuition.residency, "before": before, "after": after})
    return changed


def _mark_withdrawn(university, academic_year, withdrawn_offers, source_url, source_sha256):
    changed = []
    pending = []
    for item in withdrawn_offers:
        try:
            name = str(item["name"]).strip()
            level = item["level"]
            rows = list(Scholarship.objects.select_for_update().filter(
                university=university,
                name__iexact=name,
                level=level,
                academic_year=academic_year,
                source_status="active",
            ))
            if len(rows) != 1:
                raise ScholarshipEvidenceError("Confirmed withdrawn award did not map to exactly one saved year-specific row.")
            award = rows[0]
            before = _award_state(award)
            award.source_status = "withdrawn"
            award.source_sha256 = source_sha256
            award.source_checked_at = django_timezone.now()
            award.save(update_fields=["source_status", "source_sha256", "source_checked_at"])
            ScholarshipRule.objects.filter(scholarship=award).update(verified=False)
            after = _award_state(award)
            _audit(
                university, academic_year, "updated", source_url, source_sha256,
                scholarship=award, before=before, after=after,
                details={"reason": "Official source explicitly confirms withdrawal."},
            )
            changed.append({"scholarship_id": award.pk, "name": name, "before": before, "after": after})
            changed.extend(_clear_linked_deductions(
                university, academic_year, award, source_url, source_sha256,
            ))
        except (KeyError, ScholarshipEvidenceError) as exc:
            pending.append({"name": item.get("name"), "reason": str(exc)})
    return changed, pending


def apply_snapshot(snapshot, *, expected_university_id, expected_academic_year):
    """Validate and apply a normalized snapshot returned by one folder adapter.

    Supported snapshot statuses are ``offers_confirmed`` and
    ``no_offers_confirmed``. Adapters must return official-source URLs and a
    SHA-256, and must scope any direct deduction or confirmed-zero change to
    exact course/residency pairs.
    """
    if not isinstance(snapshot, dict):
        raise ScholarshipEvidenceError("Adapter result must be an object.")
    if snapshot.get("schema_version") != 1:
        raise ScholarshipEvidenceError("Unsupported scholarship snapshot schema.")
    if snapshot.get("university_id") != expected_university_id:
        raise ScholarshipEvidenceError("Snapshot university identifier mismatch.")
    if snapshot.get("academic_year") != expected_academic_year or not YEAR_PATTERN.fullmatch(expected_academic_year):
        raise ScholarshipEvidenceError("Snapshot academic year mismatch or invalid year.")

    university = University.objects.get(pk=expected_university_id)
    source_url = snapshot.get("source_url", "")
    source_sha256 = snapshot.get("source_sha256", "")
    _check_source(university, source_url, source_sha256)
    status = snapshot.get("status")
    if status not in {"offers_confirmed", "no_offers_confirmed"}:
        raise ScholarshipEvidenceError("Source did not confirm either offers or no applicable offers.")

    updates = []
    pending = []
    for source_issue in snapshot.get("pending_sources", []):
        if not isinstance(source_issue, dict) or not source_issue.get("url"):
            pending.append({"reason": "A scholarship source fetch failure was missing its URL."})
            continue
        source_issue_url = str(source_issue["url"])
        if not _is_official_offer_url(university, source_issue_url):
            pending.append({
                "reason": "A failed scholarship source URL is outside the university's official HTTPS domain."
            })
            continue
        pending.append({
            "academic_year": expected_academic_year,
            "source_url": source_issue_url,
            "reason": str(source_issue.get("reason", "Official scholarship source could not be fetched.")),
        })
    if status == "offers_confirmed":
        offers = snapshot.get("offers")
        unresolved_offers = snapshot.get("pending_offers", [])
        if (
            not isinstance(offers, list)
            or not isinstance(unresolved_offers, list)
            or (not offers and not unresolved_offers and not snapshot.get("pending_sources"))
        ):
            raise ScholarshipEvidenceError("An offers-confirmed snapshot must contain an offer or an explicitly pending award.")
        seen = set()
        for offer in offers:
            required = {"name", "level", "award_type", "award_value", "currency", "eligibility", "url", "rules"}
            if not isinstance(offer, dict) or not required.issubset(offer):
                pending.append({"reason": "Offer is missing required normalized fields."})
                continue
            name = str(offer["name"]).strip()
            level = offer["level"]
            currency = str(offer["currency"]).upper()
            key = (name.casefold(), level)
            if not name or level not in {"UG", "PG", "TOPUP", "MRES"} or currency not in {"GBP", "EUR", "USD"} or key in seen:
                pending.append({"name": name, "reason": "Offer identity, level, currency, or uniqueness check failed."})
                continue
            if not _is_official_offer_url(university, str(offer["url"])):
                pending.append({"name": name, "reason": "Offer source is outside the university's official HTTPS domain."})
                continue
            seen.add(key)

            matches = list(Scholarship.objects.select_for_update().filter(
                university=university, name__iexact=name, level=level, academic_year=expected_academic_year,
            ))
            if len(matches) > 1:
                pending.append({"name": name, "reason": "Duplicate year-specific scholarship rows require reconciliation."})
                continue
            award = matches[0] if matches else Scholarship(university=university, name=name, level=level, academic_year=expected_academic_year)
            before = _award_state(award) if award.pk else {}
            award.award_type = str(offer["award_type"])
            award.award_value = str(offer["award_value"])
            award.currency = currency
            award.eligibility = str(offer["eligibility"])
            award.requirements = str(offer.get("requirements", ""))
            award.description = str(offer.get("description", ""))
            award.deadline = offer.get("deadline")
            award.url = str(offer["url"])
            award.academic_year = expected_academic_year
            award.source_status = "active"
            previous_hash = award.source_sha256
            award.source_sha256 = source_sha256
            award.source_checked_at = django_timezone.now()
            award.save()

            rules = offer.get("rules")
            verified = _valid_rule(rules, expected_academic_year, currency)
            if verified:
                ScholarshipRule.objects.update_or_create(
                    scholarship=award,
                    defaults={"verified": True, "rules": rules, "source_url": str(offer["url"]), "reviewed_at": datetime.now(timezone.utc)},
                )
            else:
                saved_rule = ScholarshipRule.objects.select_for_update().filter(scholarship=award).first()
                if saved_rule is None:
                    ScholarshipRule.objects.create(
                        scholarship=award,
                        verified=False,
                        rules=rules if isinstance(rules, dict) else {},
                        source_url=str(offer["url"]),
                    )
                elif previous_hash and previous_hash != source_sha256:
                    # The official page changed, but the adapter could not
                    # confirm the complete updated rule. Keep the old rule
                    # for audit context while preventing it from being used.
                    saved_rule.verified = False
                    saved_rule.source_url = str(offer["url"])
                    saved_rule.reviewed_at = None
                    saved_rule.save(update_fields=["verified", "source_url", "reviewed_at"])
                pending.append({"name": name, "reason": "Published offer saved, but its eligibility/rate rules are incomplete; no universal deduction was applied."})

            after = _award_state(award)
            changed = before != after
            _audit(
                university, expected_academic_year, "updated" if changed else "unchanged", str(offer["url"]), source_sha256,
                scholarship=award, before=before, after=after,
                details={"rules_verified": verified},
            )
            if changed:
                updates.append({"scholarship_id": award.pk, "name": name, "before": before, "after": after})

            if verified:
                changed_fees, fee_pending = _save_guaranteed_deductions(
                    university, expected_academic_year, award, offer, str(offer["url"]), source_sha256,
                )
                updates.extend(changed_fees)
                pending.extend(fee_pending)

        for unresolved in unresolved_offers:
            if not isinstance(unresolved, dict) or not unresolved.get("name"):
                pending.append({"reason": "Unresolved award is missing its name."})
                continue
            if not _is_official_offer_url(university, str(unresolved.get("url", ""))):
                pending.append({
                    "name": str(unresolved.get("name", "")),
                    "reason": "Unresolved award source is outside the university's official HTTPS domain.",
                })
                continue
            pending.append({
                "name": str(unresolved["name"]),
                "academic_year": expected_academic_year,
                "reason": str(unresolved.get(
                    "reason",
                    "Published terms could not be mapped to a complete award rule.",
                )),
                "source_url": str(unresolved["url"]),
            })

        withdrawn, withdrawn_pending = _mark_withdrawn(
            university,
            expected_academic_year,
            snapshot.get("withdrawn_offers", []),
            source_url,
            source_sha256,
        )
        updates.extend(withdrawn)
        pending.extend(withdrawn_pending)

        # A source page omitting a previously active award is not proof that
        # the university withdrew it. Keep it active for its saved year but
        # surface the mismatch so stale awards are never silently treated as
        # freshly confirmed.
        represented = {str(item.get("name", "")).casefold() for item in offers}
        represented.update(str(item.get("name", "")).casefold() for item in snapshot.get("withdrawn_offers", []))
        unrepresented = Scholarship.objects.filter(
            university=university,
            academic_year=expected_academic_year,
            source_status="active",
        ).exclude(name__in=[item.get("name", "") for item in offers])
        for award in unrepresented:
            if award.name.casefold() not in represented:
                pending.append({
                    "name": award.name,
                    "reason": "Previously active award was not found in the refreshed official pages; withdrawal is unconfirmed, so the saved record was left unchanged.",
                })

        result_status = "partial" if pending else ("updated" if updates else "unchanged")
    else:
        if snapshot.get("offers") not in (None, []):
            raise ScholarshipEvidenceError("No-offers-confirmed snapshot cannot include offers.")
        zero_changes, zero_pending = _clear_confirmed_zero_scope(
            university, expected_academic_year, snapshot, source_url, source_sha256,
        )
        updates.extend(zero_changes)
        pending.extend(zero_pending)
        active_rows = list(Scholarship.objects.select_for_update().filter(
            university=university,
            academic_year=expected_academic_year,
            source_status="active",
        ))
        for award in active_rows:
            before = _award_state(award)
            award.source_status = "withdrawn"
            award.source_sha256 = source_sha256
            award.source_checked_at = django_timezone.now()
            award.save(update_fields=["source_status", "source_sha256", "source_checked_at"])
            ScholarshipRule.objects.filter(scholarship=award).update(verified=False)
            after = _award_state(award)
            updates.append({"scholarship_id": award.pk, "name": award.name, "before": before, "after": after})
            _audit(
                university, expected_academic_year, "updated", source_url, source_sha256,
                scholarship=award, before=before, after=after,
                details={"reason": "Official source explicitly confirms no offers for this academic year."},
            )
            linked_changes = _clear_linked_deductions(
                university, expected_academic_year, award, source_url, source_sha256,
            )
            updates.extend(linked_changes)
        _audit(
            university, expected_academic_year, "no_offers", source_url, source_sha256,
            details={"confirmed_zero_scope_count": len(snapshot.get("confirmed_zero_scope", []))},
        )
        result_status = "partial" if pending else ("updated" if updates else "unchanged")

    return {
        "status": result_status,
        "academic_year": expected_academic_year,
        "source_url": source_url,
        "source_sha256": source_sha256,
        "updated": updates,
        "pending": pending,
        "database_changed": bool(updates),
    }
