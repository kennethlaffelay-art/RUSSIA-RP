"""Passive bounded direct-call witness for three existing Game consumers.
Only trusted host llvm-objdump executes. Project .so is input data, never loaded.
Raw disassembly and function addresses remain transient RAM, never output/saved.
"""
from pathlib import Path
from datetime import datetime,timezone
import collections,hashlib,json,re,struct,subprocess
OUT=Path(__file__).resolve().parent
AUDIT=OUT.parent
WS=AUDIT.parents[4]
OBJ=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/llvm-objdump.exe')
LIB=WS/'work/interior-native-audit/arm64-v8a/libGame.so'
NAMES=[
 '_ZN24CCustomCarEnvMapPipeline24pluginEnvMatStreamReadCBEP8RwStreamiPvii',
 '_ZN24CCustomCarEnvMapPipeline25pluginSpecMatStreamReadCBEP8RwStreamiPvii',
 '_ZN24CCustomCarEnvMapPipeline14RegisterPluginEv']
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 inventory=json.loads((OUT/'symbols-evidence.json').read_text('utf8'))
 expected=next(r for r in inventory['libraries']if r['APKMember']=='lib/arm64-v8a/libGame.so')
 data=LIB.read_bytes();assert (len(data),sha(data))==(expected['bytes'],expected['sha256'])
 tool=OBJ.read_bytes();toolpin={'path':str(OBJ),'bytes':len(tool),'sha256':sha(tool)}
 ver=subprocess.run([str(OBJ),'--version'],capture_output=True,text=True,timeout=10,creationflags=subprocess.CREATE_NO_WINDOW)
 assert ver.returncode==0;toolpin['versionFirstLine']=ver.stdout.splitlines()[0]
 header=struct.unpack_from('<HHIQQQIHHHHHH',data,16);assert data[:6]==b'\x7fELF\x02\x01'and header[1]==183
 sections=[struct.unpack_from('<IIQQQQIIQQ',data,header[5]+i*header[10])for i in range(header[11])]
 symbols={}
 for section in sections:
  if section[1]!=11:continue
  st=sections[section[6]];strings=data[st[4]:st[4]+st[5]]
  for p in range(section[4],section[4]+section[5],section[9]):
   no,info,other,idx,value,size=struct.unpack_from('<IBBHQQ',data,p)
   name=strings[no:strings.index(0,no)].decode('utf8')
   if name in NAMES:symbols[name]=(value,size,idx)
 assert set(symbols)==set(NAMES)
 rows=[]
 for name in NAMES:
  address,size,section=symbols[name];assert 0<size<=4096
  source=sections[section];offset=source[4]+address-source[3]
  assert 0<=offset and offset+size<=len(data)
  command=[str(OBJ),'-d','--demangle','--start-address='+str(address),'--stop-address='+str(address+size),str(LIB)]
  proc=subprocess.run(command,capture_output=True,text=True,timeout=10,creationflags=subprocess.CREATE_NO_WINDOW)
  assert proc.returncode==0
  # Capture only symbolic direct call target names; discard numeric operands and all raw instructions.
  calls=re.findall(r'\bbl\s+0x[0-9a-f]+ <([^>]+)>',proc.stdout)
  instruction_lines=[line for line in proc.stdout.splitlines()if re.match(r'^\s*[0-9a-f]+:',line)]
  assert len(instruction_lines)==size//4
  rows.append({'symbol':name,'bodyBytes':size,'bodySHA256':sha(data[offset:offset+size]),
      'instructionsDecoded':len(instruction_lines),'directNamedCalls':calls,
      'indirectCalls':len(re.findall(r'\tblr\s',proc.stdout)),
      'branchConditionsExecuted':False,'rawDisassemblySaved':False,'addressesSaved':False})
 result={'schema':'rrp-current-game-passive-material-consumer-calls-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'status':'bounded_static_direct_call_witness','tool':toolpin,
  'source':{'path':LIB.relative_to(WS).as_posix(),'bytes':len(data),'sha256':sha(data),'matchesCurrentAPKMemberHash':True},
  'functions':rows,'totalFunctionBytesDisassembled':sum(r['bodyBytes']for r in rows),
  'limits':['Only three arm64 functions observed statically; no native callback, Game, plugin, VM, emulator or GPU executed.',
     'Named calls in an existing callback body do not establish callback registration or actual invocation in a loaded scene.',
     'RegisterPlugin body calling registration APIs does not establish that startup reached it or that a particular plugin ID/handler was registered.',
     'RwTextureRead/GetDatabase/Register call names are consumer-interface witnesses only; bank lookup/order/pixels are not studied here.',
     'No float-field unit interpretation, PBR parameter mapping, selected shader, VBO binding, or physical runtime result claimed.',
     'Raw disassembly, source addresses, numeric operands and binary bytes are not exported.']}
 (OUT/'consumer-calls.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps({'functions':len(rows),'totalBytes':result['totalFunctionBytesDisassembled'],
                   'GameExecuted':False,'rawDisassemblySaved':False}))
if __name__=='__main__':main()
