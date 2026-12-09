"""Additional finite renderer quirks, reinitialization and init-to-consumer edges."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_caps_base',OUT/'probe_caps.py');base=importlib.util.module_from_spec(s);s.loader.exec_module(base)
chain=base.chain
def sha(b):return hashlib.sha256(b).hexdigest()

def main():
 samples_path=OUT.parent/'native-format-samples.json';pin=json.loads(samples_path.read_text('utf8'))['samples']['baseline-0x83f3']
 with(chain.WS/pin['path']).open('rb')as f:f.seek(pin['recordOffset']);record=f.read(pin['recordBytes'])
 assert sha(record)==pin['recordSHA256']
 result={'schema':'rrp-native-capability-extended-fixtures-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','GLDriverOrAndroidGameExecuted':False,'ABIs':{}}
 with zipfile.ZipFile(chain.WS/'outputs/RUSSIA-RP-2.4.3.apk')as apk:
  for abi,expected in chain.capture.PINS.items():
   data=apk.read('lib/'+abi+'/libGame.so');assert sha(data)==expected
   u,e=chain.capture.machine(data);chain.finish_absolute_relocations(u,e,data);p=base.CapsProbe(data,e,u)
   quirks=[p.run('ATC225','GL_AMD_compressed_ATC_texture',renderer='Adreno (TM) 225'),p.run('ATCother','GL_AMD_compressed_ATC_texture',renderer='Adreno (TM) 220'),p.run('PVRTC540','GL_IMG_texture_compression_pvrtc',renderer='PowerVR SGX 540'),p.run('PVRTCother','GL_IMG_texture_compression_pvrtc',renderer='PowerVR SGX 530'),p.run('low-spec-budget',low=True),p.run('normal-budget',low=False)]
   p.run('initial-S3TC','GL_EXT_texture_compression_s3tc');before=bytes(u.mem_read(p.caps,16))
   p.log,p.writes=[],[];p.driver_strings={0x1f00:b'Synthetic Vendor',0x1f01:b'Synthetic Renderer',0x1f03:b''};p.driver_pointers={q:p.alloc(b)for q,b in p.driver_strings.items()}
   p.call(base.INIT,[0x2300000]);after=bytes(u.mem_read(p.caps,16));assert before[3]==after[3]==1
   reinit={'initialExtensions':'GL_EXT_texture_compression_s3tc','nextExtensions':'','capsBeforeHex':before.hex(),'capsAfterHex':after.hex(),'S3TCBitRetainedWithinThisFunction':True,'nativeWrites':p.writes,'outsideInitializerResetNotTested':True}
   integration=[]
   for label,ext in [('DXT1-only','GL_EXT_texture_compression_dxt1'),('S3TC','GL_EXT_texture_compression_s3tc'),('ATC','GL_AMD_compressed_ATC_texture'),('DXT1+ATC','GL_EXT_texture_compression_dxt1 GL_AMD_compressed_ATC_texture'),('none','')]:
    init=p.run(label,ext);actual_caps=bytes(u.mem_read(p.caps,16));producer=p.producer(record);row=producer['uploads'][-1]
    p.phase,p.consumer_events,p.stop_at_atc='consumer',[],False;p.consumer_size=row['size'];ref=0x2300000;p.pput(ref,row['queueCommandStart']+4)
    assert bytes(u.mem_read(p.caps,16))==actual_caps;p.call(chain.CONSUMER,[ref]);events=p.consumer_events
    last=events[-1];assert last.get('payloadSHA256')==row['sourceSHA256']
    if label in('DXT1-only','S3TC'):assert last['boundary']=='glCompressedTexImage2D'and last['args'][2]==0x83f3
    elif label in('ATC','DXT1+ATC'):assert 'ATCConvertFromDXT5'in last['boundary']
    else:assert last['boundary']==chain.WRAPPED
    integration.append({'fixture':label,'nativeInitCapsHex':actual_caps.hex(),'recordSHA256':pin['recordSHA256'],'nativeRQFormat':producer['RQFormat'],'mipLevel':row['level'],'consumerBoundary':last,'consumerCapsNotOverwrittenByFixture':True,'GLDriverNotCalled':True})
   u.hook_del(p.handle);u.hook_del(p.write_handle)
   result['ABIs'][abi]={'GameSHA256':expected,'rendererQuirkCases':quirks,'reinitialization':reinit,'initializerToBC3Consumer':integration}
   print(json.dumps({'abi':abi,'quirks':[(r['label'],r['setOffsets'])for r in quirks],'integrationCases':len(integration),'DXT1OnlyBC3DirectBoundaryConfirmed':True,'noInitLocalClearingOfOldS3TCBit':True}),flush=True)
 result['limits']=['DXT1-only is a synthetic advertised-extension profile; real current hardware and installed hook behavior are not inspected.','BC3 consumer uses the actual RQCaps bytes produced by actual initializer, without replacing them with independent flags. GL and ATC-body entrypoints are recorded finite boundaries; separate sealed-chain probes qualify ATC bodies.','Reinitialization proves only this function retains positive old bits; caller/context-reset orchestration may reset RQCaps outside it.','Renderer substring quirks are observed exact conditions; unnamed bytes are not assigned unsupported semantic labels.']
 result['dependencies']=[{'path':p.relative_to(chain.WS).as_posix(),'sha256':sha(p.read_bytes())}for p in(Path(__file__),OUT/'probe_caps.py',samples_path)]
 p=OUT/'extended-proof-v1.json';p.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({'status':'passed','bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}),flush=True)
if __name__=='__main__':main()
