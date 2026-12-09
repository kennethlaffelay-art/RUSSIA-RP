"""Bind existing GUI factory/dispatch proof to current DEX via pool-aware code comparison."""
from pathlib import Path
import hashlib,importlib.util,json,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[3]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
dex=load('ui_gui_dex',W/'work/unified-launch-20261206/client/backend/dex.py')
ops=load('ui_gui_ops',W/'work/full-donor-20261207/interface/audit_factory_flows.py')
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):
 p=Path(p);b=p.read_bytes();return {'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
def normalized(d,m):
 result=[]
 for at,op,source in ops.instructions(d.code(m)):
  words=list(source);ref=None
  if op in(0x1a,0x1b):
   ref=('string',d.strings[words[1]if op==0x1a else words[1]|words[2]<<16]);words[1]=0
   if op==0x1b:words[2]=0
  elif op in(0x1c,0x1f,0x20,0x22,0x23,0x24,0x25):ref=('type',d.types[words[1]]);words[1]=0
  elif 0x52<=op<=0x6d:ref=('field',d.fields[words[1]]);words[1]=0
  elif 0x6e<=op<=0x72 or 0x74<=op<=0x78:ref=('method',d.methods[words[1]]);words[1]=0
  elif op in(0xfa,0xfb,0xfc,0xfd,0xfe,0xff):raise ValueError('Unreviewed dynamic opcode in narrow comparison')
  result.append([at,op,words,ref])
 return result
def main():
 objects=[]
 for filename,pin in [('RUSSIA-RP-2.2.0.apk','37cd972ccf3c4b6bf713064865fcbdcbce1828b52234cca0c3b2a1fd56886a64'),('RUSSIA-RP-2.4.3.apk','6bfe13c7b84750f2ede9c6586d380c051a360eac41a52e7c28db5ef168dfbfa1')]:
  with zipfile.ZipFile(W/'outputs'/filename)as z:b=z.read('classes3.dex')
  assert sha(b)==pin;d=dex.Dex(b);objects.append((d,{c['name']:c for c in d.classes}))
 wanted=[('Lcom/wn/blackrussia/game/GUIManager;','<clinit>'),('Lcom/wn/blackrussia/game/GUIManager;','getInstance'),('Lcom/wn/blackrussia/game/ui/brguifix/GUIManager;','createGuiFromId')]
 rows=[]
 for cls,name in wanted:
  encoded=[]
  for d,classes in objects:
   candidates=[m for m in classes[cls]['methods']if m['name']==name];assert len(candidates)==1
   m=candidates[0];encoded.append(normalized(d,m))
  assert encoded[0]==encoded[1],(cls,name)
  rows.append({'class':cls,'method':name,'poolAwareInstructionEquality':True,'instructionCount':len(encoded[0]),'normalizedSHA256':sha(json.dumps(encoded[0],sort_keys=True).encode())})
 registry=W/'work/full-donor-20261207/interface/current-gui-registries.json';r=json.loads(registry.read_text('utf8'))
 result={'schema':'rrp-current-ui-registry-provenance-v1','status':'passed','comparison':rows,'oldDEX_SHA256':'37cd972ccf3c4b6bf713064865fcbdcbce1828b52234cca0c3b2a1fd56886a64','currentDEX_SHA256':'6bfe13c7b84750f2ede9c6586d380c051a360eac41a52e7c28db5ef168dfbfa1','inheritedRegistry':r['primaryGUIManager'],'legacyFactoryEmpty':r['legacyGUIManager']==[],'sourceBinding':{'registry':bind(registry),'DEXParser':bind(dex.__file__),'instructionWidths':bind(ops.__file__),'script':bind(__file__)},'limits':['No DEX or donor native code executed; no Game/UI instance created.','Comparison normalizes only constant-pool indices while retaining all other instruction words, offsets and references for these three narrow methods.','Registry proof is inherited for byte-equivalent factories. A registered constructor does not prove a complete functional UI or server protocol/schema.']}
 target=OUT/'gui-registry-provenance.json';target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'status':'passed','methods':len(rows),'registeredUIIDs':[r['id']for r in result['inheritedRegistry']],'sha256':sha(target.read_bytes())}))
if __name__=='__main__':main()
