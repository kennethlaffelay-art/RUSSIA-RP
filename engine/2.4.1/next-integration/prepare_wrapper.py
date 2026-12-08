"""Copy the frozen2.4 link wrapper and add only the separate multi-light branch."""
from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
def sha(b):return hashlib.sha256(b).hexdigest()
def rep(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def main():
    old=ROOT/'materials/material_link.cpp';source=old.read_text();assert sha(source.encode())=='8810cae0e42c8c3fd238ed8923f7a484ee45605c8a13f846443365c7e0435af5'
    source=rep(source,'#include "material_transform.h"','#include "material_transform.h"\n#include "../lighting/multi-directional-next/multi_transform.h"')
    source=rep(source,'Candidate candidate;const char* skinReason=nullptr;','Candidate candidate;const char* multiReason=nullptr;const char* skinReason=nullptr;')
    source=rep(source,'            makeSkinLightingCandidate(vs,fs,static_cast<unsigned>(maximum),candidate,skinReason)||',
        '            makeMultiDirectionalCandidate(vs,fs,static_cast<unsigned>(maximum),candidate,multiReason)||\n            makeSkinLightingCandidate(vs,fs,static_cast<unsigned>(maximum),candidate,skinReason)||')
    source=rep(source,'const bool varyingBudget=(skinReason&&std::string(skinReason)=="varying-budget")||',
        'const bool varyingBudget=(multiReason&&std::string(multiReason)=="varying-budget")||\n                                     (skinReason&&std::string(skinReason)=="varying-budget")||')
    out=HERE/'material_link.cpp';out.write_text(source,encoding='utf8',newline='\n')
    report={'schema':'rrp-isolated-scene-next-link-wrapper-v1','baselineWrapperSHA256':sha(old.read_bytes()),'nextWrapperSHA256':sha(out.read_bytes()),
        'multiBranchBeforeExisting':True,'existingNormalAdapterAndRollbackRetained':True,'productionSourcesModified':False}
    (HERE/'wrapper-proof.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
