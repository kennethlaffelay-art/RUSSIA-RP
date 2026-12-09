"""Seal append-only mip-policy research; verify exact report and dependency pins."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
OUT=Path(__file__).resolve().parent
WS=OUT.parents[5]
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):return {'path':p.relative_to(WS).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def main():
 reports={n:json.loads((OUT/n).read_text('utf8'))for n in('proof-v1.json','top-mip-policy-proof-v1.json','before-after-proof-v1.json')}
 for n,d in reports.items():
  assert d['status']=='passed' and d['GLDriverOrAndroidGameExecuted'] is False
  for dep in d['dependencies']:
   assert sha((WS/dep['path']).read_bytes())==dep['sha256'],dep['path']
 original=reports['proof-v1.json'];top=reports['top-mip-policy-proof-v1.json'];pair=reports['before-after-proof-v1.json']
 abi_counts={}
 for abi in original['ABIs']:
  getter_cases=sum(len(r['checks'])for r in original['ABIs'][abi]['actualGetterAndProxyCases'])
  assert getter_cases==6 and len(top['ABIs'][abi]['cases'])==18 and len(pair['ABIs'][abi]['cases'])==4
  assert original['ABIs'][abi]['GameSHA256']==top['ABIs'][abi]['GameSHA256']==pair['ABIs'][abi]['GameSHA256']
  assert original['ABIs'][abi]['MPSHA256']==top['ABIs'][abi]['MPSHA256']==pair['ABIs'][abi]['MPSHA256']
  abi_counts[abi]={'SDKFlagGetterAndProxyCases':getter_cases,'topMipPolicyCases':18,'exactRecordBeforeAfterCases':4,'GameSHA256':original['ABIs'][abi]['GameSHA256'],'MPSHA256':original['ABIs'][abi]['MPSHA256']}
 assert sha((WS/pair['candidateReport']['path']).read_bytes())==pair['candidateReport']['sha256']
 result={'schema':'rrp-mip-policy-curated-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-readonly-finite-slices','scope':'Pinned actual APK2.4.3 Game/MP code in bounded Unicorn VMs; no Android runtime or GPU. Separate append-only refinement, not a change to earlier sealed reports.','canonicalReports':[pin(OUT/n)for n in reports],'sources':[pin(OUT/n)for n in('probe_mip_policy.py','probe_top_mip_policy.py','probe_before_after.py','curate_mip_policy.py')],'guide':pin(OUT/'CURRENT.ru.txt'),'ABIs':abi_counts,'findings':[{'id':'SDK-local-disable-flag','status':'proved-conditional-local','summary':'MP SDK disableMipChainForce is a one-byte NOBITS/default0 field. Actual local MP GetMipCount returns1 with flag1; actual original Game GetMipCount stays10 for tested full chains. MP total-size proxy targets original Game via dlsym; model bridge is explicit, actual Android symbol self-binding not proved.'},{'id':'MP-top-mip-policy','status':'proved-finite-native-slice','summary':'A separate MP LoadFullTexture postdecode branch reads Game-base RQCaps[8]. With original mip flag, width>=5, valid category index/pointer, category value!=10 and entry lowflags!=7, it forwards a half-resolution container starting after exactly original encoded level0. The remaining chain is retained; source bytes are unchanged.'},{'id':'g23-before-after-quality-interaction','status':'proved-exact-record-conditional','texture':pair['textureName'],'summary':'Pinned pre-generation23 single-level BC1 and current mip-chain record have identical encoded level0. Native MP forwards512x512 before and256x256 after under cap8=1 and eligible metadata; cap8=0 forwards512x512 for both. Device chip/cap8, actual metadata and successful hook remain unobserved.'}],'priorities':[{'priority':1,'action':'When an authorized physical-device test becomes available, record actual selected bank/format, Game resolved RQCaps address/bytes, cached chip, category/entry values and forwarded width/mip/pointer offset. Hash APK and manifest; compare same scene/texture. Do not equate bank source size with runtime width.'},{'priority':2,'action':'Before future asset mip activation, finite-check before/after headers through current native quality policy. Preserve mip-chain and encoded top bytes, and qualify whether level0 remains selected on intended profiles.'},{'priority':3,'action':'If product quality policy needs adjustment, implement an explicit scoped source-level quality decision after device evidence. Do not globally clear RQCaps[8]: it is shared by other renderer/streaming decisions. Do not reuse the MP-local disable flag as proof of Game behavior.'}],'unknowns':['Actual Android dynamic symbol resolution/interposition and hook-install success','Actual phone cached deviceChip and resulting RQCaps bytes','Native metadata parse values for the active physical bank, category and per-entry flags','Driver/GPU appearance, scene streaming, concurrency, performance and memory on device','Behavior of every317 candidate variant record; exact pair is one record, guards cover three positive formats'],'noProductionOrCacheMutation':True,'priorSealedReportsModified':False}
 dest=OUT/'curated.json';assert not dest.exists();dest.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps(pin(dest),ensure_ascii=False));print(json.dumps(pin(OUT/'CURRENT.ru.txt'),ensure_ascii=False))
if __name__=='__main__':main()
