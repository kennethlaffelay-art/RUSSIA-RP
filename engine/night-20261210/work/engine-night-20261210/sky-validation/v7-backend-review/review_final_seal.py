"""Append-only closure of complete V7 seal and corrected metric scopes."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];A=N/'light-transport-v7'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 pins={}
 def pin(path,expected=None,size=None):
  key=path.relative_to(W).as_posix()
  if key not in pins:
   h=hashlib.sha256()
   with path.open('rb')as f:
    for block in iter(lambda:f.read(1024**2),b''):h.update(block)
   pins[key]=h.hexdigest()
  assert expected is None or pins[key]==expected;assert size is None or path.stat().st_size==size
  return pins[key]
 def load(path,expected=None):pin(path,expected);return json.loads(path.read_bytes())
 def bindings(v):
  if isinstance(v,dict):
   if isinstance(v.get('path'),str)and isinstance(v.get('sha256'),str):pin(W/v['path'],v['sha256'],v.get('bytes'))
   for k,x in v.items():
    if k.startswith(('work/','outputs/'))and isinstance(x,str)and re.fullmatch('[a-f0-9]{64}',x):pin(W/k,x)
    elif isinstance(x,(dict,list)):bindings(x)
  elif isinstance(v,list):
   for x in v:bindings(x)
 final=load(A/'combined-proof.json','1b87f6fbcd8cb69962b8be9516aae4ad475ecadad8328f956057ba57eb2790bb');bindings(final)
 peer=load(R/'android-peer.json','da118bbd986904a32dad54fe67495ffc03b91f567f2c8a56fdfc918a5ec7e28a')
 pin(A/'ANDROID-METRICS.md');metrics=(A/'ANDROID-METRICS.md').read_text();assert '29 owned zero48-packet'in metrics and '23 original callbacks'in metrics and 'Per-draw raw\nRGB pixels are not persisted'in metrics
 assert final['status']=='passed-scoped-combined-owned-backend-OFF'and len(final['sourceBinding'])==294 and len(final['artifactBinding'])==9
 assert not final['runtimeEnabled']and not final['actualGame']and not final['production246Changed']and not final['cacheHeaderChanged']and not final['frozenV6CoreAndDefaultPolicyChanged']
 values=final['results'];assert values['ownedZeroPacketPairwiseNativeRGBAExactRuntimeChecks']==peer['zero48WholeRGBAPairComparisonsSourceBound']==29
 assert values['originalCallbackDirectNativeDrawsWithoutPairwiseComparison']==peer['originalNativeBaselineRoutesWithoutSecondImageComparison']==23
 assert values['rawHistoricalGroupedNativeCounter']==peer['rawAggregateNativeCounterPreserved']==52
 assert values['combinedAndroidRealUniformUploadsIncludingPartialFailedAttempts']==peer['actualTotalUniformWritesRecounted']==440
 assert values['combinedAndroidOwnedDraws']==53 and values['combinedAndroidZeroWriteVerifiedDraws']==17 and values['combinedAndroidAll48UniformReadbacks']==2544
 assert values['GPUOracleRGBToleranceByte']==3 and values['GPUOracleAlphaToleranceByte']==1.1 and values['V7ReportedWorstRGBErrorByte']==peer['sourceBoundActualMaxRGBErrorByte']
 pin(Path(__file__));result={'schema':'rrp-V7-complete-frozen-seal-independent-closure-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-append-only-combined-seal-closure','sourceBinding':pins,'finalProofSourceBindingsRehashed':294,'finalProofArtifactsRehashed':9,'independentCombinedAndroidPeerSHA256':'da118bbd986904a32dad54fe67495ffc03b91f567f2c8a56fdfc918a5ec7e28a','allFinalMetricScopesAgreeWithIndependentPeer':True,'raw52CounterSplitPreserved29Paired23SingleNative':True,'rawPerDrawRGBAbsentExplicit':True,'ready435PlusPartial5UploadsEqual440Explicit':True,'allOldSourceAndReportsRemainFrozen':True,'runtimeEnabled':False,'actualGame':False,'ADBUsed':False,'GLExecuted':False,'limits':['Final seal/metric classification closure only. Independent source/math/CPU/ARM/softwareAndroid evidence retains the exact scopes in earlier immutable reports.','No physical-device,actual Game/renderer certificate producer,EGL-loss,FPS,timing,thermal,battery or bandwidth claim.']}
 target=R/'final-seal-closure.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'sha256':sha(target.read_bytes()),'pins':len(pins)}))
if __name__=='__main__':main()
