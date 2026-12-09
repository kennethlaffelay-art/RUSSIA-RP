"""Preserve storage failure; derive owned-QA launcher-handle cleanup fixture."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent
p=R/'check_updates_v2.py';old=p.read_bytes();s=old.decode('utf8')
anchor='   check_device();apk=W/\'outputs\'/name;assert qa.sha(apk)==digest'
assert s.count(anchor)==1
s=s.replace(anchor,"""   check_device()
   # The blank QA Nexus launcher retains deleted icon-resource APK descriptors.
   # Stop only this owned QA system launcher to release those old test APKs.
   qa.adb('shell','am','force-stop','com.google.android.apps.nexuslauncher',log=out/(label+'.owned-launcher-stop.txt'))
   qa.adb('shell','df','-k','/data',log=out/(label+'.storage-before.txt'))
   apk=W/'outputs'/name;assert qa.sha(apk)==digest""")
s=s.replace("'steps':[]}","'ownedQALauncherStoppedBeforeEveryInstall':True,'steps':[]}")
out=R/'check_updates_v3.py';assert not out.exists();out.write_bytes(s.encode('utf8'))
reset=(R/'reset_owned_fixture.py').read_text('utf8')
for a,b in [('result-20261209T231727Z','result-20261209T231853Z'),('10170','10171'),('versionCode=100','versionCode=99'),('2026-12-10 02:17:32','2026-12-10 02:18:58'),('m.CASES[1][3]','m.CASES[0][3]'),('reset-owned-test-package.txt','reset-owned-test-package-v2.txt'),('reset-owned-test-package.json','reset-owned-test-package-v2.json')]:assert a in reset;reset=reset.replace(a,b)
(R/'reset_owned_fixture_v2.py').write_text(reset)
(R/'fixture-v3-derivation.json').write_text(json.dumps({'schema':'rrp246-package-fixture-storage-v1','originalSHA256':hashlib.sha256(old).hexdigest(),'newSHA256':hashlib.sha256(out.read_bytes()).hexdigest(),'cause':'Root lsof observed Nexus launcher PID923 holding deleted375270889B and375287357B prior test APKs (750558246B total); df used1233372KiB versus du548020KiB.','resolution':'Stop only task-owned QA Nexus launcher before each installation to release obsolete icon-resource file descriptors. No app data/cache directory is deleted. Preserve insufficient-storage failure.','APKModified':False,'AVDPartitionResized':False,'physicalPhoneClaim':False},indent=2)+'\n')
