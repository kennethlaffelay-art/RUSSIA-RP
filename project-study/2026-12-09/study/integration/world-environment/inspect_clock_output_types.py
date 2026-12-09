"""Static getter output widths + safe independent int32 buffer model.
No real getter, caller mismatch, byte-field address or memory corruption fixture.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,struct,subprocess,sys
sys.dont_write_bytecode=True
from elf_view import ELFView
OUT=Path(__file__).resolve().parent
WS=OUT.parents[4]
OBJ=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/llvm-objdump.exe')
NAME='_ZN5CGame12GetWorldTimeEPiS0_'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 inventory=json.loads((OUT/'native-inventory.json').read_text('utf8'));rows=[]
 for abi in ('armeabi-v7a','arm64-v8a'):
  pin=next(r for r in inventory['libraries'] if r['APKMember']=='lib/'+abi+'/libmultiplayer.so')
  p=WS/pin['path'];data=p.read_bytes();assert sha(data)==pin['sha256']
  view=ELFView(data);s=view.by_name[NAME];start=s['value']&~1 if abi=='armeabi-v7a'else s['value']
  args=[str(OBJ),'-d','--no-show-raw-insn','--demangle','--start-address='+str(start),'--stop-address='+str(start+s['size'])]
  if abi=='armeabi-v7a':args.append('--triple=thumbv7-linux-androideabi')
  proc=subprocess.run(args+[str(p)],capture_output=True,text=True,timeout=10,creationflags=subprocess.CREATE_NO_WINDOW);assert proc.returncode==0
  stores=[]
  for line in proc.stdout.splitlines():
   m=re.match(r'\s*[0-9a-f]+:\s+([a-z0-9.]+)\s+(.*)',line)
   if not m:continue
   op,operand=m.groups()
   if abi=='armeabi-v7a':match=op in('str','str.w') and re.search(r'\[r[12](?:,\s*#0x0)?\]',operand)
   else:match=op=='str' and re.match(r'w[0-9]+,\s*\[x[12](?:,\s*#0x0)?\]',operand)
   if match:stores.append(4)
  assert stores==[4,4]
  rows.append({'ABI':abi,'memberSHA256':pin['sha256'],'calleeSymbol':NAME,'bodyBytes':s['size'],
    'bodySHA256':sha(view.at(start,s['size'])),'outputStoreWidthsBytes':stores,
    'outputRepresentation':'C++ int* outputs; independent valid int32 storage required',
    'staticWidthOnly':True,'nativeExecuted':False,'rawDisassemblySaved':False,'addressesSaved':False})
 cases=[]
 for hour,minute in ((0,0),(23,59),(12,30),(8,45)):
  # Correct, separate bytearrays, each large enough for one int32. Never modeled adjacent byte fields.
  hour_output=bytearray(4);minute_output=bytearray(4)
  struct.pack_into('<i',hour_output,0,hour);struct.pack_into('<i',minute_output,0,minute)
  assert struct.unpack_from('<i',hour_output)[0]==hour and struct.unpack_from('<i',minute_output)[0]==minute
  cases.append({'hour':hour,'minute':minute,'independentInt32Buffers':True,'passed':True})
 result={'schema':'rrp-clock-typed-output-static-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'outputs':rows,'safeModelCases':cases,'callerOperandsIncluded':False,'mismatchFixtureCreated':False,
  'nativeGetterCalled':False,'runtimeImpactEstablished':False,
  'defensiveRule':'Use valid independent int32 output storage, then explicitly validate/convert into narrower cache fields.',
  'limits':['Output width evidence does not establish any live caller/storage failure or its reachability.',
    'Clock consumer layout requires a separate private defensive review; no trigger sequence, field offsets or mismatch reproduction published.']}
 (OUT/'clock-output-types.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
 print(json.dumps({'ABIs':len(rows),'outputWidths':[4,4],'safeIndependentBufferCases':len(cases),'realNativeCalls':0,'mismatchFixture':False}))
if __name__=='__main__':main()
