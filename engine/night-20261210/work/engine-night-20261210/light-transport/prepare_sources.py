"""Bind only the twelve exact OFF V4 candidate/native source identities."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[2]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 parent=W/'work/engine-lighting-lab-20261209/spot-prototype-v4-manifest.json';assert sha(parent.read_bytes())=='d8ec37f02a949d9e4679834c720b6c91b6d17fdc445094e986f4341b1200afc8'
 m=json.loads(parent.read_bytes());assert len(m['profiles'])==12;rows=[];pins={parent.relative_to(W).as_posix():sha(parent.read_bytes())}
 lines=['#pragma once','#include "light_transport.h"','namespace rrp::night::lights {',
 'constexpr u8 hexNibble(char c)noexcept{return u8(c<=\'9\'?c-\'0\':c-\'a\'+10);}',
 'constexpr Digest digest(const char*text)noexcept{Digest out{};for(usize i=0;i<32;i++)out.bytes[i]=u8(hexNibble(text[i*2])*16+hexNibble(text[i*2+1]));return out;}',
 'static constexpr SourcePolicy QualifiedSources[]={']
 for i,row in enumerate(m['profiles'],1):
  hashes={}
  for kind in('candidate','native'):
   for stage in('vertex','fragment'):
    binding=row[kind][stage];p=W/binding['path'];b=p.read_bytes();assert len(b)==binding['bytes']and sha(b)==binding['sha256'];pins[binding['path']]=binding['sha256'];hashes[kind+'_'+stage]=sha(b)
  lines.append('{'+str(i)+',{digest("'+hashes['candidate_vertex']+'"),digest("'+hashes['candidate_fragment']+'")},{digest("'+hashes['native_vertex']+'"),digest("'+hashes['native_fragment']+'")}},')
  rows.append({'id':i,'flags':row['flags'],'quality':row['quality'],'digests':hashes})
 lines+=['};','static constexpr u32 QualifiedSourceCount=sizeof(QualifiedSources)/sizeof(QualifiedSources[0]);','}']
 p=R/'qualified_sources.h';b=('\n'.join(lines)+'\n').encode();assert not p.exists();p.write_bytes(b)
 report={'schema':'rrp-owned-light-source-policy-v1','sourceBinding':pins,'profiles':rows,'outputSHA256':sha(b),'generatorSHA256':sha(Path(__file__).read_bytes()),'runtimeEnabled':False,'nativeQueueIntegrationProven':False,'contract':'Exact candidate/native digest allowlist for a separately owned pass. Consumer build callback must authenticate actual bytes and exclusive program; these digests do not qualify arbitrary rewrite/fallback chains.'}
 out=R/'source-policy.json';assert not out.exists();out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'profiles':len(rows),'reportSHA256':sha(out.read_bytes())}))
if __name__=='__main__':main()
