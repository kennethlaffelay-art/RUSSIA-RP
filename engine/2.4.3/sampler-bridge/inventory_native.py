"""Read-only exact2.4.2 native sampler transport inventory; no hooks installed."""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[2]
spec=importlib.util.spec_from_file_location('sampler_native_reader',ROOT/'work/scene-upgrade-20261206/native-research/audit_shadows.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
spec=importlib.util.spec_from_file_location('sampler_native_calls',ROOT/'work/render-upgrade-20261207/shadows/prove_consumer.py');c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 report={'schema':'rrp-late-native-sampler-inventory-v1','baseAPK':'2.4.2','hooksInstalled':0,'ABIs':{}}
 with zipfile.ZipFile(ROOT/'outputs/RUSSIA-RP-2.4.2.apk')as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   row={}
   for lib in('libGame.so','libmultiplayer.so'):
    raw=z.read('lib/'+abi+'/'+lib);e=m.ELF(raw);rel={}
    for sec in e.sections:
     if sec['type']not in(4,9):continue
     for off in range(sec['offset'],sec['offset']+sec['size'],sec['entsize']):
      address,info=struct.unpack_from('<QQ'if e.bits==64 else'<II',raw,off);index=info>>(32 if e.bits==64 else 8)
      if index<len(e.symbols):rel[address]=e.symbols[index]['name']
    names=[s['name']for s in e.symbols if s['size']and s['type']==2 and any(t in s['name']for t in('rqTextureMip','SetMipMode','TextureSelect','CheckAniso','TextureAniso','SetAniso','ES2BindActiveTextures','TextureCreate','TextureUpload','SetSampler','RQTexture6Create','ES2Texture18BindActiveTextures'))]
    functions={}
    for name in names:
     instructions=m.disassemble(e,e.by_name[name]);calls=[]
     for ins in instructions:
      if ins['op']in('bl','blx','b','b.w')and ins['args'].startswith('#0x'):
       target=int(ins['args'][1:],16);call=c.imported_target(e,target,rel)
       if not call:call={'symbol':next((s['name']for s in e.symbols if (s['address']&~1)==target),None)}
       calls.append({'pc':ins['address'],**call})
     functions[name]={'symbol':e.by_name[name],'instructions':instructions,'calls':calls}
    row[lib]={'sha256':sha(raw),'functions':functions,'parameterGOT':[{'slot':hex(a),'symbol':n}for a,n in rel.items()if n in('glTexParameteri','glTexParameterf','glBindSampler','glSamplerParameteri','glSamplerParameterf')],'samplerSymbols':[s for s in e.symbols if any(t in s['name']for t in('Sampler','sampler','Mipmapping','ActiveTexture','selected'))]}
    print(abi,lib,[(n,v['symbol']['size'])for n,v in functions.items()])
   report['ABIs'][abi]=row
 (OUT/'native-inventory.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
if __name__=='__main__':main()
