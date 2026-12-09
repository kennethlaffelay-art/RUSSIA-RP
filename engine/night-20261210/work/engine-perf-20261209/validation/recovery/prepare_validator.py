"""Derive a245 full-restore validator without changing the frozen244 source."""
from pathlib import Path
import hashlib,json
W=Path(__file__).resolve().parents[4]
OLD=W/'work/engine-graphics-20261209/validation/recovery/verify_full_candidate_restore.py'
OUT=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 raw=OLD.read_bytes();assert sha(raw)=='f0328640aa4bd49a6be03ac8e6a02e64c01241199e6dddae26bff6352572b032';s=raw.decode('utf8')
 assert s.count('engine-graphics-20261209')==2;s=s.replace('engine-graphics-20261209','engine-perf-20261209')
 changes=[('39567ca4b6cd58712582e8ef9db618552e663a67ce6eb1fbbedfe6dac2ff9132','a62db8e781af2cb8c5f346543558bab13f23ce0dcad3f72e15e0ceacd1058878'),('314740203267724b963c6175b49b685d4fed4a2ca1e7e2cc4311389f50d3a217','1a245a0c5a206b80546e68d8d289c243f3d3a38ec9cdc616f28e8e4e5569b479'),("EXPECTED_BASE='b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae'","EXPECTED_BASE='3bc8dba8a0b89bda86df9f20c20fadcd7459d9aac205bf0cd8842cd2d036f04d'"),("EXPECTED_APKS={'full':'3bc8dba8a0b89bda86df9f20c20fadcd7459d9aac205bf0cd8842cd2d036f04d','compat':'4b01645eed9577de22f5c895d0e4e8adf34b8dddba445ea80f28127306d33061'}","EXPECTED_APKS={'full':'f08bf434f1c454166a2da72baa3d41f581ca3bb86c5555541f943ed2d88a2b31','compat':'2e849236a6847a33ff3afba368ee5878062f232850404954781e0e41702e3b55'}"),("len(deps['files'])==86","len(deps['files'])==266"),("'dependencyRows':86","'dependencyRows':266")]
 for a,b in changes:assert a in s,a;s=s.replace(a,b)
 needle='  no_collisions(list(planned));assert len(planned)<=4352'
 insert="""  assert len(set(dep_targets))==266
  required_name=PREFIX+'recovery-dependencies/required-stage-files.json';required_raw=z.read(required_name);required=unique_json(required_raw)
  assert required['fileCount']==len(required['files'])==147
  required_targets=set()
  for row in required['files']:
   target=safe(row['path']).as_posix();assert target.startswith(PREFIX)and target in planned and target not in required_targets
   assert planned[target]['sha256']==row['sha256']and planned[target]['bytes']==row['bytes'];required_targets.add(target)
  assert sum(row['bytes']for row in required['files'])==required['totalBytes']
"""
 assert needle in s;s=s.replace(needle,insert+needle)
 s=s.replace('  new_disk_bound=total+planned_bytes','  assert set(native_rows).issubset(required_targets)\n  new_disk_bound=total+planned_bytes')
 for field in ('activeNativeInputsVerified','nativeInputsVerified'):
  s=s.replace("'"+field+"':native_verified","'requiredStageFilesVerified':len(required_targets),'requiredStageManifestSHA256':hashlib.sha256(required_raw).hexdigest(),'"+field+"':native_verified")
 target=OUT/'verify_full_candidate_restore.py';assert not target.exists();compile(s,str(target),'exec');target.write_text(s,'utf8')
 report={'schema':'rrp-full-restore245-validator-derivation-v1','origin':OLD.relative_to(W).as_posix(),'originSHA256':sha(raw),'target':target.relative_to(W).as_posix(),'targetSHA256':sha(target.read_bytes()),'changes':['245prefix/base/APK/native/restorer pins','266exactdependencyrows+147required-stage inclusion/SHA/bytes','newprivateengine-perf UUIDroot'],'preservedGuards':['4096members/16MiBfile/128MiBtotal','fullCRC/SHA/name/filetype/targetplan preflight beforewrites','exclusivefreshUUID/nooverwrites/nodeletes','Windows extended-path fs wrapper','isolated Python-I-B reviewedfile-copyrestorer only','300MiBdisk/512MiBmemory declaredbound'],'networkOrNativeCodeExecution':False}
 (OUT/'validator-derivation.json').write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps(report))
if __name__=='__main__':main()
