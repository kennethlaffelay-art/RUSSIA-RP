"""Pin exactly 12 already-generated V7 shader pairs; do not modify shaders."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[2]
P=W/'work/engine-night-20261210/lights/translation-research/proposal-v7/relative-light-v7-manifest-v2.json'
PIN='0718951f0b5c783393330c03787ad07af6d892f3894f7a99f65dd3bda5b9e8fa'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 raw=P.read_bytes();assert sha(raw)==PIN;m=json.loads(raw);assert len(m['profiles'])==12
 lines=['#pragma once','#include "backend.h"','namespace rrp::night::lights::v7_backend {','constexpr u8 hexNibble(char c)noexcept{return u8(c<=\'9\'?c-\'0\':c-\'a\'+10);}','constexpr Digest digest(const char*text)noexcept{Digest out{};for(usize i=0;i<32;i++)out.bytes[i]=u8(hexNibble(text[i*2])*16+hexNibble(text[i*2+1]));return out;}','static constexpr SourcePolicy QualifiedSources[]={']
 rows=[]
 for i,p in enumerate(m['profiles'],1):
  for kind in('candidate','native'):
   for stage in('vertex','fragment'):
    row=p[kind][stage];data=(W/row['path']).read_bytes();assert len(data)==row['bytes']and sha(data)==row['sha256']
  d=lambda kind,stage:'digest("'+p[kind][stage]['sha256']+'")'
  lines.append('{'+str(i)+',{' +d('candidate','vertex')+','+d('candidate','fragment')+'},{'+d('native','vertex')+','+d('native','fragment')+'}},')
  rows.append({'id':i,'flags':p['flags'],'quality':p['quality'],'candidate':p['candidate'],'baseline':p['native']})
 lines+=['};','constexpr u32 QualifiedSourceCount=sizeof(QualifiedSources)/sizeof(QualifiedSources[0]);','}']
 header='\n'.join(lines)+'\n';out=R/'qualified_sources_v7.h';assert not out.exists();out.write_text(header)
 report={'schema':'rrp-v7-exclusive-source-policy-v1','runtimeEnabled':False,'actualGame':False,'manifest':{'path':P.relative_to(W).as_posix(),'bytes':len(raw),'sha256':PIN},'policyCount':12,'logicalUniformObjects':14,'floatLanes':48,'profiles':rows,'generatedHeaderSHA256':sha(out.read_bytes()),'generatorSHA256':sha(Path(__file__).read_bytes()),'scope':'Exact V7 candidate source pairs only; a policy entry does not prove a linked program, renderer ownership or safe geometry/raster range.'}
 p=R/'source-policy.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'sourcePolicySHA256':sha(p.read_bytes()),'headerSHA256':sha(out.read_bytes()),'pairs':len(rows)}))
if __name__=='__main__':main()
