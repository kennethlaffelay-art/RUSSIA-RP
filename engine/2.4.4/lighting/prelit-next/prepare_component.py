"""Derive a separate baked-color delta component, preserving the matte component."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;G=R.parents[1];W=G.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 manifest=G/'research/prelit-matte-inventory/prelit-profile-manifest.json';raw=manifest.read_bytes()
 assert sha(raw)=='babeaf1f6367625492ac9b533233b3051788d750f5ea2c580fdc58b84aa88643'
 m=json.loads(raw);assert m['exact243BinariesMatched'] and len(m['profiles'])==96
 pairs={};pins={}
 for row in m['profiles']:
  assert row['vertexColorSemanticFlag'] and row['actualShaderBakedRGBBit']=='0x8' and not row['BonesParameterPresent']
  assert row['nativeBakedAmbientStatement']=='ambEmissLight = AmbientLightColor * MaterialAmbient.xyz + GlobalColor.xyz * MaterialDiffuse.xyz;'
  assert row['nativeBakedAmbientUsesEmissive']is False
  stages=[]
  for stage in ('vertex','fragment'):
   ref=row['stages'][stage];b=(W/ref['path']).read_bytes();assert len(b)==ref['bytes']and sha(b)==ref['sha256'];s=b.decode('utf8');assert ')RRPPRELIT"'not in s and '\0'not in s
   stages.append(s);pins[ref['path']]=ref['sha256']
  pairs[tuple(stages)]=True
 lines=['#pragma once','namespace rrp::materials::prelit_detail {','struct SourcePair {const char* vertex;const char* fragment;};','inline constexpr SourcePair knownPairs[]={']
 for vertex,fragment in pairs:lines.append('{R"RRPPRELIT('+vertex+')RRPPRELIT",R"RRPPRELIT('+fragment+')RRPPRELIT"},')
 lines+=['};','}'];header=R/'known_prelit_profiles.h';header.write_text('\n'.join(lines)+'\n',encoding='utf8')
 source=(G/'lighting/matte-next/matte_transform.cpp').read_bytes();assert sha(source)=='e5cf00e0379c3bf8eaccb7559417a8ec34cf50dcfcb02a1cf856c5c6236cc29c'
 prefix=source.decode('utf8').split('bool makeMatteLightingCandidate(',1)[0].replace('matte_transform.h','prelit_transform.h').replace('known_matte_profiles.h','known_prelit_profiles.h').replace('matte_detail','prelit_detail')
 body=(R/'transform_body.inc').read_text('utf8')
 cpp=R/'prelit_transform.cpp';cpp.write_text(prefix+body+'\n}\n',encoding='utf8')
 report={'schema':'rrp-prelit-component-derivation-v1','nativeProfiles':96,'uniquePairs':len(pairs),'manifestSHA256':sha(raw),'originalMatteSourceSHA256':sha(source),'sourceStageSHA256':pins,'knownHeaderSHA256':sha(header.read_bytes()),'runtimeCPPSHA256':sha(cpp.read_bytes()),'bodySHA256':sha((R/'transform_body.inc').read_bytes()),'generatorSHA256':sha(Path(__file__).read_bytes()),'zeroLightPolicy':'Preserve original Out_Color; apply only Curve(Base+Dfragment)-Curve(Base+Dgouraud) when any native light RGB is nonzero.'}
 (R/'profiles-generation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'uniquePairs':len(pairs),'cppSHA256':report['runtimeCPPSHA256'],'headerSHA256':report['knownHeaderSHA256']}))
if __name__=='__main__':main()
