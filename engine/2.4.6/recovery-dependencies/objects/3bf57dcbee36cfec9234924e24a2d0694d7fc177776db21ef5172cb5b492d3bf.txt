"""Separate experiment: necessary token predicates only on raw-byte misses."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
OUT=Path(__file__).resolve().parent;G=OUT.parents[1];W=G.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def save(p,b):
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_bytes(b)
def main():
 pins={};copies=[]
 for family,directory,stem,known,func in [('matte','matte-next','matte_transform','known_matte_profiles.h','makeMatteLightingCandidate'),('prelit','prelit-next','prelit_transform','known_prelit_profiles.h','makePrelitMatteCandidate'),('car','car-next','car_transform','known_car_profiles.h','makeCarReflectionCandidate')]:
  for name in(stem+'.cpp',stem+'.h',known):
   source=OUT/'phase1/lighting'/directory/name;raw=source.read_bytes();pins[source.relative_to(W).as_posix()]=sha(raw);new=raw
   if name.endswith('.cpp'):
    text=raw.decode();anchor='bool rawKnown(const std::string& vertex,const std::string& fragment) {';assert text.count(anchor)==1
    predicate='bool necessary(const Tokens& tokens) {\n    bool primary=false,environment=false,bones=false,reflection=false,vertexRGB=false;\n    for(size_t i=0;i<tokens.size();++i){const auto& t=tokens[i].text;primary|=t=="DirLightDirection";environment|=t=="EnvMapCoefficient";bones|=t=="Bones";reflection|=t=="Out_Refl";vertexRGB|=t=="GlobalColor"&&i+2<tokens.size()&&tokens[i+1].text=="."&&tokens[i+2].text=="xyz";}\n'
    expression={'matte':'primary&&!environment&&!bones&&!vertexRGB','prelit':'primary&&!environment&&!bones&&vertexRGB','car':'reflection&&environment&&!bones'}[family]
    predicate+='    (void)primary;(void)reflection;(void)vertexRGB;return '+expression+';\n}\n';text=text.replace(anchor,predicate+anchor)
    old='(!rawKnown(vertex,fragment)&&!known(v,f))';assert text.count(old)==1;text=text.replace(old,'(!rawKnown(vertex,fragment)&&(!necessary(v)||!known(v,f)))');new=text.encode()
   target=OUT/'phase2/lighting'/directory/name;save(target,new);copies.append({'origin':source.relative_to(W).as_posix(),'target':target.relative_to(W).as_posix(),'originSHA256':sha(raw),'targetSHA256':sha(new)})
  wrapper='#define '+family+'_detail phase2_'+family+'_detail\n#define '+func+' Phase2'+family.title()+'\n#include "phase2/lighting/'+directory+'/'+stem+'.cpp"\n'
  wrapper+='extern "C" unsigned Phase2'+family.title()+'NecessaryKnownPairs(){using namespace rrp::materials::phase2_'+family+'_detail;unsigned n=0;for(const auto& p:knownPairs){Tokens v;if(!lex(p.vertex,v)||!necessary(v))return 0;++n;}return n;}\n'
  save(OUT/('phase2_'+family+'.cpp'),wrapper.encode())
 fixture=(OUT/'selector_fixture.cpp').read_bytes().decode().replace('phase1','phase2').replace('Phase1','Phase2')
 fixture=fixture.replace('using Clock=std::chrono::steady_clock;','using Clock=std::chrono::steady_clock;\nextern "C" unsigned Phase2MatteNecessaryKnownPairs();extern "C" unsigned Phase2PrelitNecessaryKnownPairs();extern "C" unsigned Phase2CarNecessaryKnownPairs();')
 fixture=fixture.replace('unsigned positives=0,rawHits=0,commentFallback=0,whiteFallback=0;','const unsigned necessaryCounts[]={Phase2MatteNecessaryKnownPairs(),Phase2PrelitNecessaryKnownPairs(),Phase2CarNecessaryKnownPairs()};for(unsigned n:necessaryCounts)check(n>0,"necessary predicates accept every known source");\n unsigned positives=0,rawHits=0,commentFallback=0,whiteFallback=0;')
 fixture=fixture.replace('std::cout<<"],\\\"CPUOnly', 'std::cout<<"],\\\"CPUOnly')
 # A standalone field binds the full allowlist necessity check without changing its decisions.
 fixture=fixture.replace('<<",\\\"nativePositiveRows\\\":"<<positives','<<",\\\"necessaryKnownPairCounts\\\":["<<necessaryCounts[0]<<\',\'<<necessaryCounts[1]<<\',\'<<necessaryCounts[2]<<"],\\\"nativePositiveRows\\\":"<<positives')
 save(OUT/'selector_phase2_fixture.cpp',fixture.encode())
 report={'schema':'rrp-selector-phase2-necessary-token-experiment','createdUTC':datetime.now(timezone.utc).isoformat(),'sourceBinding':pins,'copies':copies,'predicateAppliedOnlyAfterRawByteMiss':True,'allPassingInputsStillRequireRawExactOrFullOriginalKnown':True,'productionModified':False,'runtimeEnabled':False}
 p=OUT/'phase2-preparation.json';save(p,(json.dumps(report,indent=2)+'\n').encode());print(json.dumps({'sha256':sha(p.read_bytes()),'sourceFiles':len(copies)}))
if __name__=='__main__':main()
