"""Derive inactive243 release tools from frozen evening242; no signing/publish."""
from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parent
OLD=R.parent/'engine-evening-20261208/release-tools'
DEST=R/'release-tools'
BASE='bfa73b587658a8cba06c7b3a04941eb5733e013d3c426555ac14fe9a4ff7770f'
OLD_BASE='471fbe86c84b62900803c6c08592abeecb887a3cee6c06c6222172b3764cec66'
EVIDENCE={
 'sampler-component-independent-qualification.json',
 'sampler-bridge-independent-qualification.json',
 'gradient-version-independent-qualification.json',
 'apk243-static-independent-qualification.json',
}
NAMES=('reconstruct_release.py','prepare_publication.py','create_capsules.py','publish.template.yml')

def generic(s):
 s=s.replace('2.4.2','2.4.3').replace('242','243')
 s=s.replace('2.4.1','2.4.2').replace(OLD_BASE,BASE).replace('374549657','374783213')
 # Numeric decoder KiB bound is not a version token.
 s=s.replace('524388','524288')
 return re.sub(r'\b96\b','97',s)

def replace_once(s,a,b):
 assert s.count(a)==1,'Derivation marker missing/ambiguous: '+a
 return s.replace(a,b)

def derive(name):
 s=generic((OLD/name).read_text('utf8'))
 if name=='reconstruct_release.py':
  s=s.replace('len(EXPECTED_EVIDENCE)==6','len(EXPECTED_EVIDENCE)==4')
  s=replace_once(s," a=q['appUpdate'];require(all(a[k]is True for k in('passed','sameAppUID','preferencesPreserved'))and all(a[k]is False for k in('forcedGameStart','clientActivityStarted','productionConnectionsAttempted')),'APK update scope differs')",
    " require(q['appInstallationVerified']is False and bool(q['qualificationScope'])and bool(q['limits']),'243 component/static-only QA scope differs')\n require(q.get('appUpdate',{}).get('passed')is not True,'Unverified243 installation cannot claim a passed app update')")
  s=replace_once(s,"feature['gameBridgeInstalled']is False,'243 feature identity/scope differs')",
    "feature['gameBridgeInstalled']is False and feature['samplerHookPhysicalGameVerified']is False and feature['nativeSamplerAdapterPresent']is(profile=='full') and feature['gradientNumericPatchVersionsAccepted']is(profile=='full'),'243 feature identity/scope differs')")
  s=replace_once(s,"'resigned':False}","'resigned':False,'appInstallationVerified':False}")
 elif name=='prepare_publication.py':
  s=re.sub(r'^REQUIRED_EVIDENCE=.*$', 'REQUIRED_EVIDENCE=set('+repr(sorted(EVIDENCE))+')',s,flags=re.M)
  s=s.replace('Exactly the six current243 GPU/integration/ABI/update seals are required','Exactly the four current243 component/bridge/parser/static seals are required')
  s=replace_once(s," a=qa['appUpdate'];need(all(a[k]is True for k in('passed','sameAppUID','preferencesPreserved'))and all(a[k]is False for k in('forcedGameStart','clientActivityStarted','productionConnectionsAttempted')),'APK update scope differs')",
    " need(qa['appInstallationVerified']is False and bool(qa['qualificationScope'])and bool(qa['limits']),'243 component/static-only QA scope differs')\n need(qa.get('appUpdate',{}).get('passed')is not True,'Unverified243 installation cannot claim a passed app update')")
  s=replace_once(s,"'physicalARMGameVerified':False}","'physicalARMGameVerified':False,'appInstallationVerified':False}")
 elif name=='create_capsules.py':
  s=replace_once(s,'def need(ok,message):', '''def file_sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()

def verify_stream(cli,base,frame,count,digest,log):
 command=[str(cli),'--decompress','--stdout','--patch-from='+str(base),'--long=29','-M512',str(frame)]
 h=hashlib.sha256();total=0
 with log.open('wb')as errors:
  process=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=errors,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
  try:
   while True:
    b=process.stdout.read(1048576)
    if not b:break
    total+=len(b);need(total<=count,'Decoded stream exceeded reviewed byte bound');h.update(b)
   need(process.wait()==0,'Pinned CLI streaming decode failed; inspect decompress.log')
  finally:
   process.stdout.close()
   if process.poll()is None:process.kill();process.wait()
 need(total==count and h.hexdigest()==digest,'Exact signed243 streaming byte roundtrip differs')

def need(ok,message):''')
  s=replace_once(s," base=W/'outputs/RUSSIA-RP-2.4.2.apk';raw=base.read_bytes();need((len(raw),sha(raw))==(BASE_BYTES,BASE_SHA),'Pinned signed2.4 baseline differs')",
    " base=W/'outputs/RUSSIA-RP-2.4.2.apk';need(not base.is_symlink()and(base.stat().st_size,file_sha(base))==(BASE_BYTES,BASE_SHA),'Pinned signed2.4 baseline differs')")
  s=replace_once(s,'sha(cli.read_bytes())','file_sha(cli)')
  s=replace_once(s,' dictionary=zstandard.ZstdCompressionDict(raw,dict_type=zstandard.DICT_TYPE_RAWCONTENT);results={}',' results={}')
  s=replace_once(s,";data=target.read_bytes()",";target_bytes=target.stat().st_size;target_sha=file_sha(target)")
  s=s.replace('len(data)','target_bytes').replace('sha(data)','target_sha')
  s=s.replace('target_bytesand','target_bytes and')
  s=replace_once(s,"  frame=framefile.read_bytes();params=zstandard.get_frame_parameters(frame)","  frame_bytes=framefile.stat().st_size;need(0<frame_bytes<=32*1024**2,'Frame allocation bound')\n  with framefile.open('rb')as f:params=zstandard.get_frame_parameters(f.read(18))\n  frame_sha=file_sha(framefile)")
  s=s.replace('len(frame)','frame_bytes').replace('sha(frame)','frame_sha')
  s=replace_once(s,"  restored=zstandard.ZstdDecompressor(dict_data=dictionary,max_window_size=524288).decompress(frame,max_output_size=target_bytes,allow_extra_data=False)\n  need(restored==data,'Exact signed243 byte roundtrip differs')",
    "  verify_stream(cli,base,framefile,target_bytes,target_sha,dest/'decompress.log')")
  s=replace_once(s,"'decoderLimitKiB':524288,","'decoderLimitKiB':524288,'pythonReadChunkBytes':1048576,'decodedAPKMaterialized':False,'decodeArguments':['--decompress','--stdout','--long=29','-M512'],")
  s=s.replace('-M512','--memory=512MB')
 elif name=='publish.template.yml':
  s=s.replace('освещение персонажей и тени','адаптивная фильтрация текстур')
 return s

def main():
 DEST.mkdir(parents=True,exist_ok=True)
 rows={}
 for name in NAMES:
  s=derive(name);p=DEST/name
  if p.exists():assert p.read_text('utf8')==s,'Changed243 tool already exists: '+name
  else:p.write_text(s,encoding='utf8',newline='\n')
  rows[name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size,
    'derivedFrom':'../engine-evening-20261208/release-tools/'+name,
    'parentSHA256':hashlib.sha256((OLD/name).read_bytes()).hexdigest()}
 s=(DEST/'reconstruct_release.py').read_text('utf8')
 assert "RESOURCE_REFERENCE={'release':'russia-rp-v2.4.0'"in s
 assert 'releases/download/russia-rp-v2.4.0/resources-'in s
 assert "BASE_SHA256='"+BASE+"'"in s and 'BASE_BYTES=374783213'in s
 assert s.count('len(EXPECTED_EVIDENCE)==4')==2
 assert "q['appInstallationVerified']is False"in s and "a=q['appUpdate']"not in s
 assert "'schema']=='rrp-render243-qa-v1'"in s
 wf=(DEST/'publish.template.yml').read_text('utf8')
 assert 'russia-rp-v2.4.2 --repo'in wf and 'russia-rp-v2.4.3'in wf
 assert 'gh api --method POST'in wf and 'gh release create --verify-tag'in wf
 assert 'if e.code!=404:raise'in wf and "obj['sha']==os.environ['GITHUB_SHA']"in wf
 assert '--clobber'not in wf and '--force'not in wf
 report={'schema':'rrp-render243-tools-derivation-v1','state':'inactive-final-bindings-pending',
   'tools':rows,'baseVersion':'2.4.2','baseAPK_SHA256':BASE,'baseAPKBytes':374783213,
   'version':'2.4.3','versionCode':97,'requiredEvidence':sorted(EVIDENCE),
   'appInstallationVerified':False,'publicationPerformed':False,'historicalStageModified':False}
 rp=DEST/'derivation-report.json';raw=json.dumps(report,indent=2)+'\n'
 if rp.exists():assert rp.read_text('utf8')==raw,'Derivation report changed'
 else:rp.write_text(raw,'utf8')
 print(json.dumps({'tools':4,'baseline':'2.4.2','resourcePack':'2.4.0 unchanged','appInstallationVerified':False,'publicationPerformed':False,'reportSHA256':hashlib.sha256(rp.read_bytes()).hexdigest()}))
if __name__=='__main__':main()
