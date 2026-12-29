"""Reviewed index-only refresh. No relaxed matching, date renewal or database writes."""
import ast,hashlib,json,os
from pathlib import Path
CONFIG={'relative': 'data/universities/uk/brunel/september41', 'old_plan_sha256': 'c066bbf333ea532e33ac7f73bf41eca0c29ed9c4087caa10ffc147a2d96fd375', 'new_plan_sha256': '16daf8fbd75ec814683c1bfed0697a97b75e371f4853f8f9549697985c3a522f', 'old_module_normal_sha256': '66c9086d54f21b7d323e458f4d6223f28dfe2c34d6a71be11aed9eb04271d770', 'new_module_normal_sha256': 'b1e0e1384b40ee9c958b3574d90b97055b607922b368568e8c710bf49267b193', 'review_file_sha256': '9441b43a4c6f08a368f25f79e88526d35a9404c0051ed5d447da88eeeedc620e', 'home_relative_path': 'sources/policies--scholarships.html', 'review': {'reviewed_on': '2026-11-08', 'source_key': 'policies/scholarships', 'url': 'https://www.brunel.ac.uk/scholarships/home', 'before_card': 'The University of London Scholars Programme 2026/7 Undergraduate £10,000 Open UK Applications are now open! View Scholarship', 'after_card': 'The University of London Scholars Programme 2026/7 Undergraduate £10,000 Closed UK View Scholarship', 'old_capture_sha256': '8cf5c528c136985af19a5766bf465d35e4969b548052fe929e10a808aa7740dd', 'new_capture_sha256': '0ab811f6250882edff2d0a0660862b2641695e74f081433105be738bd888e894', 'old_projection_sha256': '4e3fa2a2781ea780612318476ac435a2b1f06409bc420c0a771df185fddb56ed', 'new_projection_sha256': '8862c1dd62b1c8d3f80e58ec53436126323ad13cec2f72b28d085ca9315db9b6', 'only_this_card_changed': True, 'course_fee_or_supported_scheme_changes': False, 'original_assessment_date': '2026-11-07', 'original_expires_on': '2026-11-14', 'evidence_dates_extended': False}}
PAYLOAD='data/universities/uk/brunel/index-review-20261108'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def require(ok,message):
    if not ok:raise ValueError(message)
def normal(raw):return raw.decode('utf-8-sig').replace('\r\n','\n')
def load_payload(root):
    folder=Path(root)/PAYLOAD
    plan=(folder/'reviewed-plan.json').read_bytes();home=(folder/'reviewed-home.html').read_bytes();review=(folder/'review.json').read_bytes()
    require(sha(plan)==CONFIG['new_plan_sha256'],'Reviewed updated plan changed.')
    require(sha(home)==CONFIG['review']['new_capture_sha256'],'Reviewed index capture changed.')
    require(sha(review)==CONFIG['review_file_sha256'],'Index review journal changed.')
    return plan,home,json.loads(review)
def changes(root):
    root=Path(root);newplan,newhome,review=load_payload(root);base=root/CONFIG['relative']
    paths=[base/'plan.json',base/CONFIG['home_relative_path'],root/'app/scraping/uk/brunel/september41.py']
    require(all(not p.is_symlink() for p in paths),'Symlink target rejected.')
    old=[p.read_bytes() for p in paths]
    if sha(old[0])==CONFIG['new_plan_sha256']:
        require(sha(old[1])==review['new_capture_sha256'] and sha(normal(old[2]).encode())==CONFIG['new_module_normal_sha256'],'Partial or changed index update; no overwrite.')
        return []
    require(sha(old[0])==CONFIG['old_plan_sha256'],'Current plan is not the exact reviewed pre-import version.')
    require(sha(old[1])==review['old_capture_sha256'],'Original index capture changed.')
    require(sha(normal(old[2]).encode())==CONFIG['old_module_normal_sha256'],'Current source-check module changed; refusing overwrite.')
    before=json.loads(old[0]);after=json.loads(newplan);key=review['source_key'];reconstructed=json.loads(newplan)
    require(reconstructed.pop('scholarship_index_review_20261108')==review,'Wrong index review binding.')
    require({k:v for k,v in before['sources'][key].items() if k not in {'sha256','captured_at'}}=={k:v for k,v in after['sources'][key].items() if k not in {'sha256','captured_at'}},'Index URL/status/path changed.')
    reconstructed['sources'][key]=before['sources'][key]
    require(reconstructed==before,'Changes outside the reviewed index metadata; no overwrite.')
    require(after['assessment_date']==before['assessment_date']=='2026-11-07' and after['expires_on']==before['expires_on']=='2026-11-14','Evidence dates must not be extended.')
    require(old[2].count(CONFIG['old_plan_sha256'].encode())==1,'Expected one exact plan pin.')
    module=old[2].replace(CONFIG['old_plan_sha256'].encode(),CONFIG['new_plan_sha256'].encode());ast.parse(normal(module))
    require(sha(normal(module).encode())==CONFIG['new_module_normal_sha256'],'Unexpected module edit.')
    return list(zip(paths,old,[newplan,newhome,module]))
def install(root,folder,*,apply=False,replace=os.replace):
    root=Path(root);folder=Path(folder);items=changes(root)
    if not items:return dict(state='already_updated',changed_files=0,database_changes=False,evidence_dates_extended=False)
    report=dict(state='preview',changed_files=0,proposed_files=[str(p.relative_to(root)) for p,_,_ in items],database_changes=False,evidence_dates_extended=False,review=CONFIG['review'])
    if not apply:return report
    for p,old,new in items:
        target=folder/'backups'/p.relative_to(root);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(old)
    require(all(p.read_bytes()==old for p,old,new in items),'Source changed before install; no overwrite.')
    done=[]
    try:
        for p,old,new in items:
            require(p.read_bytes()==old,'Source drift during installation.')
            temp=p.with_name(p.name+'.index-review.tmp')
            with temp.open('wb') as stream:stream.write(new);stream.flush();os.fsync(stream.fileno())
            replace(temp,p);done.append((p,old,new))
        require(not changes(root),'Updated files did not verify.')
    except Exception:
        for p,old,new in reversed(done):
            require(p.read_bytes()==new,'Concurrent source edit prevents automatic rollback; exact backups retained.')
            p.write_bytes(old)
        raise
    # Avoid stale same-second, same-size bytecode after changing only the plan pin.
    cache=root/'app/scraping/uk/brunel/__pycache__'
    for p in cache.glob('september41.*.pyc'):
        if not p.is_symlink():p.unlink(missing_ok=True)
    report.update(state='applied',changed_files=len(items),backups=str(folder/'backups'))
    return report
