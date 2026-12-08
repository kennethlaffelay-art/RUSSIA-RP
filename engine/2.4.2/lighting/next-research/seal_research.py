from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 files=['audit_sampler.py','sampler-static-proof.json','probe_sampler.py','sampler-consumer-vm.json','probe_sampler_producer.py','sampler-producer-vm.json','scan_sampler_callers.py','sampler-direct-callers.json','audit_texture_vtables.py','texture-vtables.json','list_texture_symbols.py','README.ru.txt']
 consumer=json.loads((ROOT/'sampler-consumer-vm.json').read_text());producer=json.loads((ROOT/'sampler-producer-vm.json').read_text());assert consumer['passed']and consumer['cases']==14 and producer['passed']and producer['cases']==12
 assert consumer['sourceSHA256']==sha(ROOT/'probe_sampler.py')and producer['sourceSHA256']==sha(ROOT/'probe_sampler_producer.py')
 r={'schema':'rrp-evening-next-sampler-research-seal-v1','sourceAndEvidenceSHA256':{n:sha(ROOT/n)for n in files},'boundedNativeSyntheticCases':26,'actualGLDriverExecuted':False,'installedHooks':0,'productionModified':False,'safeRuntimeAnisotropyReady':False,'blockers':['ActualGPUowner extension/limit query','World-car-skin resource provenance and UI exclusion','Nativeobject/contextgeneration/deletion registry','All virtualcaller/statecache transport and capwrite closure','Realminfilter/mips/fallback sampling and physicaldevice performance'],'precisionResearchOnly':True}
 (ROOT/'research-qualification.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({'sealSHA256':sha(ROOT/'research-qualification.json'),'cases':26,'installedHooks':0,'safeRuntimeAnisotropyReady':False}))
if __name__=='__main__':main()
