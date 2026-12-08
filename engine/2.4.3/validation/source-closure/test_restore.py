"""Finite tiny recovery tests, exclusively under owned source-closure fixtures."""
from pathlib import Path
import hashlib,importlib.util,json
OUT=Path(__file__).resolve().parent;R=OUT.parents[1]
s=importlib.util.spec_from_file_location('rrp_restore243',R/'recovery-dependencies/restore_workspace.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def put(p,b):
 p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists():assert p.read_bytes()==b
 else:p.write_bytes(b)
def main():
 root=OUT/'restore-fixtures';stage=root/'input-stage';dep='recovery-dependencies/qa-history/work/old/helper.py'
 put(stage/'tiny.txt',b'tiny-source\n');put(stage/'empty.txt',b'');put(stage/dep,b'# historical helper\n')
 deps={'files':[{'workspacePath':'work/old/helper.py','originWorkspacePath':'work/old/helper.py','bundledPath':dep,'bytes':20,'sha256':sha(b'# historical helper\n')}]}
 raw=(json.dumps(deps,indent=2)+'\n').encode();put(stage/'recovery-dependencies/manifest.json',raw)
 rows=[{'path':n,'bytes':len(b),'sha256':sha(b)}for n,b in [('tiny.txt',b'tiny-source\n'),('empty.txt',b''),(dep,b'# historical helper\n'),('recovery-dependencies/manifest.json',raw)]]
 manifest={'noSigningKeyOrMasterAESKeyIncluded':True,'secretCanaryPassed':True,'members':rows};plan=m.build_plan(stage,manifest);assert len(plan)==5
 target=root/'long-path-workspace-v2'
 if target.exists():
  assert all(m.fs(target/n).read_bytes()==b for n,b in plan.items());positive={'files':len(plan),'idempotentTestReusedVerifiedOwnedFiles':True}
 else:positive=m.restore(plan,target)
 checks=[{'name':'restore-source-and-historical-layout','passed':True,'files':positive['files']},{'name':'empty-file-supported','passed':(target/(m.PREFIX+'empty.txt')).stat().st_size==0}]
 before={n:sha(m.fs(target/n).read_bytes())for n in plan}
 try:m.restore(plan,target)
 except AssertionError:checks.append({'name':'nonempty-workspace-refused','passed':True})
 else:raise AssertionError('overwrite unexpectedly allowed')
 assert before=={n:sha(m.fs(target/n).read_bytes())for n in plan}
 for bad in('../escape','/absolute','work\\bad','C:/outside','work/secret.key','work/null\0bad','work/NUL.txt','work/trailing.','work/bad?name','work/line\nbreak'):
  try:m.safe(bad)
  except AssertionError:checks.append({'name':'unsafe-path-refused:'+bad,'passed':True})
  else:raise AssertionError(bad)
 corrupt=json.loads(json.dumps(manifest));corrupt['members'][0]['sha256']='0'*64
 try:m.build_plan(stage,corrupt)
 except AssertionError:checks.append({'name':'corrupt-input-refused-before-write','passed':True})
 else:raise AssertionError('corrupt accepted')
 oversized=json.loads(json.dumps(manifest));oversized['members'][0]['bytes']=m.MAX_FILE+1
 try:m.build_plan(stage,oversized)
 except AssertionError:checks.append({'name':'oversized-source-descriptor-refused-before-read','passed':True})
 else:raise AssertionError('oversized accepted')
 original_loads=m.json.loads
 try:
  m.json.loads=lambda raw:{'files':[{**deps['files'][0],'originWorkspacePath':'work/invalid\0name'}]}
  try:m.build_plan(stage,manifest)
  except AssertionError:checks.append({'name':'NUL-origin-refused-during-plan','passed':True})
  else:raise AssertionError('NUL plan unexpectedly accepted')
 finally:m.json.loads=original_loads
 conflict=root/'ancestor-conflict-must-stay-absent'
 try:m.restore({'work/a':b'a','work/a/b':b'b'},conflict)
 except AssertionError:checks.append({'name':'file-parent-collision-refused-before-first-write','passed':not conflict.exists()})
 else:raise AssertionError('file-parent collision accepted')
 assert not conflict.exists()
 deps_real=json.loads((R/'recovery-dependencies/manifest.json').read_text('utf8'));assert len(deps_real['files'])==22
 for row in deps_real['files']:
  b=(R/row['bundledPath']).read_bytes();assert len(b)==row['bytes']and sha(b)==row['sha256']
 assert sum(x.get('publicText')is False for x in deps_real['files'])==7
 assert next(x for x in deps_real['files']if x['workspacePath'].endswith('/sampler_test.dll'))['bytes']==3584
 result={'schema':'rrp-render243-small-recovery-bundle-check-v1','status':'passed','checks':checks,'bundledFiles':22,'newHistoricalFiles':18,'newHistoricalBytes':sum(x['bytes']for x in deps_real['files'][4:]),'allSevenBinaryOrLargeReplayInputsPublicText':False,'manifestSHA256':sha((R/'recovery-dependencies/manifest.json').read_bytes()),'restoreHelperSHA256':sha((R/'recovery-dependencies/restore_workspace.py').read_bytes()),'sourceSHA256':sha(Path(__file__).read_bytes()),'actualArchiveExtractionPerformed':False,'actualGame':False,'limits':['Synthetic tiny output copy only under owned validation/source-closure fixtures. No production/source runtime files were restored, overwritten, deleted or executed.','Full archive layout is checked by manifest and dependency pins; SDK/NDK/JDK/ANGLE/Python packages remain external.']}
 (OUT/'recovery-bundle-check.json').write_text(json.dumps(result,indent=2)+'\n','utf8');print(json.dumps({'status':'passed','checks':len(checks),'bundledFiles':22,'reportSHA256':sha((OUT/'recovery-bundle-check.json').read_bytes())}))
if __name__=='__main__':main()
