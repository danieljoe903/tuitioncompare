"""Strict comparison evidence for City St George's verified imports.

Older guarded UK020 import batches predate ``TuitionSource`` and stored only
the fee row. This module supplies the missing provenance from the exact routes
that were reviewed and imported. It does not authorize other UK020 records.
"""

from decimal import Decimal, InvalidOperation
from types import SimpleNamespace


# Explicitly applied UK020 records. The amount and official route URL are the
# reviewed values in the university's guarded import batch files.
REVIEWED_INTERNATIONAL_FEES = {
    "C_UK020_01": ("Business Management BSc (Hons)", "https://www.bayes.citystgeorges.ac.uk/study/undergraduate/courses/business-management/2027", "28840.00", "September"),
    "C_UK020_02": ("Accounting and Finance BSc (Hons)", "https://www.bayes.citystgeorges.ac.uk/study/undergraduate/courses/accounting-and-finance/2027", "28840.00", "September"),
    "C_UK020_37": ("Banking and International Finance MSc", "https://www.bayes.citystgeorges.ac.uk/study/masters/courses/banking-and-international-finance/2027", "31000.00", "September"),
    "C_UK020_38": ("Actuarial Science MSc", "https://www.bayes.citystgeorges.ac.uk/study/masters/courses/actuarial-science/2027", "26500.00", "September"),
    "C_UK020_41": ("Physiotherapy (Pre-registration) MSc", "https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/physiotherapy", "21120.00", "August"),
    "C_UK020_43": ("Artificial Intelligence MSc", "https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/artificial-intelligence/2027", "20350.00", "September"),
    "C_UK020_49": ("PhD in Management, Marketing and Operations Management", "https://www.bayes.citystgeorges.ac.uk/study/phd/management", "13300.00", "October"),
    "C_UK020_51": ("Actuarial Management MSc", "https://www.bayes.citystgeorges.ac.uk/study/masters/courses/actuarial-management/2027", "26500.00", "September"),
    "C_UK020_84": ("BSc (Hons) Computer Science with Games Technology", "https://www.citystgeorges.ac.uk/prospective-students/courses/undergraduate/computer-science-with-games-technology", "23360.00", "September"),
    "C_UK020_85": ("MSci (Hons) Computer Science", "https://www.citystgeorges.ac.uk/prospective-students/courses/undergraduate/computer-science-msci/2027", "23360.00", "September"),
    "C_UK020_86": ("MSci (Hons) Computer Science with Games Technology", "https://www.citystgeorges.ac.uk/prospective-students/courses/undergraduate/computer-science-with-games-technology-msci/2027", "23360.00", "September"),
    "C_UK020_87": ("MSci (Hons) Computer Science with Cyber Security", "https://www.citystgeorges.ac.uk/prospective-students/courses/undergraduate/computer-science-with-cyber-security", "23360.00", "September"),
    "C_UK020_88": ("MSci (Hons) Data Science", "https://www.citystgeorges.ac.uk/prospective-students/courses/undergraduate/data-science/2027", "23150.00", "September"),
    "C_UK020_89": ("BSc (Hons) Mathematics with Data Science", "https://www.citystgeorges.ac.uk/prospective-students/courses/undergraduate/mathematics-with-data-science/2027", "23150.00", "September"),
    "C_UK020_90": ("MSci (Hons) Mathematics", "https://www.citystgeorges.ac.uk/prospective-students/courses/undergraduate/mathematics-msci", "23150.00", "September"),
    "C_UK020_91": ("BMid (Hons) Midwifery", "https://www.citystgeorges.ac.uk/prospective-students/courses/undergraduate/midwifery/2027", "31940.00", "September"),
    "C_UK020_92": ("BSc (Hons) Paramedic Science", "https://www.citystgeorges.ac.uk/prospective-students/courses/undergraduate/paramedic-science/2027", "21330.00", "September"),
    "C_UK020_99": ("BA (Hons) Media and Communications", "https://www.citystgeorges.ac.uk/prospective-students/courses/undergraduate/media-communications/2027", "20380.00", "September"),
    "C_UK020_126": ("Energy, Trade and Finance MSc", "https://www.bayes.citystgeorges.ac.uk/study/masters/courses/energy-trade-and-finance/2027", "32500.00", "September"),
    "C_UK020_127": ("International Business MSc", "https://www.bayes.citystgeorges.ac.uk/study/masters/courses/international-business/2027", "31000.00", "September"),
    "C_UK020_128": ("Management MSc", "https://www.bayes.citystgeorges.ac.uk/study/masters/courses/management/2027", "33500.00", "September"),
    "C_UK020_130": ("Marketing Strategy and Consumer Insights MSc", "https://www.bayes.citystgeorges.ac.uk/study/masters/courses/marketing-strategy-and-consumer-insights/2027", "32500.00", "September"),
    "C_UK020_131": ("Shipping, Trade and Finance MSc", "https://www.bayes.citystgeorges.ac.uk/study/masters/courses/shipping-trade-and-finance/2027", "32500.00", "September"),
    "C_UK020_136": ("Clinical Neuroscience Practice MSc", "https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/clinical-neuroscience-practice", "20000.00", "September"),
    "C_UK020_142": ("Clinical, Social and Cognitive Neuroscience MSc", "https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/clinical-social-and-cognitive-neuroscience/2027", "20000.00", "September"),
    "C_UK020_143": ("Computer Games Technology MSc", "https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/computer-games-technology", "20350.00", "September"),
    "C_UK020_144": ("Cyber Security MSc", "https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/cyber-security", "20350.00", "September"),
    "C_UK020_157": ("Global Financial Journalism MA", "https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/global-financial-journalism/2027", "27210.00", "September"),
    "C_UK020_160": ("Culture, Policy and Management MA", "https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/culture-policy-and-management/2027", "23830.00", "September"),
    "C_UK020_181": ("Marketing Strategy and Consumer Insights MSc", "https://www.bayes.citystgeorges.ac.uk/study/masters/courses/marketing-strategy-and-consumer-insights/2027", "32500.00", "September"),
    "C_UK020_182": ("MSc International Business", "https://www.bayes.citystgeorges.ac.uk/study/masters/courses/international-business/2027", "31000.00", "September"),
    "C_UK020_184": ("Clinical Neuroscience Practice MSc", "https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/clinical-neuroscience-practice", "20000.00", "September"),
    "C_UK020_188": ("Finance (Investment Management) MSc", "https://www.bayes.citystgeorges.ac.uk/study/masters/courses/finance-with-investment-management/2027", "35750.00", "September"),
    "C_UK020_189": ("Banking and International Finance MSc", "https://www.bayes.citystgeorges.ac.uk/study/masters/courses/banking-and-international-finance/2027", "31000.00", "September"),
}


def comparison_evidence(tuition, source):
    """Return canonical evidence only for an exact reviewed UK020 fee match."""
    course = tuition.course
    reviewed = REVIEWED_INTERNATIONAL_FEES.get(str(course.pk))
    if reviewed is None or tuition.residency != "INTL" or tuition.currency != "GBP":
        return None

    title, url, expected_text, start_month = reviewed
    try:
        expected = Decimal(expected_text).quantize(Decimal("0.01"))
        stored = Decimal(str(tuition.tuition_fee)).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError, ValueError):
        return None

    if (
        not course.is_active
        or course.title != title
        or course.start_year != 2027
        or course.start_month != start_month
        or str(course.course_url or "").rstrip("/") != url.rstrip("/")
        or stored != expected
    ):
        return None

    # If provenance exists, it must agree with the reviewed route and period.
    if source is not None:
        if source.academic_year not in {"2027", "2027/28"}:
            return None
        if source.source_url and source.source_url.rstrip("/") != url.rstrip("/"):
            return None

    raw = {
        "verified": True,
        "academic_year": "2027/28",
        "currency": "GBP",
        "source_fee_category": "International",
        "annual_tuition": expected_text,
        "verification_reason": "Exact active course and International fee match the guarded UK020 reviewed import record.",
    }
    return SimpleNamespace(
        academic_year="2027/28",
        source_url=url,
        fee_basis="annual_tuition",
        raw_fees=raw,
    )
