"""Read exact ELF binding/visibility/dynamic flags and MP RQCaps references."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_caps_refs',OUT/'scan_caps_references.py');refs=importlib.util.module_from_spec(s);s.loader.exec_module(refs);chain=refs.chain
def sha(b):return hashlib.sha256(b).hexdigest()

def metadata(e,data):
 syms=[];dynamic=[];strings=[]
 for sec in e.sections:
  if sec['type']==11:
   st=e.sections[sec['link']];ss=data[st['offset']:st['offset']+st['size']]
   for off in range(sec['offset'],sec['offset']+sec['size'],sec['entsize']):
    raw=struct.unpack_from('<IBBHQQ'if e.bits==64 else'<IIIBBH',data,off)
    if e.bits==64:n,info,other,section,addr,size=raw
    else:n,addr,size,info,other,section=raw
    name=ss[n:ss.find(b'\0',n)].decode('utf8','replace')
    if name=='RQCaps':syms.append({'name':name,'address':hex(addr),'size':size,'sectionIndex':section,'binding':info>>4,'visibility':other&3,'type':info&15})
  if sec['type']==6:
   st=e.sections[sec['link']];ss=data[st['offset']:st['offset']+st['size']]
   for off in range(sec['offset'],sec['offset']+sec['size'],16 if e.bits==64 else 8):
    tag,value=struct.unpack_from('<qQ'if e.bits==64 else'<iI',data,off)
    if tag==0:break
    if tag in(1,14):strings.append({'tag':tag,'name':ss[value:ss.find(b'\0',value)].decode('utf8','replace')})
    if tag in(16,30,0x6ffffffb):dynamic.append({'tag':hex(tag),'value':hex(value)})
 return {'RQCapsDynamicSymbol':syms,'dynamicFlags':dynamic,'neededAndSoname':strings,'DT_SYMBOLICorDF_SYMBOLIC':any(r['tag']=='0x10'or(r['tag']=='0x1e'and int(r['value'],16)&2)for r in dynamic)}

def main():
 result={'schema':'rrp-RQCaps-symbol-binding-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'nativeCodeExecutedByThisScript':False,'libraries':{},'MP_ARM64DirectReferences':None}
 with zipfile.ZipFile(chain.WS/'outputs/RUSSIA-RP-2.4.3.apk')as apk:
  for abi,pin in chain.capture.PINS.items():
   for lib in('libGame.so','libmultiplayer.so'):
    key='lib/'+abi+'/'+lib;data=apk.read(key);e=chain.base.audit.ELF(data)
    if lib=='libGame.so':assert sha(data)==pin
    result['libraries'][key]={'sha256':sha(data),'bytes':len(data),**metadata(e,data)}
    if abi=='arm64-v8a'and lib=='libmultiplayer.so':result['MP_ARM64DirectReferences']=refs.direct64(e,data)
 result['limits']=['Binding and visibility metadata do not establish actual Android load order, namespace/global-group state, symbol interposition or resolver results.','Conservative direct-reference scan has the same branch/alias limitations as references-v1.json. A matched exported global alone is not evidence that MP mutates Game capabilities.']
 result['dependencies']=[{'path':p.relative_to(chain.WS).as_posix(),'sha256':sha(p.read_bytes())}for p in(Path(__file__),OUT/'scan_caps_references.py')]
 p=OUT/'binding-and-mp-v1.json';p.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'bytes':p.stat().st_size,'sha256':sha(p.read_bytes()),'bindings':{n:{'caps':v['RQCapsDynamicSymbol'],'symbolic':v['DT_SYMBOLICorDF_SYMBOLIC']}for n,v in result['libraries'].items()},'MPcandidateWriters':result['MP_ARM64DirectReferences']['candidateWriterFunctions'],'MPreferencCount':len(result['MP_ARM64DirectReferences']['references'])}),flush=True)
if __name__=='__main__':main()
