"""Isolate source-exact baselines and an exact-byte positive-only fastpath."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
OUT=Path(__file__).resolve().parent;G=OUT.parents[1];W=G.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def save(p,b):
 p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists():assert p.read_bytes()==b
 else:p.write_bytes(b)
def main():
 pins={};copies=[]
 p=G/'materials/material_transform.h';save(OUT/'shared/material_transform.h',p.read_bytes());pins[p.relative_to(W).as_posix()]=sha(p.read_bytes())
 families=[('matte','matte-next','matte_transform','known_matte_profiles.h','makeMatteLightingCandidate'),('prelit','prelit-next','prelit_transform','known_prelit_profiles.h','makePrelitMatteCandidate'),('car','car-next','car_transform','known_car_profiles.h','makeCarReflectionCandidate')]
 for family,directory,stem,known,func in families:
  for kind in('baseline','phase1'):
   target=OUT/kind/'lighting'/directory
   for name in(stem+'.cpp',stem+'.h',known):
    source=G/'lighting'/directory/name;raw=source.read_bytes();pins[source.relative_to(W).as_posix()]=sha(raw);new=raw
    if name.endswith('.h')and name!=known:new=raw.replace(b'../../materials/material_transform.h',b'../../../shared/material_transform.h')
    if kind=='phase1'and name.endswith('.cpp'):
     text=raw.decode();old='!lex(vertex,v)||!lex(fragment,f)||!known(v,f)';assert text.count(old)==1
     helper='bool rawKnown(const std::string& vertex,const std::string& fragment) {\n    for(const auto& source:knownPairs)if(vertex==source.vertex&&fragment==source.fragment)return true;\n    return false;\n}\n'
     anchor='bool known(const Tokens& v,const Tokens& f) {';assert text.count(anchor)==1;text=text.replace(anchor,helper+anchor)
     text=text.replace(old,'!lex(vertex,v)||!lex(fragment,f)||(!rawKnown(vertex,fragment)&&!known(v,f))');new=text.encode()
    save(target/name,new);copies.append({'origin':source.relative_to(W).as_posix(),'target':(target/name).relative_to(W).as_posix(),'originSHA256':sha(raw),'targetSHA256':sha(new),'change':'positive raw pair check only'if kind=='phase1'and name.endswith('.cpp')else'Candidate include path only'if name.endswith('.h')and name!=known else'byte-exact copy'})
   wrapper='#define '+family+'_detail '+kind+'_'+family+'_detail\n#define '+func+' '+('Baseline'if kind=='baseline'else'Phase1')+family.title()+'\n#include "'+kind+'/lighting/'+directory+'/'+stem+'.cpp"\n'
   save(OUT/(kind+'_'+family+'.cpp'),wrapper.encode())
 manifests=[('matte',G/'research/graphics-audit/matte-profile-manifest.json'),('prelit',G/'research/prelit-matte-inventory/prelit-profile-manifest.json'),('car',G/'lighting/car-next/profiles.json')]
 input_lines=['struct Input{const char* family;const char* flags;unsigned quality;const char* vertex;const char* fragment;};','static const Input inputs[]={'];counts={}
 for family,p in manifests:
  raw=p.read_bytes();pins[p.relative_to(W).as_posix()]=sha(raw);m=json.loads(raw);rows=m.get('profiles',m.get('exactRows'));counts[family]=len(rows)
  for row in rows:
   stages=row.get('stages',row.get('source',{}));parts=[]
   if family=='car':
    stages={stage:{'path':(G/'research/car-feasibility/rewritten'/f"actual-{int(row['flags'],16):08x}-mpq0-gq{row['quality']}.{stage}.glsl").relative_to(W).as_posix(),'sha256':row[stage+'SHA256']}for stage in('vertex','fragment')}
   if not stages:raise ValueError((family,list(row)))
   for stage in('vertex','fragment'):
    binding=stages[stage];path=W/binding['path'];data=path.read_bytes();assert sha(data)==binding['sha256'];pins[binding['path']]=binding['sha256'];parts.append(json.dumps(data.decode()))
   input_lines.append('{'+','.join([json.dumps(family),json.dumps(row.get('flags','unknown')),str(row.get('quality',row.get('GameQuality',0))),*parts])+'},')
 input_lines.append('};');save(OUT/'inputs.h',('\n'.join(input_lines)+'\n').encode())
 result={'schema':'rrp-selector-positive-raw-fastpath-phase1-isolation','createdUTC':datetime.now(timezone.utc).isoformat(),'sourceBinding':pins,'copies':copies,'nativeInputRows':counts,'productionFilesModified':False,'runtimeEnabled':False,'fact':'Original known() tokenizes known pairs once through a function-static cache; experiment skips that cache only for byte-exact positive pairs. Incoming lexer and structural edit checks are unchanged.'}
 p=OUT/'phase1-preparation.json';save(p,(json.dumps(result,indent=2)+'\n').encode());print(json.dumps({'nativeInputRows':counts,'sourcePins':len(pins),'receiptSHA256':sha(p.read_bytes())}))
if __name__=='__main__':main()
