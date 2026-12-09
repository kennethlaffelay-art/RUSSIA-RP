"""Bounded CPU-only comparison in an owned Android shell directory."""
from pathlib import Path
from datetime import datetime,timezone
import importlib.util,json,re,statistics,sys,uuid
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;G=OUT.parents[1];W=G.parents[1]
s=importlib.util.spec_from_file_location('rrp_selector_lab',G/'validation/android-smoke/lab_common.py');lab=importlib.util.module_from_spec(s);s.loader.exec_module(lab)
def meta():
 t=lab.adb('shell','dumpsys','package','com.russiarp.client').stdout.decode('utf8','replace')
 return {'versionCodes':sorted(set(re.findall(r'versionCode=(\d+)',t))),'PID':lab.adb('shell','pidof','com.russiarp.client',check=False).stdout.decode().strip()}
def main():
 assert sys.argv[1:]==['--cpu-lab','authorized']
 build=json.loads((OUT/'build-phase2-report.json').read_bytes());prep=json.loads((OUT/'phase2-preparation.json').read_bytes())
 for name,pin in {**prep['sourceBinding'],**build['sourceBinding']}.items():assert lab.sha(W/name)==pin
 binary=W/build['artifact']['path'];assert lab.sha(binary)==build['artifact']['sha256']=='109c87e5c82c4f2892b287a8f8b458b837c55692f44e441321740101f1ae50bf'
 before=meta();assert before['versionCodes']==['91'];token=uuid.uuid4().hex;out=OUT/('result-'+token[:8]);out.mkdir(exist_ok=False);remote='/data/local/tmp/rrp-graphics244-q01a2324a-selector-'+token
 assert re.fullmatch('/data/local/tmp/rrp-graphics244-q01a2324a-selector-[0-9a-f]{32}',remote)
 lab.adb('shell','mkdir',remote);lab.adb('shell','chmod','700',remote);lab.adb('push',binary,remote+'/selector-fixture',log=out/'push.log');assert lab.adb('shell','sha256sum',remote+'/selector-fixture').stdout.decode().split()[0]==lab.sha(binary);lab.adb('shell','chmod','700',remote+'/selector-fixture')
 results=[]
 try:
  for name,args in [('suite',[]),*[('cold-'+kind,['--cold-chain',kind])for kind in('matte','prelit','car','unlit')]]:
   p=lab.adb('shell',remote+'/selector-fixture',*args,timeout=90,check=False);assert len(p.stdout)+len(p.stderr)<=2*1024**2
   (out/(name+'.stdout.txt')).write_bytes(p.stdout);(out/(name+'.stderr.txt')).write_bytes(p.stderr)
   lines=[json.loads(line)for line in p.stdout.decode('utf8','replace').splitlines()if line.startswith('{')and line.endswith('}')];assert len(lines)==1
   report=lines[0];(out/(name+'.json')).write_text(json.dumps(report,indent=2)+'\n');results.append({'name':name,'exitCode':p.returncode,'passed':p.returncode==0 and report['passed'],'report':report,'rawStdoutSHA256':lab.sha(out/(name+'.stdout.txt')),'rawStderrSHA256':lab.sha(out/(name+'.stderr.txt'))})
 finally:after=meta();assert before==after
 for name,pin in {**prep['sourceBinding'],**build['sourceBinding']}.items():assert lab.sha(W/name)==pin
 suite=results[0]['report'];warm=suite['warmBatches'];a=statistics.median(r['baselineNS']for r in warm);b=statistics.median(r['phase2NS']for r in warm)
 result={'schema':'rrp-selector-phase2-Android-native-CPU-execution','createdUTC':datetime.now(timezone.utc).isoformat(),'passed':all(r['passed']for r in results),'fixtureSHA256':lab.sha(binary),'buildReceiptSHA256':lab.sha(OUT/'build-phase2-report.json'),'preparationReceiptSHA256':lab.sha(OUT/'phase2-preparation.json'),'runnerSHA256':lab.sha(Path(__file__)),'remoteOwnedDirectory':remote,'remoteSHA256Verified':True,'executions':results,'warmMedianBaselineNS':a,'warmMedianPhase2NS':b,'warmMedianRatio':b/a,'mainClientBefore':before,'mainClientAfter':after,'mainCodeAndPIDPreserved':True,'AndroidPackageInstalled':False,'GLContextCreated':False,'GameFrame':False,'physicalPerformanceBenchmark':False,'limits':['Single x86_64 Android emulator CPU process; numbers are selector preparation only, never Game FPS or physical-phone performance.','Cold table cache initialization and warm calls are reported separately.','Malloc wrapping adds common measurement overhead; paired alternating warm batches reduce but do not remove scheduling/cache/order noise.','All changes are isolated copies and production source/8seals/APKs remain untouched.']}
  # Reports are plain data; no generated source or executable is overwritten.
 target=out/'execution-receipt.json';target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'passed':result['passed'],'checks':suite['checks'],'cases':suite['comparisonCases'],'rawHits':suite['rawExactHits'],'warmRatio':result['warmMedianRatio'],'report':target.relative_to(W).as_posix(),'sha256':lab.sha(target),'coldChains':[{'name':r['name'],'measurement':r['report'].get('measurement')}for r in results[1:]]}))
 if not result['passed']:raise SystemExit(1)
if __name__=='__main__':main()
