"""Read exact native producer callers and reuse pinned Java bodies; no execution."""
from pathlib import Path
from datetime import datetime, timezone
import bisect, hashlib, importlib.util, json, mmap, re, struct, sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_ui_native_chain',OUT/'inspect_native_ui.py');q=importlib.util.module_from_spec(s);s.loader.exec_module(q)
a=q.load('rrp_ui_chain_annotations',OUT.parent/'bootstrap/annotate_bootstrap.py')
NAMES=('_Z8MainLoopv','_ZN5CGame7ProcessEv','_ZN8CNetGame7ProcessEv','_ZN8CNetGame13UpdateNetworkEv','_Z22custom_OS_ThreadLaunchPFPvS_ES_jPKcim','_Z22custom_OS_ThreadLaunchPFPvS_ES_jPKcij','_ZN7_JNIEnv20CallStaticVoidMethodEP7_jclassP10_jmethodIDz','_ZN7_JNIEnv23CallStaticBooleanMethodEP7_jclassP10_jmethodIDz','Java_com_wn_blackrussia_game_Multiplayer_initializeClient')
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 prior=json.loads((OUT/'native-ui-inventory.json').read_text('utf8'));r={'schema':'rrp-native-ui-producer-callers-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'GameExecuted':False,'ABIs':{}}
 for abi in ('arm64-v8a','armeabi-v7a'):
  v=prior['libraries'][abi+'/libmultiplayer.so'];path=q.W/v['matchingExistingELF']['path']
  assert q.pin(path)['sha256']==v['actualAPKPayloadSHA256']
  with path.open('rb')as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as mm:
   e=q.b.m.ELF(mm);bodies={};is64=e.bits==64
   if is64:rel,addends,imports=a.addresses(e,mm)
   else:
    rel={}
    for sec in e.sections:
     if sec['type'] not in(4,9):continue
     for at in range(sec['offset'],sec['offset']+sec['size'],sec['entsize']):
      address,info=struct.unpack_from('<II',mm,at);idx=info>>8
      if idx<len(e.symbols):rel[address]=e.symbols[idx]['name']
   byaddr={s['address']&~1:s['name']for s in e.symbols if s['section']}
   for n in NAMES:
    if n not in e.by_name or not e.by_name[n]['section']:continue
    sym=e.by_name[n];ins=q.b.m.disassemble(e,sym)if is64 else q.a32.cfg_disassemble(e,sym);calls=[]
    for i in ins:
     if i['op']in('b','bl','blx','b.w')and i['args'].startswith('#0x'):
      target=int(i['args'][1:],16)
      if is64:name=imports.get(target)or byaddr.get(target)
      else:
       imp=q.a32.c.imported_target(e,target,rel);name=imp['symbol']if imp else byaddr.get(target&~1)
      if name:calls.append({'PC':i['address'],'op':i['op'],'targetVA':hex(target),'target':name})
    bodies[n]={'symbol':sym,'codeSHA256':sha(q.rawbytes(e,sym['address']&~1,sym['size'])),'directCalls':calls,'instructions':ins}
   r['ABIs'][abi]={'MPSHA256':v['actualAPKPayloadSHA256'],'functions':bodies}
 # These are already exact-current DEX artifacts; no new decompilation/VM claim.
 java=OUT.parent/'resource-resolution/java-paths-raw.json';j=json.loads(java.read_text('utf8'));selected={}
 for cn,cv in j['selectedClasses'].items():
  if 'EntitySnaps'not in cn:continue
  methods=[m for m in cv['methods']if m['method']['name']in('load','setToImageView','isStillWanted','onSnapCancelled','onSnapFailed','nativeAddToQueue','run')or 'setToImageView' in m['method']['name']]
  if methods:selected[cn]={'DEX':cv['DEX'],'super':cv['super'],'methods':methods}
 r['pinnedJavaExcerpts']={'origin':q.pin(java),'DEX':j['DEX'],'selectedClasses':selected,'interpretation':'Read-only reuse of already pinned exact 2.4.3 Java evidence. No new phone/ART execution.'}
 r['limits']=['Direct call witnesses and containing-symbol ownership are static edges, not proof of actual scheduling, Activity attachment, installed hook success or phone execution.',
 'MainLoop and CGame Process names are native names; do not identify their thread as Android main merely from their names.',
 'NVThreadSpawnProc detach behavior is qualified separately; these callers do not prove every JNI caller uses that thread trampoline.',
 'ARM32 instruction CFG can contain unreachable literal pool rows; only decoded explicit direct call witnesses are used, not trailing pool pseudo-instructions.']
 p=OUT/'native-producer-chain.json';p.write_text(json.dumps(r,indent=2)+'\n','utf8')
 print(json.dumps({abi:{n:[c for c in f['directCalls']if any(t in c['target']for t in('SnapShotsWrapper','CGame7Process','CNetGame','Thread','JNIEnv'))]for n,f in v['functions'].items()}for abi,v in r['ABIs'].items()}))
if __name__=='__main__':main()
