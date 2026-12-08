from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
 pairs=[];pins={}
 for flags in (0x2042,0x2062,0x2462):
  for quality in range(4):
   v=ROOT/'rewritten'/f'actual-{flags:08x}-quality{quality}.vertex.glsl'
   f=v.with_name(v.name.replace('.vertex.','.fragment.'))
   a,b=v.read_text('utf8'),f.read_text('utf8')
   pins[str(v.relative_to(ROOT))]=sha(v);pins[str(f.relative_to(ROOT))]=sha(f)
   if(a,b)not in pairs:pairs.append((a,b))
 header='#pragma once\n// Generated from pinned bounded MP + final Game captures.\n'
 header+='namespace rrp::materials::lighting_detail {\nstruct KnownPair {const char* vertex;const char* fragment;};\nstatic const KnownPair knownPairs[]={\n'
 for v,f in pairs:header+=' {R"RRP_LIGHT('+v+')RRP_LIGHT",R"RRP_LIGHT('+f+')RRP_LIGHT"},\n'
 header+='};\n}\n'
 (ROOT/'known_profiles.h').write_text(header,encoding='utf8',newline='\n')
 (ROOT/'known-profile-proof.json').write_text(json.dumps({'schema':'rrp-lighting-known-profiles-v1','uniqueShaderPairs':len(pairs),'inputSHA256':pins,'headerSHA256':sha(ROOT/'known_profiles.h')},indent=2)+'\n')
 print(json.dumps({'uniqueShaderPairs':len(pairs),'headerSHA256':sha(ROOT/'known_profiles.h')}))

if __name__=='__main__':main()
