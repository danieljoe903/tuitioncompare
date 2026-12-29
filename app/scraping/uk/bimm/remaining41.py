"""Dated intake-first assessment; no importer or inferred availability."""
import json,hashlib
from pathlib import Path
from django.conf import settings
PIN='38a9be4f685b957ae464d659105bea61a47a074a0dea019193d0feb491e5becd'
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def plan():
    p=json.loads((Path(settings.BASE_DIR)/'data/universities/uk/bimm/remaining41_open_intakes.json').read_text(encoding='utf-8-sig'))
    if digest(p)!=PIN:raise ValueError('Remaining-41 assessment changed; refresh assessment and command together.')
    return p
