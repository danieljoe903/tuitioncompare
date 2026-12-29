"""Conservative tuition-award matching. No database writes or text inference."""

from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def evaluate_award(
    award,
    rule,
    context,
    fee,
    currency,
    academic_year,
    study_year,
    today=None,
):
    today = today or date.today()

    if (
        not isinstance(rule, dict)
        or rule.get("verified") is not True
        or not rule.get("source_url")
    ):
        return None, "Rules have not been verified against a source"

    if award.get("source_status") == "withdrawn":
        return None, "Scholarship was confirmed withdrawn for its recorded year"
    saved_year = award.get("academic_year")
    if saved_year and saved_year != academic_year:
        return None, "Scholarship record belongs to a different academic year"

    rules = rule.get("rules", {})

    required = {
        "benefit",
        "kind",
        "value",
        "academic_year",
        "study_years",
        "conditions",
        "award_status",
        "stacking",
        "compatible_ids",
        "percentage_basis",
        "fee_basis_confirmed",
        "evidence_complete",
    }

    if not isinstance(rules, dict) or not required.issubset(rules):
        return None, "Incomplete structured rules"

    if rules["fee_basis_confirmed"] is not True:
        return None, "Applicable tuition base has not been confirmed"
    if rules["evidence_complete"] is not True:
        return None, "Published eligibility or award amount is incomplete"

    if rules["benefit"] != "tuition":
        return None, "Award is not a tuition discount"

    if (
        not isinstance(rules["study_years"], list)
        or rules["academic_year"] != academic_year
        or study_year not in rules["study_years"]
    ):
        return None, "Award period does not match the fee period"

    if award.get("deadline") and today > award["deadline"]:
        return None, "Application deadline has passed"

    conditions = rules["conditions"]

    if not isinstance(conditions, dict):
        return None, "Conditions must be an object"

    # A rule may publish distinct amount tiers (for example, a confirmed
    # award tier or country group). Common eligibility conditions apply to
    # every tier; tier-specific conditions then select one amount.
    amount_tiers = rules.get("amount_tiers")
    selected_tier = None
    tier_pending = []
    if amount_tiers is not None:
        if not isinstance(amount_tiers, list) or not amount_tiers:
            return None, "Award amount tiers are invalid"
        for tier in amount_tiers:
            if not isinstance(tier, dict):
                return None, "Award amount tier is invalid"
            tier_conditions = tier.get("conditions", {})
            if not isinstance(tier_conditions, dict):
                return None, "Award tier conditions are invalid"
            missing = False
            matches = True
            for key, allowed in tier_conditions.items():
                if key not in context or context[key] is None:
                    missing = True
                    continue
                if not isinstance(allowed, list) or not allowed:
                    return None, f"Invalid award tier rule: {key}"
                if context[key] not in allowed:
                    matches = False
            if missing:
                tier_pending.append(tier)
            elif matches:
                if selected_tier is not None:
                    return None, "More than one award tier matches; rule needs review"
                selected_tier = tier
        if selected_tier is None:
            if tier_pending:
                missing_keys = sorted({
                    key
                    for tier in tier_pending
                    for key in tier.get("conditions", {})
                    if key not in context or context[key] is None
                })
                return None, "Eligibility fact not confirmed: " + ", ".join(missing_keys)
            return None, "No published award tier matches the supplied profile"

    # Unknown answers are never treated as confirmed eligibility.
    all_conditions = dict(conditions)
    if selected_tier:
        for key, allowed in selected_tier.get("conditions", {}).items():
            if key in all_conditions:
                all_conditions[key] = [
                    value for value in all_conditions[key] if value in allowed
                ]
            else:
                all_conditions[key] = allowed
    for key, allowed in all_conditions.items():
        if key not in context or context[key] is None:
            return None, f"Eligibility fact not confirmed: {key}"

        if not isinstance(allowed, list) or not allowed:
            return None, f"Invalid eligibility rule: {key}"

        if context[key] not in allowed:
            return None, f"Eligibility condition not met: {key}"

    if rules["award_status"] not in (
        "automatic",
        "competitive",
        "conditional",
    ):
        return None, "Unknown award status"

    if (
        rules["stacking"] not in ("exclusive", "explicit")
        or not isinstance(rules["compatible_ids"], list)
    ):
        return None, "Combination rules have not been confirmed"

    try:
        fee = Decimal(str(fee))
        amount_rule = selected_tier or rules
        kind = amount_rule.get("kind", rules["kind"])
        value = Decimal(str(amount_rule.get("value", rules["value"])))

        if (
            not fee.is_finite()
            or fee < 0
            or not value.is_finite()
            or value <= 0
        ):
            raise ValueError()

        if kind in ("fixed", "fixed_maximum"):
            if amount_rule.get("currency", rules.get("currency")) != currency:
                return None, "Award currency differs from fee currency"

            amount = value

        elif kind == "percentage":
            if (
                value > 100
                or rules["percentage_basis"] != "original_tuition"
            ):
                return None, (
                    "Percentage basis is unsupported or unconfirmed"
                )

            amount = fee * value / Decimal("100")

        else:
            return None, "Unsupported award type"

    except (InvalidOperation, ValueError, TypeError):
        return None, "Invalid award amount"

    return {
        "id": str(award["id"]),
        "name": award["name"],
        "amount": min(fee, amount),
        "status": rules["award_status"],
        "stacking": rules["stacking"],
        "compatible_ids": [
            str(value) for value in rules["compatible_ids"]
        ],
        "compatible_names": [
            str(value).strip().casefold()
            for value in rules.get("compatible_names", [])
            if str(value).strip()
        ],
        "is_maximum": kind == "fixed_maximum",
        "tier": selected_tier.get("label") if selected_tier else None,
        "max_combined_percentage": (
            Decimal(str(rules["max_combined_percentage"]))
            if rules.get("max_combined_percentage") is not None
            else None
        ),
    }, None


def select_awards(candidates, fee):
    """Select the best permitted combination of tuition awards."""

    if len(candidates) > 15:
        # Avoid exponential work for unusually large candidate lists.
        return [
            max(candidates, key=lambda candidate: candidate["amount"])
        ], True

    best = []
    best_total = Decimal("0")

    for mask in range(1, 1 << len(candidates)):
        group = [
            candidate
            for index, candidate in enumerate(candidates)
            if mask & (1 << index)
        ]

        # Every pair must explicitly permit combining with each other.
        if len(group) > 1 and any(
            first["stacking"] != "explicit"
            or second["stacking"] != "explicit"
            or not (
                second["id"] in first["compatible_ids"]
                or second["name"].casefold() in first.get("compatible_names", [])
            )
            or not (
                first["id"] in second["compatible_ids"]
                or first["name"].casefold() in second.get("compatible_names", [])
            )
            for index, first in enumerate(group)
            for second in group[index + 1:]
        ):
            continue

        total = min(
            fee,
            sum(
                (candidate["amount"] for candidate in group),
                Decimal("0"),
            ),
        )
        caps = [
            Decimal(str(candidate["max_combined_percentage"]))
            for candidate in group
            if candidate.get("max_combined_percentage") is not None
        ]
        if len(group) > 1 and caps:
            total = min(total, fee * min(caps) / Decimal("100"))

        if total > best_total:
            best = group
            best_total = total

    return best, False


def calculate_scholarships(
    tuition,
    scholarships,
    profile,
    academic_year,
    study_year,
    allow_unverified_legacy=True,
):
    fee = Decimal(str(tuition.tuition_fee))
    legacy = Decimal(str(tuition.scholarship or 0))

    if (
        not fee.is_finite()
        or fee < 0
        or not legacy.is_finite()
        or legacy < 0
    ):
        raise ValueError(
            "Tuition and stored discount must be finite "
            "non-negative amounts"
        )

    linked_id = getattr(tuition, "scholarship_source_id", None)

    context = dict(
        profile,
        course_id=str(tuition.course.course_id),
        level=tuition.course.level,
        fee_status=tuition.residency,
    )

    review = []
    notes = []
    candidates = []
    scholarships = list(scholarships)

    # Preserve unidentified stored deductions, without stacking new awards.
    if legacy > 0 and not linked_id and allow_unverified_legacy:
        discount = min(fee, legacy)

        return {
            "discount": str(discount),
            "net": str(max(Decimal("0"), fee - discount)),
            "label": (
                "Net tuition with stored discount "
                "(eligibility unverified)"
            ),
            "applied": [],
            "review": [],
            "notes": [
                "A stored discount was deducted. Its eligibility "
                "has not been verified; additional awards "
                "were not evaluated."
            ],
            "maximum_award_estimate": False,
            "academic_year": academic_year,
            "study_year": study_year,
        }

    # Linking identifies the legacy award; it must not exclude other awards.
    if linked_id and not any(
        scholarship.pk == linked_id
        for scholarship in scholarships
    ):
        notes.append(
            "The linked scholarship was not found "
            "in the candidate list."
        )

    if legacy > 0 and not linked_id and not allow_unverified_legacy:
        notes.append(
            "An unverified stored discount was excluded; "
            "only verified award rules were evaluated."
        )

    for scholarship in scholarships:
        deadline = getattr(scholarship, "deadline", None)
        if deadline and date.today() > deadline:
            continue
        if getattr(scholarship, "source_status", "active") == "withdrawn":
            continue
        try:
            rule = scholarship.calculation_rule

            rule_data = {
                "verified": rule.verified,
                "source_url": rule.source_url,
                "rules": rule.rules,
            }

        except AttributeError:
            rule_data = None

        candidate, reason = evaluate_award(
            {
                "id": scholarship.pk,
                "name": scholarship.name,
                "deadline": scholarship.deadline,
                "academic_year": getattr(scholarship, "academic_year", ""),
                "source_status": getattr(scholarship, "source_status", "legacy"),
            },
            rule_data,
            context,
            fee,
            tuition.currency,
            academic_year,
            study_year,
        )

        if candidate:
            candidates.append(candidate)
        else:
            review.append({
                "id": str(scholarship.pk),
                "reason": reason,
            })

    selected, limited = select_awards(candidates, fee)

    if limited:
        notes.append(
            "More than 15 eligible awards: "
            "selected the best single award."
        )

    raw_selected_total = sum(
        (candidate["amount"] for candidate in selected),
        Decimal("0"),
    )
    combined_caps = [
        Decimal(str(candidate["max_combined_percentage"]))
        for candidate in selected
        if candidate.get("max_combined_percentage") is not None
    ]
    combined_cap = None
    if len(selected) > 1 and combined_caps:
        combined_cap = fee * min(combined_caps) / Decimal("100")
    discount = min(fee, raw_selected_total, combined_cap or fee).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )

    applied_amounts = [candidate["amount"] for candidate in selected]
    if raw_selected_total > discount and raw_selected_total > 0:
        allocated = Decimal("0.00")
        for index, amount in enumerate(applied_amounts):
            if index == len(applied_amounts) - 1:
                applied_amounts[index] = discount - allocated
            else:
                applied_amounts[index] = (discount * amount / raw_selected_total).quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP,
                )
                allocated += applied_amounts[index]
        if combined_cap is not None:
            notes.append(
                f"Combined eligible awards were capped at {min(combined_caps):g}% of original tuition under the published rule."
            )

    maximum_estimate = any(
        candidate.get("is_maximum", False)
        for candidate in selected
    )

    estimated = any(
        candidate["status"] != "automatic"
        for candidate in selected
    )

    if maximum_estimate:
        label = (
            "Estimated net tuition if maximum scholarship awarded"
        )

        notes.append(
            "This uses the published maximum annual award, "
            "not a guaranteed deduction. The university must "
            "confirm the award and amount."
        )

    elif estimated:
        label = "Estimated net tuition if awarded"

    elif selected:
        label = "Net tuition after automatic awards"

    else:
        label = "Tuition before unconfirmed awards"

    return {
        "discount": str(discount),
        "net": str(max(Decimal("0"), fee - discount)),
        "label": label,
        "maximum_award_estimate": maximum_estimate,
        "applied": [
            {
                "id": candidate["id"],
                "name": candidate["name"],
                "amount": str(applied_amounts[index]),
                "status": candidate["status"],
                "is_maximum": candidate.get("is_maximum", False),
                "tier": candidate.get("tier"),
            }
            for index, candidate in enumerate(selected)
        ],
        "review": review,
        "notes": notes,
        "academic_year": academic_year,
        "study_year": study_year,
    }


def potential_award_projection(
    tuition,
    scholarships,
    profile,
    *,
    academic_year,
    study_year=1,
):
    """Return a non-guaranteed projection for verified, non-competitive awards.

    Unknown applicant facts can support a potential estimate, but known facts
    that fail an award condition exclude it. This projection never changes the
    confirmed discount or net tuition returned by ``calculate_scholarships``.
    Mutually exclusive awards are not stacked; the largest defensible single
    amount is returned.
    """
    fee = Decimal(str(tuition.tuition_fee))
    context = dict(
        profile,
        course_id=str(tuition.course.course_id),
        level=tuition.course.level,
        fee_status=tuition.residency,
    )
    estimates = []

    def compatible(conditions):
        if not isinstance(conditions, dict):
            return False
        for key, allowed in conditions.items():
            if not isinstance(allowed, list) or not allowed:
                return False
            value = context.get(key)
            if value is not None and value not in allowed:
                return False
        return True

    def amount_for(spec, fallback):
        try:
            kind = spec.get("kind", fallback.get("kind"))
            raw = spec.get("value", fallback.get("value"))
            if kind in {"fixed", "fixed_maximum", "fixed_max"}:
                if spec.get("currency", fallback.get("currency")) != tuition.currency:
                    return None
                value = Decimal(str(raw))
            elif kind == "percentage":
                value = fee * Decimal(str(raw)) / Decimal("100")
            else:
                return None
        except (InvalidOperation, TypeError, ValueError):
            return None
        if not value.is_finite() or value <= 0:
            return None
        return min(fee, value)

    for scholarship in scholarships:
        deadline = getattr(scholarship, "deadline", None)
        if deadline and date.today() > deadline:
            continue
        if getattr(scholarship, "source_status", "active") == "withdrawn":
            continue
        try:
            saved = scholarship.calculation_rule
            rules = saved.rules
            verified = saved.verified is True and bool(saved.source_url)
        except (AttributeError, TypeError):
            continue

        if not verified or not isinstance(rules, dict):
            continue
        if (
            rules.get("benefit") != "tuition"
            or rules.get("academic_year") != academic_year
            or getattr(scholarship, "academic_year", "") not in ("", academic_year)
            or not isinstance(rules.get("study_years"), list)
            or study_year not in rules.get("study_years", [])
            or rules.get("fee_basis_confirmed") is not True
            # Older ARU rule rows predate the explicit evidence_complete
            # marker. Their rule row is source-verified and the fee basis is
            # confirmed, so allow a *potential-only* estimate when the marker
            # is absent. Explicitly incomplete rows remain excluded.
            or rules.get("evidence_complete") is False
            or rules.get("award_status") not in {"automatic", "conditional"}
            or rules.get("award_letter_required") is True
            or rules.get("stacking") not in {"exclusive", "explicit"}
        ):
            continue

        conditions = rules.get("conditions")
        if not compatible(conditions):
            continue
        if any(
            key in conditions
            for key in ("award_letter_confirmed", "award_confirmed", "award_amount_confirmed")
        ):
            continue

        tiers = rules.get("amount_tiers")
        tier_specs = []
        if tiers is not None:
            if not isinstance(tiers, list):
                continue
            for tier in tiers:
                if not isinstance(tier, dict) or not compatible(tier.get("conditions", {})):
                    continue
                tier_specs.append(tier)
        else:
            tier_specs.append(rules)

        amounts = [
            amount
            for spec in tier_specs
            if (amount := amount_for(spec, rules)) is not None
        ]
        if amounts:
            estimates.append({
                "id": str(scholarship.pk),
                "name": scholarship.name,
                "maximum_discount": str(max(amounts)),
                "potential_net": str(max(Decimal("0"), fee - max(amounts))),
                "academic_year": academic_year,
            })

    if not estimates:
        return None
    return max(estimates, key=lambda item: Decimal(item["maximum_discount"]))
