"""Remove only the never-started package this exact QA fixture just installed."""
from pathlib import Path
import importlib.util,json,re,sys
R=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_update_fixture',R/'check_updates.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def main():
 assert sys.argv[1:]==['--reset-never-started-owned-fixture']
 m.check_device();receipt=json.loads((R/'result-20261209T231853Z/execution-receipt.json').read_text());assert receipt['status']=='failed'and receipt['steps'][0]['uid']==10171
 d=m.package();assert 'userId=10171'in d and 'versionCode=99'in d and re.search(r'User 0:.*stopped=true',d)
 assert 'firstInstallTime=2026-12-10 02:18:58'in d
 assert not m.qa.adb('shell','pidof',m.PKG,check=False).stdout.strip()
 path=m.qa.adb('shell','pm','path',m.PKG).stdout.decode().strip()[8:];assert re.fullmatch(r'/data/app/[A-Za-z0-9_./=+~-]+/base\.apk',path)
 assert m.qa.adb('shell','sha256sum',path,timeout=120).stdout.decode().split()[0]==m.CASES[0][3]
 before=m.qa.adb('shell','pm','list','packages','-3').stdout.decode().splitlines();assert len(before)==4 and all('graphics246qa'in x or x=='package:'+m.PKG for x in before)
 p=m.qa.adb('uninstall',m.PKG,log=R/'reset-owned-test-package-v2.txt');assert b'Success'in p.stdout
 after=m.qa.adb('shell','pm','list','packages','-3').stdout.decode().splitlines();assert set(after)==set(before)-{'package:'+m.PKG}
 (R/'reset-owned-test-package-v2.json').write_text(json.dumps({'schema':'rrp246-owned-package-fixture-reset-v1','onlyOwned5610Changed':True,'user5580Accessed':False,'previousUnusedTestUID':10171,'stoppedAndNoApplicationProcess':True,'installedSHA256VerifiedBeforeReset':m.CASES[0][3],'remainingThreeLABPackagesUnchanged':True},indent=2)+'\n');print('Owned never-started test package reset; three LAB packages unchanged.')
if __name__=='__main__':main()
