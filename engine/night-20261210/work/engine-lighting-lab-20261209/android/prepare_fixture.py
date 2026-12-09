"""Derive a standalone OFF spotlight fixture; no install or device commands."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;L=R.parent;W=L.parents[1]
OLD=W/'work/engine-graphics-20261209/research/world-dynamic-fragment/independent-v3/android/point_fixture.cpp'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 raw=OLD.read_bytes();s=raw.decode();prefix=s[:s.index('struct Case{')]
 prefix=prefix.replace('#include "point_sources.h"','#include "spot_sources.h"').replace('metadataChecks=0;','metadataChecks=0,pointExact=0;')
 body=(R/'fixture_body.inc').read_bytes().decode();text=(prefix+body).encode()
 target=R/'spot_fixture.cpp';assert not target.exists();target.write_bytes(text)
 manifest=L/'spot-prototype-v4-manifest.json';assert sha(manifest.read_bytes())=='d8ec37f02a949d9e4679834c720b6c91b6d17fdc445094e986f4341b1200afc8'
 m=json.loads(manifest.read_bytes());pins={str(manifest.relative_to(W)).replace('\\','/'):sha(manifest.read_bytes())}
 lines=['struct Source{const char* flags;int quality;bool fog,alphaModulate;const char* nativeVertex;const char* nativeFragment;const char* pointVertex;const char* pointFragment;const char* candidateVertex;const char* candidateFragment;};','static const Source sources[]={']
 for row in m['profiles']:
  parts=[]
  for kind in('native','parentV3','candidate'):
   for stage in('vertex','fragment'):
    b=row[kind][stage];p=W/b['path'];data=p.read_bytes();assert len(data)==b['bytes']and sha(data)==b['sha256'];pins[b['path']]=b['sha256'];t=data.decode();assert ')RRPGLSL"'not in t;parts.append('R"RRPGLSL('+t+')RRPGLSL"')
  lines.append('{'+','.join([json.dumps(row['flags']),str(row['quality']),str(row['flags']!='0x2a').lower(),str(row['flags']=='0x42e').lower(),*parts])+'},')
 lines.append('};');header=R/'spot_sources.h';assert not header.exists();header.write_bytes(('\n'.join(lines)+'\n').encode())
 for p in(Path(__file__).resolve(),R/'fixture_body.inc',target,header):pins[p.relative_to(W).as_posix()]=sha(p.read_bytes())
 out=R/'source-receipt.json';assert not out.exists();out.write_text(json.dumps({'schema':'rrp-OFF-spot-v4-Android-fixture-source-v1','sourceBinding':pins,'reusedUtilityPrefix':{'path':OLD.relative_to(W).as_posix(),'sha256':sha(raw)},'newUniformTransport':'LAB GLES explicit only','actualGame':False,'runtimeEnabled':False},indent=2)+'\n')
 print(json.dumps({'sourceFiles':len(pins),'receiptSHA256':sha(out.read_bytes())}))
if __name__=='__main__':main()
