"""Collect small pinned245 QA/source dependencies; never clone the old stage.

No keys, whole production APKs, SDK/NDK installs, code execution or network.
Only this stage's recovery-dependencies and validation/recovery are written.
"""
from pathlib import Path,PurePosixPath
import hashlib,json,re,os
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[1];OUT=ROOT/'recovery-dependencies';V=ROOT/'validation/recovery'
QA_SHA='87bb261b313443cb11283b86d07a03c19be55590af42a6dd1deb6b6db3b4615b'
BUILD_SHA='1a245a0c5a206b80546e68d8d289c243f3d3a38ec9cdc616f28e8e4e5569b479'
PREREQ_SHA='f7210b77b82448fe4c3a8e6cafec8a7931f17a44e15382d50209b70ca6b16ea2'
CANON={'selector-optimization-independent-qualification.json','shader-byte-equivalence-independent-qualification.json','graphics245-integration-independent-qualification.json','scene245-abi-independent-qualification.json','apk245-static-independent-qualification.json'}
MAX_FILE=16*1024**2;MAX_DEPS=512;MAX_TOTAL=128*1024**2
MANUAL={
 'work/engine-graphics-20261209/build_apk.py':'Exact parent input to245 builder derivation.',
 **{'work/engine-graphics-20261209/release-tools/'+n:'Exact parent input to245 recovery/publication tool derivation.'for n in('reconstruct_release.py','prepare_publication.py','create_capsules.py','publish.template.yml')},
 'work/engine-graphics-20261209/research/selector-fastpath/run_phase2.py':'Actual historical selector Android CPU runner, created after the old fixture build.',
 'work/engine-graphics-20261209/validation/android-smoke/lab_common.py':'Historical Android LAB helper imported by selector runners.',
 'work/engine-graphics-20261209/toolchain/ndk.json':'Pinned official toolchain metadata, not the NDK installation.',
 'work/scene-upgrade-20261206/build_game.py':'Raw ZIP/AXML/signature boundary helper imported by APK builder.',
 'work/unified-launch-20261206/client/backend/axml.py':'Exact binary Android manifest parser imported by APK builder.',
 'work/unified-launch-20261206/client/backend/dex.py':'Transitive local parser helper; no DEX execution.',
 'work/scene-upgrade-20261206/native-research/audit_shadows.py':'Small native ELF/disassembly reader used by finite capture helpers.',
 'work/engine-upgrade-20261208/lighting/headlights/verify_native_abi.py':'Finite native ELF loader imported by existing shader replay helpers.',
 'work/engine-graphics-20261209/research/graphics-audit/helpers/vm_elf.py':'Local exact shader capture ELF reader.',
}
def sha(b):return hashlib.sha256(b).hexdigest()
def fs(p):
 text=str(p.absolute())
 if os.name!='nt'or text.startswith('\\\\?\\'):return p
 return Path('\\\\?\\UNC\\'+text[2:]if text.startswith('\\\\')else'\\\\?\\'+text)
def safe_rel(value):
 assert isinstance(value,str)and value and len(value)<=1024 and '\\'not in value and '\0'not in value and not any(ord(c)<32 for c in value)
 p=PurePosixPath(value);assert not p.is_absolute()and p.as_posix()==value and all(n not in('','.','..')for n in p.parts)
 assert p.parts[0]in('work','outputs')and not any(x.lower()in('.codex','private','.ssh','.aws','.git','capsules','publication')for x in p.parts)
 assert p.suffix.lower()not in('.p12','.pfx','.jks','.keystore','.key')and p.name!='.env'
 return p.as_posix()
def normal(value,context):
 assert isinstance(value,str)and '\0'not in value
 value=value.replace('\\','/');p=Path(value)
 if p.is_absolute():resolved=p.resolve();assert resolved.is_relative_to(W.resolve()),'Outside workspace binding';return safe_rel(resolved.relative_to(W).as_posix())
 if value.startswith(('work/','outputs/')):return safe_rel(value)
 # Some old manifests bind stage-relative or sibling-relative names.
 stage=next((x for x in(context.parent,*context.parents)if x.parent==W/'work'),None)
 candidates=[context.parent/value]+([stage/value]if stage else[])
 existing=[x.resolve()for x in candidates if fs(x).is_file()]
 assert existing,'Unresolved relative binding: '+value
 assert all(p.is_relative_to(W.resolve())for p in existing)
 assert len(set(existing))==1,'Ambiguous local binding: '+value
 return safe_rel(existing[0].relative_to(W).as_posix())
def file_data(p):
 assert fs(p).is_file()and not fs(p).is_symlink()and 0<=fs(p).stat().st_size<=MAX_FILE
 with fs(p).open('rb')as f:b=f.read(MAX_FILE+1)
 assert len(b)==fs(p).stat().st_size and len(b)<=MAX_FILE
 return b
def public_text(path,b):
 if b.startswith((b'\x7fELF',b'MZ',b'\x89PNG',b'PK\x03\x04'))or path.suffix.lower()in('.so','.dll','.apk','.png','.rgba','.npz','.dff','.bin','.record','.zip','.enc','.zst'):return False
 if path.suffix.lower()=='.json'and len(b)>1024**2:return False
 try:b.decode('utf8')
 except UnicodeError:return False
 return True
def write_exact(p,b):
 assert p.resolve().is_relative_to(ROOT.resolve())
 fs(p.parent).mkdir(parents=True,exist_ok=True)
 if fs(p).exists():assert not fs(p).is_symlink()and file_data(p)==b,'Pinned bundle file differs: '+str(p)
 else:
  with fs(p).open('xb')as f:f.write(b)
def main():
 OUT.mkdir(parents=True,exist_ok=True);V.mkdir(parents=True,exist_ok=True)
 qa=ROOT/'qa.json';assert sha(file_data(qa))==QA_SHA;q=json.loads(file_data(qa));assert q['schema']=='rrp-render245-qa-v1'and len(q['validations'])==5 and{r['name']for r in q['validations']}==CANON and q['appInstallationVerified']is False
 build=ROOT/'build/scene-build-report.json';assert sha(file_data(build))==BUILD_SHA;native=json.loads(file_data(build));assert len(native['sourceSHA256'])==56
 rows={};origins={};pending=[];queued=set();visited=set();external_apks={};bindings=0
 def add(value,digest,context,purpose,expected_bytes=None,expand=True):
  nonlocal bindings
  assert isinstance(digest,str)and re.fullmatch('[a-f0-9]{64}',digest);rel=normal(value,context);p=W/rel;assert fs(p).is_file()and not fs(p).is_symlink();count=fs(p).stat().st_size
  if expected_bytes is not None:assert type(expected_bytes)is int and count==expected_bytes
  bindings+=1
  if rel.startswith('outputs/'):
   match=re.fullmatch(r'outputs/(RUSSIA-RP-(2\.4\.[45])(?:-compat)?\.apk)',rel);assert match,'Unapproved external production APK';r={'path':rel,'bytes':count,'sha256':digest,'url':'https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/download/russia-rp-v'+match[2]+'/'+match[1],'verification':'Hash inherited from immutable canonical qualification; no APK body read or copied here.'}
   assert rel not in external_apks or external_apks[rel]==r;external_apks[rel]=r;return
  b=file_data(p);assert sha(b)==digest,'Source/artifact binding drift: '+rel
  if expand and p.suffix.lower()=='.json'and len(b)<=4*1024**2 and rel not in queued:pending.append(p);queued.add(rel)
  if rel in rows:assert rows[rel]['sha256']==digest;origins[rel].add(purpose);return
  rows[rel]={'path':rel,'sha256':digest,'bytes':len(b),'publicText':public_text(p,b)};origins[rel]={purpose}
 def namespace(value,context,purpose):
  if isinstance(value,dict):
   if isinstance(value.get('path'),str)and isinstance(value.get('sha256'),str):add(value['path'],value['sha256'],context,purpose,value.get('bytes'))
   for k,v in value.items():
    if isinstance(v,str)and re.fullmatch('[a-f0-9]{64}',v)and('/'in k or'\\'in k):add(k,v,context,purpose)
    namespace(v,context,purpose)
  elif isinstance(value,list):
   for v in value:namespace(v,context,purpose)
 def scan_bindings(value,context):
  if isinstance(value,dict):
   for k,v in value.items():
    if k in('sourceBinding','sourceBindings','artifactBinding','artifactBindings'):namespace(v,context,'Bound by '+context.relative_to(W).as_posix()+' '+k)
    else:scan_bindings(v,context)
  elif isinstance(value,list):
   for v in value:scan_bindings(v,context)
 for name in sorted(CANON):
  p=ROOT/'validation/qualification'/name;r=next(r for r in q['validations']if r['name']==name);add(p.as_posix(),r['reportSHA256'],qa,'Canonical245 qualification')
 for p,purpose in[(qa,'Frozen current245 QA aggregate'),(build,'Frozen56 native input build report')]:add(p.as_posix(),sha(file_data(p)),p,purpose)
 for name,h in native['sourceSHA256'].items():add((ROOT/name).as_posix(),h,build,'Active245 native compiler input')
 for rel,purpose in MANUAL.items():p=W/rel;add(rel,sha(file_data(p)),qa,purpose,expand=False)
 prereq=V.parent/'reviews/replay-prerequisite-addendum-final.json';assert sha(file_data(prereq))==PREREQ_SHA;extra=json.loads(file_data(prereq))['proposedAdditionalFiles'];assert len(extra)==23
 add(prereq.as_posix(),PREREQ_SHA,qa,'Independent concrete current245 replay prerequisite audit',expand=False)
 for row in extra:add(row['path'],row['sha256'],prereq,'Current245 replay prerequisite/hash-only guard: '+', '.join(row['purposes']),row['bytes'],expand=False)
 while pending:
  p=pending.pop(0)
  if p in visited:continue
  visited.add(p)
  try:d=json.loads(file_data(p))
  except(json.JSONDecodeError,UnicodeError):continue
  scan_bindings(d,p)
 dependencies=[];stage=[]
 for rel,row in sorted(rows.items()):
  row={**row,'bindingPurposes':sorted(origins[rel])}
  if rel.startswith(ROOT.relative_to(W).as_posix()+'/'):stage.append(row);continue
  bundled='recovery-dependencies/qa-history/'+rel;write_exact(ROOT/bundled,file_data(W/rel));dependencies.append({'workspacePath':rel,'originWorkspacePath':rel,'bundledPath':bundled,'bytes':row['bytes'],'sha256':row['sha256'],'publicText':row['publicText'],'purpose':'; '.join(row['bindingPurposes'])})
 assert len(dependencies)<=MAX_DEPS and sum(r['bytes']for r in dependencies)+sum(r['bytes']for r in stage)<=MAX_TOTAL
 manifest={'schema':'rrp-render245-small-recovery-dependencies-v1','files':dependencies,'dependencyCount':len(dependencies),'totalBytes':sum(r['bytes']for r in dependencies),'maxDependencies':MAX_DEPS,'currentQA_SHA256':QA_SHA,'nativeBuildSHA256':BUILD_SHA,'oldStagesModified':False,'privateKeysRead':False,'productionAPKCopied':False}
 mp=OUT/'manifest.json';mp.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n','utf8')
 required={'schema':'rrp-render245-required-stage-bound-files-v1','files':stage,'fileCount':len(stage),'totalBytes':sum(r['bytes']for r in stage),'scope':'All current-stage non-production-APK files in traversed frozen source/artifact namespaces and active56 inputs. Archive owner must retain these exact paths, including tiny LAB APKs and extensionless ELF fixtures.','oldStageFilesAreBundled':True};(OUT/'required-stage-files.json').write_text(json.dumps(required,indent=2)+'\n','utf8')
 external={'schema':'rrp-render245-external-recovery-prerequisites-v1','productionAPKs':sorted(external_apks.values(),key=lambda r:r['path']),'officialToolchains':{'AndroidNDK':'r27d Windows x86_64; official archive781506724B SHA25682094f53e66a76b6a9ec4fc35a5076091a92de3b91d13c5d4a7cfdb226304c59; installation external.','AndroidSDK':'Exact toolchain metadata is bundled; official build-tools/platform/JDK installations are external.','Python':'Pinned package versions in bound fixture/build reports, including Unicorn/Capstone/zstandard; libraries are external.'},'privateMaterial':'Owner AES decryption and APK signing keys remain external and were not opened/copied. Capsule reconstruction of already signed APKs needs no signing key.','historicalGPUReplay':'Bindings/source-transfer verification and current245 embedded-input CPU/wrapper/LAB replay are included. Full recapture/reexecution of older244 GPU oracle datasets may additionally require the separately released244 source archive and original captured GLSL datasets; this bundle does not clone that entire historical stage.'};(OUT/'external-prerequisites.json').write_text(json.dumps(external,ensure_ascii=False,indent=2)+'\n','utf8')
 report={'schema':'rrp-render245-recovery-closure-v1','status':'passed-pinned-bindings-and-small-copy','sourceBinding':{'path':Path(__file__).relative_to(ROOT).as_posix(),'sha256':sha(Path(__file__).read_bytes())},'QA_SHA256':QA_SHA,'nativeBuildSHA256':BUILD_SHA,'activeNativeInputs':56,'canonicalSeals':sorted(CANON),'bindingRecordsVisited':bindings,'uniqueBoundOrManualFiles':len(rows),'nestedBoundJSONFilesVisited':len(visited),'externalAPKCount':len(external_apks),'externalProductionAPKBytes':sum(r['bytes']for r in external_apks.values()),'externalAPKBodyRead':False,'dependencyCount':len(dependencies),'dependencyBytes':manifest['totalBytes'],'requiredStageFileCount':len(stage),'requiredStageBytes':required['totalBytes'],'manifestSHA256':sha(mp.read_bytes()),'requiredStageManifestSHA256':sha((OUT/'required-stage-files.json').read_bytes()),'publicTextFalseDependencies':sum(not r['publicText']for r in dependencies),'outsideWorkspaceBindingsAccepted':0,'keysRead':False,'oldStagesModified':False,'runtimeChanged':False,'limits':['Closure follows explicit sourceBinding/artifactBinding namespaces, canonical5/currentQA/native56, and listed concrete replay/derivation prerequisites. It does not recursively copy arbitrary historical dataset manifests or alloldGPU capture files.','Current-stage required files are listed but not duplicated; final archive owner must verify selection and authenticated member hashes after packaging. This report does not claim that a final encrypted archive already exists or was decrypted.','Whole production APKs, official SDK/NDK/packages and owner private material are external. APK hashes are inherited from frozen canonical proofs; their bodies were neither opened nor copied during this collection.']}
 (V/'closure-report.json').write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({k:report[k]for k in('status','dependencyCount','dependencyBytes','requiredStageFileCount','requiredStageBytes','manifestSHA256')}))
if __name__=='__main__':main()
