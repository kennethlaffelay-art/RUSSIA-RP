from pathlib import Path
import hashlib,json,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 build=json.loads((ROOT/'build-report.json').read_text());cpu=json.loads((ROOT/'parser-verification.json').read_text());gpu=json.loads((ROOT/'host-gradient-verification.json').read_text())
 assert build['passed']and cpu['passed']and gpu['passed']
 for name,pin in build['sourcePins'].items():assert sha(WS/name)==pin
 assert sha(ROOT/'gradient-version-probe.so')==build['probeSHA256']==cpu['probeSHA256']
 assert cpu['buildReceiptSHA256']==sha(ROOT/'build-report.json')and cpu['testSourceSHA256']==sha(ROOT/'test_probe.py')
 assert gpu['parserReceiptSHA256']==sha(ROOT/'parser-verification.json')and gpu['sourceSHA256']==sha(ROOT/'test_host_gradient.py')
 files=['before.cpp','after.cpp','build_probe.py','test_probe.py','test_host_gradient.py','build-report.json','parser-verification.json','host-gradient-verification.json','README.ru.txt','seal_probe.py']
 for value in cpu['stages'].values():assert sha(ROOT/value['file'])==value['sha256'];files.append(value['file'])
 for value in gpu['files'].values():assert sha(ROOT/value['path'])==value['sha256'];files.append(value['path'])
 pins={n:sha(ROOT/n)for n in files};out={'schema':'rrp-late-gradient-version-source-qualification-v1','passed':True,'frozen':True,'pins':pins,'probeSHA256':cpu['probeSHA256'],'sourceBindings':build['sourcePins'],'actualCppCases':cpu['caseCount'],'actualCppParserCalls':cpu['actualCppParserCalls'],'actualHostGLChecks':gpu['checks'],'actualGLVersion':gpu['actualGLVersion'],'VMMapBytes':cpu['boundedVMMapBytes'],'VMHeapBytes':cpu['allocatorBytes'],'old242Modified':False,'GLInVM':False,'physicalGameFrame':False,'AVDStarted':False,'productionAPKChangedByThisTask':False,'imageEffectScope':'shared0x10 untextured gradient component, same qualified math; version gate compatibility fix'}
 (ROOT/'gradient-version-qualification.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'passed':True,'sealSHA256':sha(ROOT/'gradient-version-qualification.json'),'parserSHA256':sha(ROOT/'parser-verification.json'),'hostSHA256':sha(ROOT/'host-gradient-verification.json')}))
if __name__=='__main__':main()
