"""Pin complete captured native shader pairs; do not generate original GLSL."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[3]
M=W/'work/engine-graphics-20261209/research/graphics-audit/matte-profile-manifest.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 raw=M.read_bytes();assert sha(raw)=='e8071209ea96c59a2be4d0e0c2920b563877a859a214b8928504c6f7c2d92f19'
 data=json.loads(raw);assert data['exact243BinariesMatched'] and len(data['profiles'])==96
 pairs={};pins={}
 for row in data['profiles']:
  assert row['directionalCount']in(1,2,3) and not row['BonesParameterPresent'] and not row['vertexColorSemanticFlag']
  sources=[]
  for stage in ('vertex','fragment'):
   ref=row['stages'][stage];b=(W/ref['path']).read_bytes();assert sha(b)==ref['sha256'] and len(b)==ref['bytes'];s=b.decode('utf8')
   assert ')RRPMATTE"'not in s and '\0'not in s and len(b)<=65536;sources.append(s);pins[ref['path']]=ref['sha256']
  pairs[tuple(sources)]=True
 lines=['#pragma once','namespace rrp::materials::matte_detail {','struct SourcePair {const char* vertex;const char* fragment;};','inline constexpr SourcePair knownPairs[]={']
 for vertex,fragment in pairs:lines.append('{R"RRPMATTE('+vertex+')RRPMATTE",R"RRPMATTE('+fragment+')RRPMATTE"},')
 lines+=['};','}'];p=R/'known_matte_profiles.h';p.write_text('\n'.join(lines)+'\n',encoding='utf8')
 report={'schema':'rrp-morning-matte-allowlist-generation-v1','nativeProfiles':96,'uniquePairs':len(pairs),'manifestSHA256':sha(raw),'sourceSHA256':pins,'headerSHA256':sha(p.read_bytes()),'headerBytes':p.stat().st_size,'originalShaderSourcesHandwritten':False,'generatorSHA256':sha(Path(__file__).read_bytes())}
 (R/'profiles-generation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'uniquePairs':len(pairs),'headerBytes':p.stat().st_size,'headerSHA256':report['headerSHA256']}))
if __name__=='__main__':main()
