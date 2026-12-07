from pathlib import Path
import json,os,subprocess,sys,tempfile,hashlib,shutil
R=Path(__file__).resolve().parent;W=R.parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
sdk=json.loads((W/'work/unified-launch-20261206/toolchain/toolchain.json').read_text('utf8'))
env=os.environ.copy();env['PATH']=str(Path(sdk['java']).parent)+os.pathsep+env['PATH'];env['PYTHONPATH']=str(W/'work/unified-launch-20261206/toolchain/python')
stage=R/'publication-MERGED/release/2.3.0';out=Path(tempfile.mkdtemp(prefix='public-recovery-merged-',dir=R/'build'))
p=subprocess.run([sys.executable,str(stage/'reconstruct.py'),str(W/'outputs/RUSSIA-RP-2.2.2.apk'),str(out),sdk['apksigner_jar']],env=env,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
(out/'run.log').write_bytes(p.stdout+p.stderr)
assert p.returncode==0,'Public reconstruction failed: '+str(out/'run.log')
v=json.loads((out/'verification.json').read_text('utf8'));assert v['versionCode']==93 and v['physicalARMGameVerified']is False
promoted={}
for k in('full','compat'):
 report=json.loads((R/f'build/game/merged-{k}-build-report.json').read_text('utf8'));src=Path(report['candidate']);dest=W/'outputs'/src.name
 assert sha(src)==report['apkSHA256']==v['profiles'][k]['apkSHA256']
 if dest.exists():assert sha(dest)==report['apkSHA256'],'Refusing to overwrite existing output'
 else:
  with src.open('rb') as a,dest.open('xb') as b:shutil.copyfileobj(a,b,1048576)
 assert sha(dest)==report['apkSHA256'];promoted[k]={'file':str(dest),'bytes':dest.stat().st_size,'sha256':sha(dest)}
receipt={'status':'passed','publicHelperSHA256':sha(stage/'reconstruct.py'),'metadataSHA256':sha(stage/'metadata.json'),'manifestSHA256':sha(R/'publication-MERGED-manifest.json'),'outputDirectory':str(out),'verificationSHA256':sha(out/'verification.json'),'promoted':promoted,'resignedDuringRecovery':False,'physicalARMGameVerified':False}
(R/'publication-MERGED-local-verification.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
