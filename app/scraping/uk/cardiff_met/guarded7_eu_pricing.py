"""Published eligible-EU category arithmetic, never personal award evidence."""
NOTE=('Published price for eligible full-time, on-campus international fee-paying applicants from the 26 selected EU countries. '
      'Country scope, sponsorship/credit exclusions and the exact Cardiff Met offer must be confirmed on the Scholarship page. '
      'This conditional price is not a confirmed personal award. EU scholarship cannot combine with the full-fee discount.')
COUNTRY_CODES=dict(zip(('AT','BE','BG','HR','CY','CZ','DK','EE','FI','FR','DE','GR','HU','IT','LV','LT','LU','MT','NL','PL','PT','RO','SK','SI','ES','SE'),
    ('Austria','Belgium','Bulgaria','Croatia','Cyprus','Czechia','Denmark','Estonia','Finland','France','Germany','Greece','Hungary','Italy','Latvia','Lithuania','Luxembourg','Malta','Netherlands','Poland','Portugal','Romania','Slovakia','Slovenia','Spain','Sweden')))


def quote(residency,country=None):
    country=(country or '').strip()
    listed=country.upper() in COUNTRY_CODES or country.casefold() in {c.casefold() for c in COUNTRY_CODES.values()}
    # An EU category request without a country is a clearly labelled published
    # eligible-EU category example; it is never evidence of an individual's award.
    eligible_category=residency=='EU' and (not country or listed)
    return {'gross':16000.0,'discount':6210.0 if eligible_category else 0.0,
        'net':9790.0 if eligible_category else 16000.0,'conditional_eu_category':eligible_category,
        'applicant_award_confirmed':False,'eligibility_location':'scholarship_page',
        'country_eligibility_confirmed':False,'notes':[NOTE] if eligible_category else ['No verified general international scholarship deduction for September 2027.']}

