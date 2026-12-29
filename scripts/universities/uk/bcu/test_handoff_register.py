"""Standalone final partition and cumulative register tests; temporary files only."""
import copy,importlib,json,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from app.scraping.uk.bcu import handoff as H,final_records as F

def inputs():
    base=ROOT/'data/universities/uk/bcu'
    def read(rel):return json.loads((base/rel).read_text(encoding='utf-8'))
    initial=read('intakes184/review.json');sep=read('september71-fees/review.json');remaining=read('remaining109-review/review.json');prep=read('corrections16-preparation/plan.json');resolution=read('corrections16-resolution/resolution.json');plan=read('guarded-retirement/proposal.json');courses=read('intakes184/database-export.json')['courses']
    byid={c['course_id']:c for c in courses}
    for pair in plan['records']:
        byid[pair['canonical_course_id']]=copy.deepcopy(pair['canonical_proposed_after']);byid[pair['duplicate_course_id']]=copy.deepcopy(pair['duplicate_proposed_after'])
    return initial,sep,remaining,prep,resolution,plan,list(byid.values())
def report():
    args=inputs();pending=F.pending_records(*args);plan=args[-2];courses=args[-1]
    verified=[dict(academic_year='2026/27',fee_basis='annual_tuition') for _ in range(5)]
    effective=[dict(eligible_for_current_comparison=False) for _ in range(5)]
    return dict(summary=F.summary(courses,verified,effective,pending),generated_at='2026-11-04T18:00:00+00:00',audit_path='fixture/bcu-final-audit.json',audit_timestamp=1793815200,validation=dict(total_real_comparison_api_calls=404,evidence_and_source_tests=50),outstanding_cases=pending,pending_groups=dict(__import__('collections').Counter(x['group'] for x in pending)),retired_duplicates=plan['records'],retirement=dict(original_recovery_receipt='fixture/original-retirement.json'),next_university_id='UK013',next_university_name='Fixture next university')
def previous(eol='\n'):
    obj={'universities':{u:{'preserved':u,'report':{'unicode':'original £ € — content'}} for u in H.PRIOR},'unrelated':{'keep':[1,2,3]}}
    obj['universities']['IE999']={'preserved':'Irish entry'}
    md='Existing register\n\n| Country | Total | Reviewed | Pending | Notes |\n|---|---|---|---|---|\n| UK | 20 | 11 | 9 | prior notes |\n\nThe 9 UK universities are a pending queue\n'
    for uid in H.PRIOR:md+='\n## '+uid+' original entry\nOriginal £ € — '+uid+'\n'
    return obj,md.replace('\n',eol)
class Checks(unittest.TestCase):
 def test_exact176_partition_and_latest_holds(self):
    r=report();self.assertEqual(len(r['outstanding_cases']),176);self.assertEqual(sum(r['pending_groups'].values()),176)
    byid={x['course_id']:x for x in r['outstanding_cases']};self.assertFalse(set(byid)&F.OWNED)
    self.assertEqual(sum(x['review_partition']=='september71' for x in byid.values()),71)
    self.assertEqual(sum(x['group']=='correction_candidate_still_held' for x in byid.values()),15)
    self.assertEqual(sum(x['group']=='canonical_mres_international_route_and_fee_hold' for x in byid.values()),3)
    for cid in ['C_UK012_13','C_UK012_28','C_UK012_40']:self.assertEqual(byid[cid]['latest_mapping_resolution']['mapping_status'],'mapping_still_unconfirmed')
    for x in byid.values():self.assertTrue(x['reason'] and x['next_action']);self.assertFalse(x['quote_authorized'])
 def test_original_reasons_and_proposals_retained(self):
    args=inputs();rows=F.pending_records(*args);rr={x['course_id']:x for x in args[2]['records']};ss={x['course_id']:x for x in args[1]['records']}
    for x in rows:
        cid=x['course_id']
        if cid in rr:self.assertEqual(x['original_remaining109_assessment'],rr[cid])
        else:self.assertEqual(x['documentary_fee_observation'],ss[cid])
 def test_partition_drift_or_duplicate_rejected(self):
    for kind in ['duplicate','reactivation','omission']:
        args=list(inputs())
        if kind=='duplicate':args[1]['records'][0]=copy.deepcopy(args[1]['records'][1])
        elif kind=='reactivation':next(x for x in args[-1] if x['course_id']=='C_UK012_58')['is_active']=True
        else:args[2]['records'].pop()
        with self.subTest(kind=kind),self.assertRaises(ValueError):F.pending_records(*args)
 def test_json_preserves_every_previous_entry(self):
    old,text=previous();saved=copy.deepcopy(old);new=H.merge_json(old,report())
    self.assertEqual(old,saved)
    for uid,x in old['universities'].items():self.assertEqual(new['universities'][uid],x)
    self.assertEqual(new['unrelated'],old['unrelated']);self.assertIn('UK012',new['universities'])
 def test_markdown_append_repeat_and_CRLF(self):
    old,text=previous('\r\n');r=report();first=H.merge_register(text,old,r);new=H.merge_json(old,r);again=H.merge_register(first,new,r)
    self.assertEqual(first,again);self.assertEqual(first.count(H.START),1);self.assertIn('| UK | 20 | 12 | 8 |',first)
    for uid in H.PRIOR:self.assertIn('## '+uid+' original entry\r\nOriginal £ € — '+uid+'\r\n',first)
    self.assertNotIn('\n',first.replace('\r\n',''))
    self.assertTrue(H.merge_register('\ufeff'+text,old,r).encode('utf-8').startswith(b'\xef\xbb\xbf'))
 def test_malformed_register_and_markers_rejected(self):
    old,text=previous();bad=copy.deepcopy(old);del bad['universities']['UK011']
    with self.assertRaises(ValueError):H.validate_previous(bad,text)
    for suffix in [H.START,H.END,'\n## UK012 final review\n']:
        with self.subTest(suffix=suffix),self.assertRaises(ValueError):H.merge_register(text+suffix,old,report())
    with self.assertRaises(ValueError):H.merge_register(text.replace('| 11 | 9 |','| 10 | 10 |'),old,report())
 def test_exact_backup_and_successful_pair_write(self):
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp);md=base/'register.md';jp=base/'register.json';md.write_bytes(b'oldmd');jp.write_bytes(b'oldjson');folder=base/'bcu-handoff-fixture';folder.mkdir()
        H.write_registers(md,jp,b'oldmd',b'oldjson',b'newmd',b'newjson',folder)
        self.assertEqual(md.read_bytes(),b'newmd');self.assertEqual(jp.read_bytes(),b'newjson')
        self.assertEqual((folder/'previous-progress-register.md').read_bytes(),b'oldmd');self.assertEqual(json.loads((folder/'register-update.json').read_text())['state'],'applied')
        H.require_no_pending_update(base)
 def test_drift_before_write_aborts(self):
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp);md=base/'register.md';jp=base/'register.json';md.write_bytes(b'concurrent');jp.write_bytes(b'oldjson');folder=base/'bcu-handoff-fixture';folder.mkdir()
        with self.assertRaises(ValueError):H.write_registers(md,jp,b'oldmd',b'oldjson',b'newmd',b'newjson',folder)
        self.assertEqual(md.read_bytes(),b'concurrent');self.assertEqual(jp.read_bytes(),b'oldjson')
 def test_second_replace_failure_rolls_back_first(self):
    from app.scraping.uk.birkbeck import handoff as prior
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp);md=base/'register.md';jp=base/'register.json';md.write_bytes(b'oldmd');jp.write_bytes(b'oldjson');folder=base/'bcu-handoff-fixture';folder.mkdir();replace=prior.os.replace
        def failure(src,dst):
            if Path(dst)==jp:raise OSError('injected second replace failure')
            return replace(src,dst)
        with patch.object(prior.os,'replace',side_effect=failure):
            with self.assertRaises(OSError):H.write_registers(md,jp,b'oldmd',b'oldjson',b'newmd',b'newjson',folder)
        self.assertEqual(md.read_bytes(),b'oldmd');self.assertEqual(jp.read_bytes(),b'oldjson');self.assertEqual(json.loads((folder/'register-update.json').read_text())['state'],'rolled_back')
 def test_pending_bcu_journal_or_shared_lock_blocks(self):
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp);f=base/'bcu-handoff-fixture';f.mkdir();j=f/'register-update.json';j.write_text('{"state":"prepared"}')
        with self.assertRaises(ValueError):H.require_no_pending_update(base)
        j.write_text('{"state":"applied"}');lock=base/'.birkbeck-register-update.lock';lock.touch()
        with self.assertRaises(ValueError):H.require_no_pending_update(base)
if __name__=='__main__':unittest.main(verbosity=2)
