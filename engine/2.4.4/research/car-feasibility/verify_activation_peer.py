"""Read-only independent ELF/receipt checks; does not execute native code/GL."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];WS=ROOT.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 d=ROOT/'research/material-activation-audit';proof=d/'current314-replay/activation-proof.json';j=json.loads(proof.read_text());assert len(j['cases'])==j['caseCount']==32
 for x in j['sourceBinding']:assert sha((WS/x['path']).read_bytes())==x['sha256']
 spec=importlib.util.spec_from_file_location('rrp_peer_elf',WS/'work/scene-upgrade-20261206/native-research/audit_shadows.py');e=importlib.util.module_from_spec(spec);spec.loader.exec_module(e)
 cars={(x['flags'],x['controlledGameQuality']):x for x in json.loads((OUT/'final-capture-proof.json').read_text())['profiles']};abis={};source_calls=0;car_matches=0
 with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   b=z.read('lib/'+abi+'/libGame.so');elf=e.ELF(b);sym=elf.by_name['_ZN9ES2Shader5BuildEPKcS1_'];begin=sym['address']&~1;end=begin+sym['size'];lines=e.disassemble(elf,sym);instructions={int(x['address'],16):x for x in lines}
   rel=next(s for s in elf.sections if s['name']==('.rela.plt' if elf.bits==64 else '.rel.plt'));slots=[]
   for off in range(rel['offset'],rel['offset']+rel['size'],rel['entsize']):
    address,info=struct.unpack_from('<QQ' if elf.bits==64 else '<II',b,off);idx=info>>(32 if elf.bits==64 else 8)
    if elf.symbols[idx]['name']=='glLinkProgram':slots.append(address)
   assert len(slots)==1;selected=[x for x in j['cases']if x['abi']==abi];assert len(selected)==16;callers=set()
   for row in selected:
    assert sha(b)==row['GameSHA256'];assert row['staticContract']['buildRange']['bodySHA256']==sha(elf.bytes(begin,sym['size']));assert row['runtimeBuildBodyUnchangedAtLinkBoundary']
    assert int(row['staticContract']['dynamicPLT']['DT_JMPREL'],16)==rel['address']and row['staticContract']['dynamicPLT']['DT_PLTRELSZ']==rel['size']
    assert [int(x['slot'],16)for x in row['linkSlots']]==slots
    for item in row['inputStages'].values():assert sha((WS/item['path']).read_bytes())==item['sha256']
    calls=[x for x in row['events']if x['API']=='glLinkProgram'];assert len(calls)==1;lr=int(calls[0]['maskedCaller'],16);assert begin<=lr<end;assert instructions[lr-4]['op']in('bl','blx');callers.add(hex(lr))
    sources=[x for x in row['events']if x['API']=='glShaderSource'];assert len(sources)==2
    assert sorted((x['source']['bytes'],x['source']['sha256'])for x in sources)==sorted((x['bytes'],x['sha256'])for x in row['rewrittenInputs'].values())
    for item in sources:assert item['source']==item['CString']and item['explicitSignedLength']==item['source']['bytes'];source_calls+=1
    if row['profile'].startswith('native-car'):
     known=cars[('0x1002022',row['qualityControlled'])];assert {s:row['rewrittenInputs'][s]['sha256']for s in('vertex','fragment')}=={s:known['stages'][s]['sha256']for s in('vertex','fragment')};car_matches+=1
   abis[abi]={'GameSHA256':sha(b),'uniqueLinkSlot':hex(slots[0]),'maskedNativeLinkCallers':sorted(callers),'nativeBLBeforeEveryCallerVerified':True}
 assert source_calls==64 and car_matches==8
 result={'schema':'rrp-native-material-activation-independent-review-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-read-only-native-boundary-review','proof':proof.relative_to(ROOT).as_posix(),'proofSHA256':sha(proof.read_bytes()),'sourceSHA256':sha((d/'probe_activation.py').read_bytes()),'reviewVerifierSHA256':sha(Path(__file__).read_bytes()),'reviewer':'miniapp_backend','cases':32,'effectiveGlShaderSourceLengthChecks':64,'clear6CarStagesMatchExactKnownCapturedPairs':8,'ABIs':abis,'resolvedFindings':['Explicit signed glShaderSource lengths now determine the effective API bytes and exactly match rewritten stage hashes.','The car input now uses clearbit6/bit24/Dir1 native0x1002022; all8 ABI-quality outputs match the exact allowlisted car captures.','Current314 replay binds current final material_bridge.cpp directly; earlier immutable receipts remain untouched.'],'reviewLimits':['Peer independently re-read ELF body/call instructions/PLT records and receipts; it did not rerun VM or GL.','Shader compile statuses and GL objects are synthetic; VM stops at glLinkProgram, before real driver linking.','Real Android loader relocation, dlsym identity, mprotect/GOT publication, foreign interception and runtime startup are not executed.','Two reflective inputs are previously captured native sources; this tests their routing through the processor, not complete MP startup pipeline.','No actual installed Game hook, production frame, phone or FPS claim.'],'blockingFindings':[]}
 out=OUT/'material-activation-independent-peer-review.json';assert not out.exists();out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'report':str(out),'sha256':sha(out.read_bytes()),'ABIs':abis}))
if __name__=='__main__':main()
