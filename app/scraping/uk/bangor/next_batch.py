"""Reviewed official-source evidence and a strict Broadband fee guard."""
import hashlib,json
from decimal import Decimal,InvalidOperation
from pathlib import Path
CID='C_UK008_41'
TITLE='MSc Broadband and Optical Communications'
COURSE_URL='https://www.bangor.ac.uk/courses/postgraduate-taught/broadband-and-optical-communications-msc'
FLYER='https://www.bangor.ac.uk/sites/default/files/2026-07/January%202027%20Intake%20flyer.pdf'
FLYER_SHA256='98109340352f152afeb3155073dba7a49aa88c1e3073b39d975b781def2eefb5'
UCAS_CAPTURES={'https://www.ucas.com/explore/courses/75e3e05f-34a5-8d23-cb5f-022db0c55eba/course?studyYear=2027': {'checked_at': '2026-10-28T22:47:48.251226+00:00', 'sha256': 'a95a51df7cca3f750577128c5beb915eeb622ae8014b2aa7a5322c38bbadaa0a', 'capture': 'source-084.html'}, 'https://www.ucas.com/explore/courses/7bb64cc6-8f3d-fb59-c4d7-a994a0440ec7/history?studyYear=2027': {'checked_at': '2026-10-28T22:47:49.291435+00:00', 'sha256': 'b9fcd9e8de88f8207fa46b2c13702effc2de99f20df9f996cbf2f94eec901563', 'capture': 'source-085.html'}, 'https://www.ucas.com/explore/courses/0bd0b0fd-fbe1-4a71-9bf5-f0add4a94f99/politics?studyYear=2027': {'checked_at': '2026-10-28T22:47:48.250211+00:00', 'sha256': '680a4012c120795c167d417109c7b88aca2090bae0787c1121813300660df3a8', 'capture': 'source-083.html'}, 'https://www.ucas.com/explore/courses/aa08f01f-cae7-931a-9cc3-3bdfe540b7db/sociology?studyYear=2027': {'checked_at': '2026-10-28T22:47:49.361782+00:00', 'sha256': '208c1aef0cdd3c5355f684061ee57d50d29d5ca0179eff2a24c19441e332d9be', 'capture': 'source-086.html'}}

def reviewed_ucas_capture(folder,url):
    meta=UCAS_CAPTURES.get(url)
    if meta is None:return None
    raw=(Path(folder)/meta['capture']).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=meta['sha256']:raise ValueError('Reviewed UCAS capture hash mismatch.')
    return dict(file=meta['capture'],sha256=meta['sha256'],text=raw.decode('utf-8'),evidence_mode='reviewed_capture_not_live_ucas',reviewed_on='2026-10-28',captured_at=meta['checked_at'])

def flyer_fee_error(tuition,source):
    c=tuition.course;r=source.raw_fees if source and isinstance(source.raw_fees,dict) else {}
    try:
        amount=Decimal(str(tuition.tuition_fee))
        valid=amount.is_finite() and amount==Decimal('20500.00')
    except (InvalidOperation,TypeError,ValueError):valid=False
    ok=bool(valid and c.course_id==CID and c.title==TITLE and c.level in ('PG','PGT') and c.is_active and c.start_month=='January' and c.start_year==2027 and c.duration=='1 Year' and c.course_url==COURSE_URL and tuition.currency=='GBP' and tuition.residency=='INTL' and source and source.academic_year=='2026/27' and source.fee_basis=='annual_tuition' and source.source_url==FLYER and r.get('importer')=='bangor_jan27_v1' and r.get('verified') is True and r.get('broadband_flyer_review') is True and r.get('fee_amount')=='20500.00' and r.get('course_url')==COURSE_URL and r.get('location')==c.location and r.get('flyer_sha256')==FLYER_SHA256 and r.get('study_mode')=='full_time')
    return None if ok else 'Bangor Broadband exact January 2027 flyer fee or course scope requires review.'

def flyer_metadata():
    return dict(fee_label='Annual tuition fee',academic_year='2026/27',fee_basis='annual_tuition',comparison_period='annual',fee_note='GBP 20,500 is explicitly listed for this course in Bangor’s January 2027 intake flyer. The generic Electronic Engineering band is not used for this course. Annual comparison covers the published one-year full-time route. The course heading retains September 2026; January 2027 is corroborated by the intake flyer and list. Actual scholarship requires offer-letter confirmation.',duration_verified=True,published_duration='1 year full-time (individual course details)')
