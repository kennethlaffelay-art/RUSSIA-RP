"""Frozen culling source/math/contract/build/property evidence peer closure."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,struct,subprocess
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];A=N/'light-volume-cull-v1'
BIN=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
def sha(b):return hashlib.sha256(b).hexdigest()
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
 proof=load(A/'proof.json','7fc6ecb2fe9d31f6b47f27bb4fb9a4b70c42af6e25d6884018579086ebb1f34d');bindings(proof);assert len(proof['sourceBinding'])==31
 reports={name:load(W/entry['path'],entry['sha256'])for name,entry in proof['evidence'].items()}
 for report in reports.values():assert report['status']=='passed';bindings(report)
 probe=load(R/'math-probe.json','6ac03b8fd98591ad59539bc680e802051fa50ff2eb3b71fd11dfa9ed13462bf4');bindings(probe);pin(R/'MATH-REVIEW.md')
 header=pin(A/'light_volume_cull.h','cd67cb99b331e0f729a606c3ae050b8868e6547f42ce10926a9f1bce869068b7').decode();readme=pin(A/'README.md','c82f6ffdb7cfa5e3c75b61a1c08147587c6e828007baf3523cc55365c582fc99').decode()
 build=reports['hostAndThreeABI'];vm=reports['ARMInstructionVM'];prop=reports['DecimalSVDAndStaticModels'];env=reports['hostCPUFloatingEnvironments']
 assert build['deterministic']['checks']==255 and build['deterministic']['returnCode']==build['deterministic']['failures']==0
 assert vm['buildReceiptSHA256']==sha((A/'build/r-35bdfa8a/report.json').read_bytes())
 abirows=[]
 for abi,machine,cl in(('armeabi-v7a',40,1),('arm64-v8a',183,2),('x86_64',62,2)):
  item=build['artifacts'][abi];binary=pin(W/item['path'],item['sha256'],item['bytes']);assert binary[:4]==b'\x7fELF'and binary[4]==cl and struct.unpack_from('<H',binary,18)[0]==machine
  p=subprocess.run([str(BIN/'llvm-nm.exe'),'--undefined-only',str(W/item['path'])],capture_output=True,timeout=15);assert p.returncode==0 and not p.stdout.strip()
  if abi in vm['ABIs']:row=vm['ABIs'][abi];assert row['checks']==255 and row['returnCode']==row['failures']==0 and row['artifact']==item and row['externalCallStubs']==[]and not row['actualAndroidProcess']
  abirows.append({'abi':abi,'undefinedImportsIndependentlyChecked':0,'ARMInstructionVMChecksSourceBound':255 if abi in vm['ABIs']else 0})
 for name,digest in build['sourceBinding'].items():pin(W/build['sourceSnapshot']/Path(name).relative_to('work/engine-night-20261210'),digest)
 assert prop['randomizedInputs']==3000 and prop['DecimalPrecisionDigits']==2500 and prop['toleranceForCullingProof']==0
 assert prop['counts']=={'numericCalls':3077,'qualified':2655,'noActive':375,'uncertain':27,'quarantine':20,'worldCornerEnclosures':7965,'activeSphereProofs':4584,'clearedLights':3206,'touchOrOverlapKept':1378,'SVDNormEnclosures':21240,'exactF32DecodeChecks':2048}
 assert sum(len(m['cases'])for m in prop['actualStaticModels'])==12
 assert len(env['modeRows'])==8 and env['actualCullCalls']==1760 and env['exactF32DecodeChecks']==880 and env['DecimalTolerance']==0
 for n,row in enumerate(env['modeRows']):
  assert row['MXCSRControlBits']==((n//2)<<13)|(0x8040 if n%2 else 0)
  assert row['cases']==220 and row['DecimalWorldEnclosures']==660 and row['allClearsStrictlyDisjoint']and row['environmentRestoredBeforeReturning']
 assert probe['controlledInputs']==66 and probe['actualCullCalls']==198 and probe['activeSphereClearancesExactlyProved']==29 and probe['independentExactF32DecodeChecks']==1530
 # Every bailout returns a fresh keep() of the WHOLE original input mask.
 assert 'out.proposedMask=input.activeMask'in header and 'if(lowerSquared>upperSquared)'in header and 'out.proposedMask&=~(1u<<j)'in header and 'out.clearedMask|=1u<<j'in header
 for token in ('KeepAllUncertain,Reason::MissingEnvelope','KeepAllUncertain,Reason::IdentityMismatch','Quarantine,Reason::InvalidMesh','Quarantine,Reason::InvalidMatrix','Quarantine,Reason::InvalidCamera','Quarantine,Reason::InvalidSphere','if(!input.activeMask)return keep(input,Status::NoActive','if(term<0)term=0','lowerSquared=next<0?0:next'):assert token in header
 assert header.index('if(!meshValid(input.geometry))')<header.index('if(!input.activeMask)')<header.index('if(envelope.provided!=1)')<header.index('if(!affineWorld(input,out.world))')
 for field in ('frame','contextSerial','programGeneration','sourceContractID','driverContractID','cameraSerial'):assert 'a.'+field+'==b.'+field in header
 assert 'input.lightSnapshotSerial!=envelope.lightSnapshotSerial'in header and 'input.activeMask!=envelope.activeMask'in header and 'bits(input.matrix[j])!=bits(envelope.matrix[j])'in header
 for token in ('A zero slack requires its own proof','matching\nfields are caller promises','separately\n  validated safe original fallback or skip','It never enables a bit','No live\nerror-envelope producer','No undeformed skin AABB claim'):assert token in readme,token
 assert proof['unknownOrStaleEnvelopeKeepsAll']and proof['maskOnlyClearsStrictlyProvenOutsideBits']and proof['touchingKeepsLight']and proof['invalidInputQuarantineDoesNotAuthorizeOriginalGeometry']
 assert not proof['runtimeEnabled']and not proof['liveShaderErrorEnvelopeProducerImplemented']and not proof['actualRendererBufferOwnershipProven']and not proof['actualGame']and not proof['frozenMeshV6V7CacheOrProductionEdited']
 pin(Path(__file__));result={'schema':'light-volume-cull-independent-final-peer-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-scoped-truthful-envelope-conservative-CPU-OFF','blockersForStatedScope':[],'sourceBinding':pins,'frozenAuthorProofPinsRehashed':31,'ABIs':abirows,'independentExactRationalBoundaryInputs':66,'independentActualCullCalls':198,'independentProvenStrictlyOutsideSpheres':29,'independentExactF32DecodeChecks':1530,'independentActualHostFTZ_DAZModes':2,'sourceBoundAuthorHostDeterministicChecks':255,'sourceBoundAuthorRandomInputs':3000,'sourceBoundAuthorDecimalWorldEnclosures':7965,'sourceBoundAuthorSphereProofs':4584,'sourceBoundAuthorEightMXCSRModeCullCalls':1760,'sourceBoundAuthorEightMXCSRModeF32Decodes':880,'sourceBoundActualStaticModelCases':12,'numericTolerance':0,'allProposedMasksSubsetOfInput':True,'strictTouchDoesNotClear':True,'staleCameraContextProgramSourceDriverKeepsAll':True,'invalidGeometryQuarantineRetainsMask':True,'quarantineRequiresSeparatelyValidatedSafeOriginalOrSkip':True,'errorEnvelopeFieldEqualityNotTruthProof':True,'liveShaderErrorEnvelopeProducerImplemented':False,'GLExecuted':False,'ADBUsed':False,'runtimeEnabled':False,'actualGame':False,'physicalGPU':False,'mathAndContractReview':['Integer exactbinary32 decode preserves subnormals independently of hostDAZ. Sign-selected affine corners are enclosed with outward volatilebinary64 arithmetic; nofastmath/reassociation/contraction is allowed.','Expanded worldbox distance rounds downward through gap/square/sum with nonnegative clamping; radius+truthfulerrorslack rounds upward. Strict lowerSquared>upperSquared is necessary for everyclear; touch remains.','Tiny results expand to signedminimum-normal, and adjacentnormal subnormal endpoints can only broaden underDAZ. ActualWindowsRNEFTZ/DAZ independentprobe and author8roundmode supplement preserve separate scopes.','Missing/stale/invalid envelopes and arithmeticuncertainty discard earlier tentativeclears and retain alloriginalbits. Invalid mask/geometry/matrix/camera/sphere quarantines with mask retained; no unsafegeometrydrawauthorization.','Matching immutableobject/mesh/light/camera/program/source/driver records are coherence only. The caller must truthfully certify allpossiblycontributingshader/interpolator/helper samples against radius+slack; no producer of that measuredimplication exists.','Qualified is only a conservative numeric maskproposal under thatpromise. It does not apply the mask,uploaduniforms,admitdraws,bypass549erange/material/raster gates or establishlivebufferownership.'],'limits':['Selected independent actualWindowsDLL/headerprobe calls use Fraction rational geometry/distance/radius arithmetic with zero tolerance. Fullauthor3000Decimal and255host/ARMVM matrices remain source/binary-bound prior evidence,not repeated.','Host eightMXCSRrounding/DAZ/FTZmodes use a separate FENV_ACCESS/rounding-math artifact. Frozen3ABIartifacts and ARMVM are not relabelled as actualARMFPCRenvironment or GPUerror proofs.','Static local bounds only; no animatedskin/accessory/morph bounds,spotcone/occlusion test,livecapture,mutationtracking or actualrenderercertificateproduction.','No GL/Android/Gameactivation,physicaldriver,timing,FPS,thermal,battery or bandwidth claim.']}
 for name,digest in pins.items():assert sha((W/name).read_bytes())==digest
 target=R/'peer-review.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'sha256':sha(target.read_bytes()),'pins':len(pins)}))
if __name__=='__main__':main()
