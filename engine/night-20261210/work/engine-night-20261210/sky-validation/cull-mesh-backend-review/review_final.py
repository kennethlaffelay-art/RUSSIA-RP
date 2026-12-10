"""Independent384case raw-bit CPU-domain ledger and corrected factory peer."""
from pathlib import Path
from datetime import datetime,timezone
from fractions import Fraction as F
import hashlib,json,re,struct,subprocess
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];A=N/'cull-mesh-backend-lab';B=A/'build/r-f4812699'
BIN=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
CPU=0x4350554633320001
def sha(b):return hashlib.sha256(b).hexdigest()
def fbits(x):return struct.unpack('<I',struct.pack('<f',x))[0]
def flt(w):return struct.unpack('<f',struct.pack('<I',w))[0]
def frac(w):return F.from_float(flt(w))
def digest(words):return b''.join(int(v).to_bytes(4,'little')for v in words).hex()
def main():
 pins={}
 def pin(path,expected=None,size=None):
  b=path.read_bytes();actual=sha(b);assert expected is None or actual==expected;assert size is None or len(b)==size;pins[path.relative_to(W).as_posix()]=actual;return b
 def load(path,expected=None):return json.loads(pin(path,expected))
 def bindings(v):
  if isinstance(v,dict):
   if isinstance(v.get('path'),str)and isinstance(v.get('sha256'),str):pin(W/v['path'],v['sha256'],v.get('bytes'))
   for k,x in v.items():
    if k.startswith('work/')and isinstance(x,str)and re.fullmatch('[a-f0-9]{64}',x):pin(W/k,x)
    elif isinstance(x,(dict,list)):bindings(x)
  elif isinstance(v,list):
   for x in v:bindings(x)
 proof=load(A/'proof.json','e5c0f216f246de6a1b8d6abf56ec59b65bd12616c64000a8f9b76affc5cd387c');bindings(proof)
 build=load(B/'report.json','54c9096724106ae2ce7892103241e13e065edc806b8f3652a4163467c24c38b3');bindings(build);vm=load(B/'native-vm.json','867c15fdbd9cb876473740b0ed28b2b6bb02c8608eca1ed35e5989baed69fae3');bindings(vm)
 assert build['status']==vm['status']=='passed'and build['deterministic']['checks']==3513 and build['deterministic']['returnCode']==build['deterministic']['failures']==0
 for abi,machine,cl in(('armeabi-v7a',40,1),('arm64-v8a',183,2),('x86_64',62,2)):
  item=build['artifacts'][abi];binary=pin(W/item['path'],item['sha256'],item['bytes']);assert binary[:4]==b'\x7fELF'and binary[4]==cl and struct.unpack_from('<H',binary,18)[0]==machine
  p=subprocess.run([str(BIN/'llvm-nm.exe'),'--undefined-only',str(W/item['path'])],capture_output=True,timeout=15);assert p.returncode==0 and not p.stdout.strip()
  if abi in vm['ABIs']:row=vm['ABIs'][abi];assert row['checks']==3513 and row.get('returnCode',row.get('actualReturnCode'))==row['failures']==0 and row['externalCallStubs']==[]and not row['actualAndroidProcess']
 regression=load(R/'regression.json','25910d3ba61b1c9365d4b490436f033dc054de1981da3adecbd8659b0febf50e');bindings(regression)
 old=load(R/'draft-v1/witness.json','e1851e7a6d057911a0d9343cc9d66ccbffc1d81edd3d8aff6f3d814bf2b7ec70');bindings(old)
 assert old['actualValues']==[1,1,1,0]and regression['actualValues'][:4]==[1,1,0,1]
 header=pin(A/'controlled_plan.h','d3225abd449027ac8835aad90aec67dc9473a7bd7c9929b045d7931486c42303').decode();contract=pin(A/'MODEL-CONTRACT.md').decode();readme=pin(A/'README.md').decode();pin(R/'DOMAIN-MATH.md','aa48243e01ded62ef9f9f02add137a0834a31182b98e805477b2a591c3a8d0c7')
 ledger=load(B/'case-ledger.json','d9c1b36b4152f82a0cf8337678ba08648b24c99f5acf66cbf79deec6920b060f');assert ledger['caseCount']==384 and ledger['wordsPerCase']==256
 policy=load(N/'light-transport-v7/source-policy.json','48ca645f380e1160ef405b9514521d19b62f000a61355dcc46b599ae97730729');fixtures=load(N/'mesh-backend-lab/mesh-fixtures.json');qualified=uncertain=quarantine=clearedproofs=0
 identity=[fbits(1 if n%5==0 else 0)for n in range(16)];camera=[0,0,fbits(3)];sphere=[fbits(x)for x in(1024,1024,1024,1,1.8,0,0,1,.1,-.1,.5,1)];bbox=[fbits(x)for x in(-.8,-.7,0,.8,.8,0,.8,.8,0)]
 nearGap=frac(sphere[4])-frac(bbox[3]);assert nearGap<F(1)
 rows=[]
 for index,row in enumerate(ledger['rows']):
  w=[int(x,16)for x in row['wordsHex']];assert len(w)==256 and w[:4]==[index+1,index//32+1,(index//8)%4,index%8]and row['case']==index+1
  case,source,layout,variant=w[:4];bad=variant==7;good=variant<2;p=policy['profiles'][source-1];f=fixtures['rows'][layout]
  assert w[4]==7 and w[48:64]==identity and w[64:67]==camera and w[68:80]==sphere
  assert w[12:23]==[20,1,0 if bad else layout+1,77,10,1,1,0x5637000000000000|source,CPU,1,100+case]
  assert digest(w[32:40])==p['candidate']['vertex']['sha256']and digest(w[40:48])==p['candidate']['fragment']['sha256']
  assert digest(w[24:32])==('0'*64 if bad else f['semanticSHA256'])and w[193:196]==([0,0,0]if bad else[1,3,0])and w[196:205]==([0]*9 if bad else bbox)
  if good:
   qualified+=1;assert w[5:10]==[6,1,1,1,1]
   slack=struct.unpack('<d',struct.pack('<Q',w[10]))[0];assert slack==64
   independentlyCleared=0
   for j in range(3):
    pos=list(map(frac,w[68+j*4:71+j*4]));radius=frac(w[71+j*4]);d2=sum((max(frac(bbox[k])-pos[k],pos[k]-frac(bbox[3+k]),F(0))**2 for k in range(3)),F(0))
    if d2>(radius+64)**2:independentlyCleared|=1<<j;clearedproofs+=1
   assert independentlyCleared==w[6]==1
  elif bad:quarantine+=1;assert w[5:10]==[7,0,3,4,0]
  else:
   uncertain+=1;assert w[5:9]==[7,0,0,0 if variant in(2,5)else 8]
  assert w[11]==int(bad) and w[188:193]==([6,6,2,1,0]if good else[7,7,2,0,1]if bad else[7,7,2,1,0])
  if variant in(5,7):
   assert not any(w[128:188])and w[10]==w[9]==0
  else:
   expectedIDs=[20,1,layout+1,77,10,2 if variant==4 else 1,1,(0x5637000000000000|source)+(1 if variant==6 else 0),CPU,2 if variant==3 else 1,100+case,7]
   assert w[128:140]==expectedIDs and w[144:160]==identity and w[160:163]==camera and w[176:188]==sphere and digest(w[168:176])==f['semanticSHA256']
   assert w[9]==(0 if variant==2 else 1)and struct.unpack('<d',struct.pack('<Q',w[10]))[0]==64
  # Independent actual48-lane reference from the fixed input values and
  # frozen value-layout contract, without importing author canonicalizer.
  packet=[1,1,1,-.5,.8,.7,.6,1,1024,1024,1024,.8,.7,.6,1.8,0,0,.8,.7,.6,.1,-.1,.5,.8,.7,.6,0,0,0,0,.2,.3,-1,.7,0,0,0,0,0,.95,0,2,0,0,3,0,0,-3]
  if good:packet[0]=0;packet[3]=-55/128;packet[8:14]=[0]*6
  expectedPacket=[0]*48 if bad else[fbits(x)for x in packet];assert w[80:128]==expectedPacket
  for j in range(3):
   if good and j==0:filtered=[0]*12
   else:filtered=[2 if j==1 else 1]+[fbits(x)for x in ((1024,1024,1024,1)if j==0 else(1.8,0,0,1)if j==1 else(.1,-.1,.5,1))]+[fbits(x)for x in(.8,.7,.6,.2,.3,-1,.7)]
   assert w[208+j*12:220+j*12]==filtered
  rows.append({'case':case,'source':source,'layout':layout,'variant':variant,'numericMaskIndependentlyChecked':w[5],'actual48CPUResidencyBitsCompared':not bad,'quarantine48ZerosAreDiagnosticNotUploadedPacket':bad})
 assert(qualified,uncertain,quarantine,clearedproofs)==(96,240,48,96)
 assert build['computedMeshCullBackendCacheWriteTrace']==[14,0,1]and proof['results']['computedMeshCullBackendCacheWriteTrace']==[14,0,1]
 for token in ('!sameGeometry(x.geometry,p.computed())','!coherent(x,p,a)','x.error.driverContractID!=CPUModelID','domain!=Domain::CPUBinary32NearestHelperL1Two','e.worldDistanceSlack=64.','p.indices().data==f.index','if(objectMatches)out.envelope=certifyCPU','const u8 keep=u8(out.result.proposedMask)'):assert token in header
 assert 'a.camera.context==a.ticket.epoch'in header and 'a.geometry.frame==a.camera.frame'in header and 'a.reserved!=b.reserved'in header
 for token in ('not a GPU certificate','A valid CPU-only result must never be','not established GPU-driver behavior','A real driver must use provided0'):
  assert token in contract+readme,token
 assert not proof['GPUExecuted']and not proof['ADBUsed']and not proof['actualAndroidProcess']and not proof['ActualDriverEnvelopeProducer']and not proof['runtimeEnabled']and not proof['frozenUpstreamCodeChanged']
 pin(Path(__file__));result={'schema':'CPU-only-controlled-cull-mesh-backend-independent-final-peer-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-scoped-synthetic-CPU-model-OFF','blockersForStatedScope':[],'sourceBinding':pins,'rawLedgerCasesIndependentlyDecoded':384,'rawLedgerWordsPerCase':256,'sourcePoliciesChecked':12,'knownLayoutsChecked':4,'conditionalCPUQualifiedCases':qualified,'missingStaleUnknownRetainAllCases':uncertain,'invalidNewMeshQuarantinedCases':quarantine,'exactRationalFarSphereClearsProved':clearedproofs,'candidate48LaneCPUResidencyPacketsBitCompared':336,'quarantineDiagnosticZeroRowsNotUniformUploads':48,'filteredLightPayloadBitComparedRows':384,'sourceBoundHostChecks':3513,'sourceBoundARM32VMChecks':3513,'sourceBoundARM64VMChecks':3513,'threeABIsUndefinedImportsIndependentlyChecked':0,'sourceBoundCPUCallbackWriteTrace':[14,0,1],'fixedSlack':64,'fixedCPUModelID':hex(CPU),'knownSourceSHAIsNotGPUErrorAttestation':True,'factoryCannotIssueForeignDriverOrUnknownGPUDomainEnvelope':True,'sameComputedGeometryAndAuthorityExactBindingReviewed':True,'originalDraftBugPreservedAndIndependentlyClosed':True,'draftWitnessSHA256':'e1851e7a6d057911a0d9343cc9d66ccbffc1d81edd3d8aff6f3d814bf2b7ec70','correctedRegressionSHA256':'25910d3ba61b1c9365d4b490436f033dc054de1981da3adecbd8659b0febf50e','exactNearBoxGapFraction':str(nearGap),'nearFixtureIsSlightOverlapNotExactTangency':True,'rows':rows,'runtimeEnabled':False,'GLExecuted':False,'ADBUsed':False,'actualAndroidProcess':False,'actualGame':False,'physicalGPU':False,'limits':['Actual compiledCPU mesh/cull/queue/range/backend/cache composition only. Fake sink stores and compares48float lanes; no shader,GLbuffer/readback,Androidprocess,Game or GPU executes. Exact12×4×8matrix is CPU-only.','The opaqueCPUModelID names a mathematicalbinary32 nearest-operation/helperL1<=2domain. Sourcehash matches identify the necessaryradialguard,not compiler/interpolator/driver precision. Unknown/GPUdomain and foreigndriverID never receive this factory certificate.','Fixedslack64 is conditional on completeknowngeometry/transform/camera/light/model premises. IndependentDOMAIN-MATH proves a deliberatelyloose<r+33bound; no measuredGPUerror,liveerror-envelopeproducer or productiondriverqualification follows.','Originaldraft digest-onlyAABBbinding bug is retained with actualCPUcounterexample. Correctedfactory binds everycomputedResultfield andAuthoritycoherence; independentregression rejectsforgedbounds and staleobject/camera/driver/source while retainingnear.','All384saved input/envelope identity,matrix,camera,sphere,computedAABB/masks/source bits and336candidate48lane packets were decoded. Quarantine48zero packet fields are diagnostic sentinels,not a backendupload/readback. FilteredcosInner is checked through canonical48lanes/source; the12wordfiltered-light map explicitly storescosOuter.','Current384matrix uses origin-camera/zeroobjectoffset. Alternatecamera and.125translation belong to the analyticfactorydomain; .125 additionally appears in the separate CPUcachetrace. No GPUor12×4shader-layoutdraw qualification is inferred.','The center1.8f/radius1 nearbox case is slightbinary32overlap (gap1−2^-24),not exactmathematical tangency. Exacttouch protection remains separately covered by frozen numericcullproof.','Forty-eight original-route outcomes are FakeCPUcounters,not actual originalrendering or evidence that arbitraryinvalidgeometry can safelybedrawn. Generic publicnumeric structs remain callerdata/notattestation; ownership/immutability andsafe fallback obligations remain.','No liveGamebuffer/sourcecapture,raster/helper/materialcertificateproducer,actualGPUdomain,concurrency/TSAN,physicaldriver,timing,FPS,thermal,battery orbandwidth claim.']}
 for name,digestValue in pins.items():assert sha((W/name).read_bytes())==digestValue
 target=R/'peer-review.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'sha256':sha(target.read_bytes()),'pins':len(pins),'qualified':qualified,'uncertain':uncertain,'quarantine':quarantine}))
if __name__=='__main__':main()
