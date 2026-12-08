"""Read-only named-function direct-PLT sampler call inventory, with explicit gaps."""
from pathlib import Path
import bisect,hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[2]
s=importlib.util.spec_from_file_location('sampler_inventory',OUT/'inventory_native.py');i=importlib.util.module_from_spec(s);s.loader.exec_module(i)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 report={'schema':'rrp-native-sampler-direct-calls-v1','installedHooks':0,'ABIs':{}}
 with zipfile.ZipFile(ROOT/'outputs/RUSSIA-RP-2.4.2.apk')as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   libs={}
   for library in('libGame.so','libmultiplayer.so'):
    raw=z.read('lib/'+abi+'/'+library);e=i.m.ELF(raw);rel={}
    for section in e.sections:
     if section['type']not in(4,9):continue
     for off in range(section['offset'],section['offset']+section['size'],section['entsize']):
      a,info=struct.unpack_from('<QQ'if e.bits==64 else'<II',raw,off);index=info>>(32 if e.bits==64 else 8)
      if index<len(e.symbols):rel[a]=e.symbols[index]['name']
    names={n for n in rel.values()if n.startswith('gl')and any(k in n for k in('TexParameter','Sampler','TexStorage'))}
    imports=[{'slot':hex(a),'symbol':n}for a,n in rel.items()if n in names]
    # Resolve PLT stubs once; later scan direct branch operands only. Correct
    # ARM/Thumb mode is selected from each function symbol's own ABI tag.
    plt=next(s for s in e.sections if s['name']=='.plt');targets={}
    step=4 if e.bits==64 else 2
    for p in range(plt['address'],plt['address']+plt['size'],step):
     r=i.c.imported_target(e,p,rel)
     if not r and e.bits==32 and p+4<plt['address']+plt['size']and e.bytes(p,4)==bytes.fromhex('7847c046'):
      r=i.c.imported_target(e,p+4,rel)
     if r and r.get('symbol')in names:targets[p]=r
    rows=[];seen=set();scanned=0
    for sym in e.symbols:
     if not sym['section']or sym['type']!=2 or not sym['size']:continue
     key=(sym['address'],sym['size'])
     if key in seen:continue
     seen.add(key);scanned+=1
     cap=i.m.capstone
     md=cap.Cs(cap.CS_ARCH_ARM64,cap.CS_MODE_ARM)if e.bits==64 else cap.Cs(cap.CS_ARCH_ARM,cap.CS_MODE_THUMB if sym['address']&1 else cap.CS_MODE_ARM)
     try:code=e.bytes(sym['address'],sym['size'])
     except ValueError:continue
     for pc,size,op,args in md.disasm_lite(code,sym['address']&~1):
      if op not in('bl','blx','b','b.w')or not args.startswith('#0x'):continue
      target=int(args[1:],16);call=targets.get(target)
      if call:rows.append({'caller':sym['name'],'pc':hex(pc),'branch':op,**call})
    libs[library]={'sha256':sha(raw),'uniqueNamedFunctionsScanned':scanned,'relatedImports':imports,'directPLTCalls':rows,
      'samplerObjectImportsPresent':any(n.startswith(('glBindSampler','glSampler','glGenSampler','glDeleteSampler'))for n in names)}
    print(abi,library,scanned,len(rows),flush=True)
   report['ABIs'][abi]=libs
 report['sourceSHA256']=sha(Path(__file__).read_bytes());report['limits']=['Only named exported ELF function extents and direct branches to recognized PLT entries are inventoried.','This is not a closure proof for arbitrary indirect pointers, dynamic eglGetProcAddress/dlsym, foreign binary/code patches or concurrent GOT writers.','Absence of imported GL sampler-object APIs does not prohibit a third-party module from binding a sampler. Runtime guards query actual current-unit sampler binding on ES3.'];report['passed']=True
 (OUT/'sampler-direct-calls.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
if __name__=='__main__':main()
