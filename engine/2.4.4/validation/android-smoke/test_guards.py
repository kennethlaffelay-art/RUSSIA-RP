"""Focused mutation-boundary tests; no device/tool/GPU operations."""
from datetime import datetime,timezone
import json,sys,uuid
import run_labs as runner
from lab_common import *
def main():
 checks=[]
 def reject(label,fn):
  try:fn()
  except (AssertionError,ValueError):checks.append(label);return
  raise AssertionError('Expected rejection: '+label)
 for pkg in('com.russiarp.client',PREFIX+'foreign',PREFIX+'arm64.other','com.russiarp.sceneabiqa64'):
  reject('foreign/main package '+pkg,lambda p=pkg:runner.owned_package(p))
 pkg=PREFIX+'arm64';reject('preexisting without owner',lambda:runner.check_existing_ownership(pkg,'a'*64,None))
 marker=OUT/('.guard-fixture-'+uuid.uuid4().hex);marker.write_bytes(b'owned-LAB-fixture')
 previous=runner.certificate;runner.certificate=lambda p:'c'*64
 try:
  base={'owner':'graphics244-q01a2324a','deviceSerial':SERIAL,'package':pkg,'APK':relative(marker),'APK_SHA256':sha(marker),'signerCertificateSHA256':'c'*64}
  assert runner.check_existing_ownership(pkg,base['APK_SHA256'],base);checks.append('known own APK hash and certificate accepted')
  for field,value in(('owner','foreign'),('deviceSerial','emulator-9999'),('package',PREFIX+'arm32'),('APK_SHA256','d'*64),('signerCertificateSHA256','e'*64)):
   row=dict(base);row[field]=value;reject('ownership mismatch '+field,lambda q=row:runner.check_existing_ownership(pkg,base['APK_SHA256'],q))
 finally:runner.certificate=previous;marker.unlink()
 reject('relative traversal source',lambda:source_file('../status.json'))
 reject('absolute source',lambda:source_file('C:/Users/vladi/.codex/private-lab/key'))
 reject('wrong native receipt pin',lambda:read_native_report(ROOT/'build/scene-build-report.json','0'*64))
 saved=sys.argv;previous=runner.adb;calls=[];runner.adb=lambda *a,**k:calls.append(a)
 try:
  sys.argv=['run_labs.py','--lab-report','unused','--allow-lab-install'];reject('EGL execution requires parent lease',runner.main);assert not calls
 finally:sys.argv=saved;runner.adb=previous
 result={'schema':'rrp-headless-LAB-install-guard-tests-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'passed':True,'checks':len(checks),'checkNames':checks,'noADBOrGPUExecuted':True,'mockedBoundary':'certificate verifier only for synthetic ownership records; actual APK certificates are officially verified by build_labs.py','sourceSHA256':{p.name:sha(p)for p in(OUT/'test_guards.py',OUT/'run_labs.py',OUT/'lab_common.py')}}
 p=OUT/'guard-verification.json';p.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'passed':True,'checks':len(checks),'sha256':sha(p)}))
if __name__=='__main__':main()
