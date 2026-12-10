"""Rebuild exact native components from immutable Git blobs on Windows r27d.
Only compilation/static ELF checks are performed; no payload is executed.
"""
from pathlib import Path,PurePosixPath
from datetime import datetime,timezone
import argparse,hashlib,json,os,re,struct,subprocess,sys,tempfile
COMMON=['-std=c++17','-O2','-fno-fast-math','-ffreestanding','-fno-builtin','-fno-exceptions','-fno-rtti','-fno-stack-protector','-fvisibility=hidden','-Wall','-Wextra','-Werror','-fPIC','-shared','-nostdlib','-Wl,--no-undefined','-Wl,-z,max-page-size=16384']
def sha(b):return hashlib.sha256(b).hexdigest()
def file_hash(p,algorithm='sha256'):
 h=hashlib.new(algorithm)
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1024**2),b''):h.update(b)
 return h.hexdigest()
def safe(name):
 p=PurePosixPath(name);assert p.as_posix()==name and not p.is_absolute()and name.startswith('work/engine-night-20261210/')and all(re.fullmatch('[A-Za-z0-9_.-]+',s)and s not in('.','..')for s in p.parts)
 assert p.suffix not in('.key','.jks','.keystore','.pfx','.p12')and p.name!='.env';return p
def run(args):
 p=subprocess.run(list(map(str,args)),capture_output=True,timeout=120)
 if p.returncode:raise RuntimeError('Tool failed: '+str(args[0])+' '+(p.stdout+p.stderr).decode('utf8','replace')[-2500:])
 return p.stdout
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--manifest',type=Path,required=True);ap.add_argument('--manifest-sha256',required=True);ap.add_argument('--ndk',type=Path,required=True);ap.add_argument('--archive',type=Path);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--local-workspace',type=Path);a=ap.parse_args()
 proof={'schema':'rrp-night-components-cross-host-native-proof-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'failed','projects':[],'actualGame':False,'AndroidOrGraphicsDriverExecuted':False,'payloadExecuted':False,'runtimeEnabled':False,'privateKeysRead':False,'localDryRun':a.local_workspace is not None};output_allowed=False
 try:
  assert sys.platform=='win32'and re.fullmatch('[0-9a-f]{64}',a.manifest_sha256)and file_hash(a.manifest)==a.manifest_sha256
  m=json.loads(a.manifest.read_bytes());assert m['schema']=='rrp-night-components-cross-host-input-v1'and len(m['projects'])==3 and m['sourcePrefix']=='engine/night-20261210/'
  local=a.local_workspace.resolve()if a.local_workspace else None;commit=os.environ.get('GITHUB_SHA');assert local is not None or re.fullmatch('[0-9a-f]{40}',commit or'')
  base=(Path(tempfile.gettempdir())/'rrp-components-local-validation')if local else Path(os.environ['RUNNER_TEMP']).resolve();base.mkdir(exist_ok=True,parents=True)
  assert a.out.resolve().is_relative_to((local/'work/engine-night-20261210/cloud-geometry').resolve()if local else base)and not a.out.exists();output_allowed=True
  ndk=a.ndk.resolve();assert '27.3.13750724'in(ndk/'source.properties').read_text('utf8');bin=ndk/'toolchains/llvm/prebuilt/windows-x86_64/bin';clang=bin/'clang++.exe';nm=bin/'llvm-nm.exe';assert clang.is_file()and nm.is_file()
  if local:proof['officialArchiveVerifiedInThisDryRun']=False
  else:
   expected=m['NDK'];assert a.archive and a.archive.stat().st_size==expected['bytes']and file_hash(a.archive,'sha1')==expected['sha1']and file_hash(a.archive)==expected['sha256'];proof['officialArchiveVerifiedInThisRun']=True;proof['NDK']=expected
  proof.update(sourceCommit=commit if not local else None,sourceManifestSHA256=a.manifest_sha256,verificationSourceSHA256=file_hash(Path(__file__)),compilerVersion=run([clang,'--version']).decode('utf8','replace')[:1000])
  def get(name):
   safe(name)
   if local:
    p=local/name;assert p.is_file()and not p.is_symlink()and 0<p.stat().st_size<=2*1024**2;return p.read_bytes()
   obj=commit+':'+m['sourcePrefix']+name;count=int(run(['git','cat-file','-s',obj]));assert 0<count<=2*1024**2;data=run(['git','show',obj]);assert len(data)==count;return data
  with tempfile.TemporaryDirectory(prefix='rrp-components-',dir=base)as temporary:
   temporary=Path(temporary);assert temporary.resolve().parent==base.resolve()and not temporary.is_symlink();source=temporary/'source';source.mkdir();allpins={}
   for project in m['projects']:
    assert project['compileFlags']==COMMON and re.fullmatch('[a-z0-9-]+',project['label'])and project['entryCpp']in project['sourceBinding']
    report=project['sourceBuildReport'];raw=get(report['path']);assert sha(raw)==report['sha256'];assert json.loads(raw)['sourceBinding']==project['sourceBinding']
    for name,pin in project['sourceBinding'].items():
     body=get(name);assert re.fullmatch('[a-f0-9]{64}',pin)and sha(body)==pin
     if name in allpins:assert allpins[name]==pin;continue
     allpins[name]=pin;target=source/name;target.parent.mkdir(parents=True,exist_ok=True)
     with target.open('xb')as f:f.write(body)
   assert len(allpins)<=128 and sum((source/n).stat().st_size for n in allpins)<=8*1024**2
   assert all(file_hash(source/n)==pin for n,pin in allpins.items());proof.update(sourceInputs=len(allpins),allSourcePinsVerifiedBeforeCompile=True,sourceBinding=allpins)
   for project in m['projects']:
    entry={'label':project['label'],'sourceBuildReport':project['sourceBuildReport'],'ABIs':{}}
    for abi,expected in project['expected'].items():
     assert abi in('armeabi-v7a','arm64-v8a','x86_64');folder=temporary/project['label']/abi;folder.mkdir(parents=True);artifact=folder/'uniform-cache-tests.so'
     runtime=Path(run([clang,'--target='+expected['target'],'--print-libgcc-file-name']).decode().strip());assert runtime.is_file()and runtime.is_relative_to(bin.parent)
     args=[clang,'--target='+expected['target'],*COMMON,source/project['entryCpp'],runtime,'-o',artifact];run(args);body=artifact.read_bytes();assert body[:4]==b'\x7fELF'and body[4]==expected['elfClass']and int.from_bytes(body[18:20],'little')==expected['machine'];assert len(body)==expected['bytes']and sha(body)==expected['sha256'],'Native ELF bytes differ; exact comparison stays failed'
     assert not run([nm,'--undefined-only',artifact]).strip();bits=body[4];offset=struct.unpack_from('<Q'if bits==2 else'<I',body,32 if bits==2 else 28)[0];size,count=struct.unpack_from('<HH',body,54 if bits==2 else 42);loads=[]
     for i in range(count):
      fields=struct.unpack_from('<IIQQQQQQ'if bits==2 else'<IIIIIIII',body,offset+i*size)
      if fields[0]==1:
       pos,address=(fields[2],fields[3])if bits==2 else(fields[1],fields[2]);assert fields[7]>=16384 and(address-pos)%16384==0;loads.append(fields[7])
     assert loads;entry['ABIs'][abi]={'sha256':sha(body),'bytes':len(body),'byteIdentical':True,'undefinedImports':0,'loadAlignments':loads,'passed':True};print(json.dumps({'project':project['label'],'abi':abi,'sha256':sha(body),'byteIdentical':True}),flush=True)
    assert len(entry['ABIs'])==3;proof['projects'].append(entry)
   assert all(file_hash(source/n)==pin for n,pin in allpins.items());proof.update(allSourcePinsUnchangedAfterCompile=True,status='passed')
 except Exception as e:proof['error']=str(e)[:2500]
 finally:
  proof['limits']=['Cross-host native compilation and static byte/import/alignment checks only. Android, hostGPU, ARMVM and Game scopes remain separate.','Local dry-run does not reverify the781MB official archive; cloud mode requires exact size/SHA1/SHA256 before any compilation.'];print('RRP_NIGHT_COMPONENTS_BEGIN',flush=True);print(json.dumps(proof,sort_keys=True),flush=True);print('RRP_NIGHT_COMPONENTS_END',flush=True)
  if output_allowed and not a.out.exists():
   a.out.parent.mkdir(parents=True,exist_ok=True)
   with a.out.open('x',encoding='utf8',newline='\n')as f:f.write(json.dumps(proof,indent=2,sort_keys=True)+'\n')
 return 0 if proof['status']=='passed'else 1
if __name__=='__main__':raise SystemExit(main())
