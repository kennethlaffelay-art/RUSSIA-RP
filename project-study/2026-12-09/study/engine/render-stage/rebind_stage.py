"""Bind historical static render-stage observations to exact current APK modules.
No hooks, native loading, device, GLES calls, or remote access.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,zipfile
R=Path(__file__).resolve().parent;W=R.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 old=W/'work/engine-upgrade-20261208/lighting/world-boundary-research/boundary-proof.json'
 d=json.loads(old.read_text('utf8'));rows={}
 apk=W/'outputs/RUSSIA-RP-2.4.3.apk'
 assert apk.stat().st_size==374865217
 with zipfile.ZipFile(apk)as z:
  for abi,p in d['abis'].items():
   pins={}
   for base,key in [('Game','game'),('multiplayer','multiplayer')]:
    n='lib/'+abi+'/lib'+base+'.so';info=z.getinfo(n)
    assert 0<info.file_size<16*1024**2
    b=z.read(n);h=sha(b);assert h==p[key]['sha256'],(abi,base)
    pins[base]={'APKEntry':n,'bytes':len(b),'sha256':h,'identicalToHistoricalStaticInput':True}
   idle=p['game']['functions']['_Z4IdlePvb'];calls=idle['calls'];motion=p['motionBlurGate']
   match=[x for x in calls if x.get('symbol')=='_ZN7CCamera16RenderMotionBlurEv'];assert len(match)==1
   after=[x for x in idle['disassembly']if int(x['address'],16)>int(match[0]['pc'],16)][0]
   next_call=next(x for x in calls if x['pc']==after['address'])
   assert next_call['symbol']=='_Z13Render2dStuffv'
   queues={name:{'address':f['address'],'size':f['size'],'resolvedCalls':[{'pc':c['pc'],**{k:c[k]for k in ('symbol','indirectRegister')if k in c}}for c in f['calls']]}for name,f in p['game']['functions'].items()if name.startswith('_ZN11RenderQueue')}
   rows[abi]={'modulePins':pins,'idleSymbol':{'address':idle['address'],'size':idle['size']},'resolvedCallsitesInInstructionAddressOrder':[{'pc':x['pc'],**{k:x[k]for k in ('symbol','indirectRegister')if k in x}}for x in calls],'motionTo2DAdjacency':{'motionCallPC':match[0]['pc'],'nextInstruction':after,'nextResolvedCall':next_call['symbol'],'passed':True,'meaning':'CPU caller instruction adjacency; not current FBO/depth/HUD ownership or physical GPU completion'},'queueFunctions':queues,'historicalGUIEntrypoints':p['GUIEntrypoints']}
 report={'schema':'rrp-current-render-stage-static-rebinding-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'currentAPK':{'path':apk.relative_to(W).as_posix(),'bytes':apk.stat().st_size,'outerHashRecomputed':False,'baselineSHA256':'b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae'},'historicalStaticReport':{'path':old.relative_to(W).as_posix(),'sha256':sha(old.read_bytes()),'originalAPKVersion':'2.3.0; original provenance retained'},'abis':rows,'allFourModuleHashesMatch':True,'scope':{'modulesRehashedFromCurrentAPK':True,'historicalDisassemblerRerun':False,'newInstructionsExecuted':False,'hooksInstalled':False,'physicalGLESWorldFBOAndOrderingProven':False,'allMPGUIBeforeOrAfterBoundaryProven':False,'linearCallsitesAreNotDynamicTrace':True,'currentOwnRendererLibrariesCovered':False}}
 (R/'current-stage-contract.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'moduleHashesMatched':4,'CPUAdjacencyMatchedABIs':2,'physicalGameVerified':False,'hooksInstalled':0}))
if __name__=='__main__':main()
