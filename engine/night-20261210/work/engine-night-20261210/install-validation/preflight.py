"""Read-only package installation preflight on task-owned empty QA5610 only."""
from pathlib import Path
import hashlib,importlib.util,json,subprocess
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1]
s=importlib.util.spec_from_file_location('rrp_owned_qa',N/'android-lab/lab_common.py');qa=importlib.util.module_from_spec(s);s.loader.exec_module(qa)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 tc=json.loads((W/'work/unified-launch-20261206/toolchain/toolchain.json').read_text('utf8'))
 apk=W/'outputs/RUSSIA-RP-2.4.6.apk'
 for name,args in [('badging',['dump','badging',apk]),('manifest',['dump','xmltree',apk,'--file','AndroidManifest.xml'])]:
  p=qa.run([tc['aapt2'],*args],log=R/(name+'.txt'),timeout=120)
 name=qa.adb('emu','avd','name').stdout.decode().splitlines()[0].strip();assert name=='RussiaEngineEvening20261208'
 cfg=Path(json.loads((N/'android-lab/process.json').read_text())['AVD'])/'config.ini';assert sha(cfg)=='0c57c8a427fa050e244929721dc3160ec9eb437b8ecd319b0e93bef0f0862de4'
 results={}
 for key,args in [('abis',['getprop','ro.product.cpu.abilist']),('api',['getprop','ro.build.version.sdk']),('space',['df','-k','/data']),('packages',['pm','list','packages','-3']),('boot',['getprop','sys.boot_completed'])]:
  result=qa.adb('shell',*args,log=R/(key+'.txt')).stdout.decode('utf8','replace').strip();results[key]=result
 assert results['boot']=='1'
 b=(R/'badging.txt').read_text('utf8');results['badgingSummary']=[line for line in b.splitlines()if line.startswith(('package:','sdkVersion:','targetSdkVersion:','native-code:'))]
 m=(R/'manifest.txt').read_text('utf8');results['receiversAndActions']=[line.strip()for line in m.splitlines()if 'receiver'in line or 'android.intent.action.'in line]
 results.update(ownedAVD=name,configurationUnchanged=True,productionAPKInstalled=False,activityStarted=False,user5580Accessed=False)
 (R/'preflight.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(results))
if __name__=='__main__':main()
