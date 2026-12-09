"""Read-only bounded static inventory of pinned APK2.4.3 texture hook orchestration."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_hook_mip_base',OUT.parent/'native-caps-discovery/mip-policy/probe_mip_policy.py');base=importlib.util.module_from_spec(s);s.loader.exec_module(base);chain=base.chain
ROOTS=['JNI_OnLoad','_Z19InstallSpecialHooksv','_Z11InjectHooksv','_ZN5CGame11InjectHooksEv','_ZN5CGame20InitialiseRenderWareEv']
TEXTURES=['_ZN15TextureDatabase11InjectHooksEv','_ZN20TextureDatabaseEntry11InjectHooksEv','_ZN14TextureListing11InjectHooksEv','_ZN22TextureDatabaseRuntime11InjectHooksEv','_ZN22TextureDatabaseRuntime4LoadEPKcb21TextureDatabaseFormat','_ZN22TextureDatabaseRuntime15LoadFullTextureEj','_ZN20TextureDatabaseEntry16LoadInstanceHookEPS_P23TextureListingContainer','_ZN20TextureDatabaseEntry12LoadInstanceEP23TextureListingContainer','_ZN23TextureListingContainer12CreateRasterEPK20TextureDatabaseEntry','_ZN22TextureDatabaseRuntime19ProcessTextureQueueEP8TDBArrayIjEPS_ijf','_ZN22TextureDatabaseRuntime15UpdateStreamingEfb','_ZN5CHook12CallFunctionIP9RwTextureJP20TextureDatabaseEntryP23TextureListingContainerEEET_PKcDpT0_','_ZN5CHook8RedirectIPFjP22TextureDatabaseRuntimejEEEvPKcT_']
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 summary={'schema':'rrp-native-texture-hook-orchestration-static-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'APK':{'path':'outputs/RUSSIA-RP-2.4.3.apk'},'scope':'Defined dynamic symbols and direct/PLT call graph; no hook installation or runtime process','ABIs':{}}
 with zipfile.ZipFile(chain.WS/summary['APK']['path'])as apk:
  for abi,pin in base.MPPINS.items():
   data=apk.read('lib/'+abi+'/libmultiplayer.so');assert sha(data)==pin
   e,iv=chain.base.inventory(data,ROOTS+TEXTURES)
   row={'MPSHA256':pin,'functions':{}}
   for name,f in iv['functions'].items():
    row['functions'][name]={'address':hex(f['address']),'bytes':f['size'],'codeSHA256':sha(e.bytes(f['address'],f['size'])),'calls':[{k:v for k,v in c.items()if k!='precedingInstructions'}for c in f['calls']]}
   # Keep bounded source detail separate from the concise graph.
   parts={}
   for label,names in(('install',ROOTS),('texture',TEXTURES)):
    selected={n:iv['functions'][n]for n in names if n in iv['functions']}
    for f in selected.values():
     for c in f['calls']:c.pop('precedingInstructions',None)
    record={'schema':'rrp-native-hook-static-functions-v1','abi':abi,'MPSHA256':pin,'functions':selected}
    dest=OUT/(label+'-'+abi+'-v1.json');assert not dest.exists();dest.write_text(json.dumps(record,indent=2)+'\n',encoding='utf8');parts[label]={'path':dest.relative_to(chain.WS).as_posix(),'bytes':dest.stat().st_size,'sha256':sha(dest.read_bytes())}
   row['staticParts']=parts
   row['textureInjectHooksCalledByGlobalInjector']=[c for c in row['functions']['_Z11InjectHooksv']['calls']if c.get('symbol')in TEXTURES[:4]]
   summary['ABIs'][abi]=row
   print(json.dumps({'abi':abi,'functions':len(row['functions']),'partBytes':{k:v['bytes']for k,v in parts.items()},'textureInjectorCalls':row['textureInjectHooksCalledByGlobalInjector']}),flush=True)
 summary['dependencies']=[{'path':p.relative_to(chain.WS).as_posix(),'sha256':sha(p.read_bytes())}for p in(Path(__file__),OUT.parent/'native-caps-discovery/mip-policy/probe_mip_policy.py')]
 dest=OUT/'static-graph-v1.json';assert not dest.exists();dest.write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8');print(json.dumps({'path':str(dest),'bytes':dest.stat().st_size,'sha256':sha(dest.read_bytes())}),flush=True)
if __name__=='__main__':main()
