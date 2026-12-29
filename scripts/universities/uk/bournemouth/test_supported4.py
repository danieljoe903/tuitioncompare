"""Read-only checks against the installed comparison API after supported4 import."""
import json
from datetime import date,timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve

from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bournemouth import supported4_evidence as E, supported4_guard as G
from app.scraping.uk.bournemouth import guarded_september35 as OldG, september45
from app.scraping.uk.bournemouth.commands import import_bournemouth_supported4 as M
from app.scraping.uk.bournemouth.commands import correct_bournemouth_january3 as Jan


def require(ok,reason):
    if not ok:raise ValueError(reason)


def held(row):
    require(row.get('fee_available') is False,'Expected a held quote.')
    require(all(row.get(k) is None for k in ('tuition_fee','scholarship','net_tuition','tuition_deposit',
                                             'scholarship_calculation','deposit_calculation')),
            'Held quote exposed financial values.')


def verify():
    root=Path(settings.BASE_DIR)
    plan=E.load_plan(root)
    old=september45.load_plan(root)
    factory=RequestFactory()
    endpoint=resolve('/api/compare-tuition/')
    calls=0
    def request(course,**query):
        nonlocal calls
        q=dict(destination='UK',programme=course['level'],subject=course['title'],comparison_basis='annual')
        q.update(query)
        req=factory.get('/api/compare-tuition/',q);req.session={}
        response=endpoint.func(req,*endpoint.args,**endpoint.kwargs);calls+=1
        require(response.status_code==200,'Comparison HTTP '+str(response.status_code))
        matched=[r for r in json.loads(response.content)['results'] if r['course_id']==course['course_id']]
        require(len(matched)==1,'Missing or duplicate comparison row '+course['course_id'])
        return matched[0]

    connection.ensure_connection()
    with connection.execute_wrapper(readonly):
        today=G.today_local()
        before,state=M.read_state(plan,plan['records'],root,today)
        require(state=='already_imported','Apply the supported4 import before running this check.')
        courses={r['course_id']:r for r in before['courses']}
        sources={r['tuition_id']:r for r in before['sources']}
        originals=[r for r in old['records'] if r['documentary_proposal']]
        rows=[(r,OldG) for r in originals]+[(r,G) for r in plan['records']]
        fresh_count=0
        for row,guard in rows:
            proposal=row['documentary_proposal'];cid=row['course_id']
            ev=sources[proposal['intl_tuition_id']]['raw_fees']['evidence']
            expires=date.fromisoformat(ev['expires_on'])
            check_day=max(date.fromisoformat(x['checked_on']) for x in ev['sources'].values())
            current=request(courses[cid])
            if today<=expires and today<date(2027,9,1):
                require(current.get('fee_available') is True,cid+' should have a current annual quote.')
                fresh_count+=1
            else:held(current)
            with patch.object(guard,'today_local',return_value=check_day):
                result=request(courses[cid])
                gross=Decimal(proposal['gross_tuition_gbp'])
                require(result.get('fee_available') is True,cid+' receipt-date quote failed.')
                require(Decimal(str(result.get('tuition_fee')))==gross and Decimal(str(result.get('net_tuition')))==gross,
                        cid+' gross/net fee mismatch.')
                require(result.get('scholarship')==0 and result.get('tuition_deposit') is None,
                        cid+' unexpected scholarship or deposit.')
                require(result.get('study_period')==proposal['study_period'] and result.get('academic_year')=='2027/28',
                        cid+' fee period mismatch.')
                for key,value in [('comparison_basis','programme_total'),('intake_year','2028'),
                                  ('work_placement','true'),('study_year','2')]:
                    held(request(courses[cid],**{key:value}))
            with patch.object(guard,'today_local',return_value=expires+timedelta(days=1)):
                held(request(courses[cid]))
        imported={r['course_id'] for r,_ in rows}
        hold_ids={r['course_id'] for r in old['records']} - imported
        hold_ids.update(Jan.IDS)
        require(len(imported)==39 and len(hold_ids)==10,'Expected 39 receipts and 10 tested holds.')
        for cid in sorted(hold_ids):
            for basis in ('annual','programme_total'):
                held(request(courses[cid],comparison_basis=basis))
        require(M.read_state(plan,plan['records'],root,today)==(before,'already_imported'),
                'Database state changed during the read-only checks.')
    print(f'PASS: {calls} comparison API calls; 39 fee receipts, {fresh_count} current annual quotes, '
          '7 September and 3 January holds, entry-year/placement/expiry guards. '
          'No database writes or live source refresh. Receipt-date regressions do not renew evidence.')


verify()
