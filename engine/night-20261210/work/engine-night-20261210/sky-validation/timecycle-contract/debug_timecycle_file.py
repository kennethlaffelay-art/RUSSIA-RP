"""Bounded real native timecycle table prefix + CColourSet in a synthetic VM.

No OS file IO from Game, Android, GPU or installed process. Explicit line and
scanf stubs carry the pinned actual text into native table-store instructions.
Stops at first CloseFile, BEFORE the separate timecycle-property file section.
"""
from pathlib import Path
import hashlib,importlib.util,json,math,re,struct,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[3]
BASE=W/'work/engine-upgrade-20261208/lighting/headlights/verify_native_abi.py'
s=importlib.util.spec_from_file_location('rrp_sky_native_loader',BASE)
base=importlib.util.module_from_spec(s);s.loader.exec_module(base)
from unicorn import Uc,UC_ARCH_ARM64,UC_ARCH_ARM,UC_MODE_ARM,UC_MODE_THUMB,UC_HOOK_CODE,UC_HOOK_MEM_INVALID
import unicorn.arm64_const as a64
import unicorn.arm_const as a32
FILE=W/'work/unified-launch-20261206/cache/materialized-g20-r2/data/timecyc.dat'
APK=W/'work/render-upgrade-20261207/build/published-download-qzngaort/RUSSIA-RP-2.3.0.apk'
GAMES={'arm64-v8a':'89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942','armeabi-v7a':'f0837bbbc850f984a78529e61f2f626adc20aa684b0a97dc8089db0efce91e17'}
INITIALISE='_ZN10CTimeCycle10InitialiseEb';CTOR='_ZN10CColourSetC1Eii'
END=0x3f00000;SCANF=0x3f02000;STACK=0x3800000;LINE=0x3000000;COLOUR=0x3010000
FIELDS=[('m_nSkyTopRed',0x24),('m_nSkyTopGreen',0x26),('m_nSkyTopBlue',0x28),('m_nSkyBottomRed',0x2a),('m_nSkyBottomGreen',0x2c),('m_nSkyBottomBlue',0x2e),('m_nSunCoreRed',0x30),('m_nSunCoreGreen',0x32),('m_nSunCoreBlue',0x34),('m_nSunCoronaRed',0x36),('m_nSunCoronaGreen',0x38),('m_nSunCoronaBlue',0x3a)]
HOURS=['Midnight','5AM','6AM','7AM','Midday','7PM','8PM','10PM']
def sha(b):return hashlib.sha256(b).hexdigest()
def binding(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def parse_text(raw):
 assert len(raw)<128*1024 and b'\0'not in raw
 lines=raw.decode('ascii').splitlines();rows=[];weather=[];label=None;weather_index=-1
 for number,line in enumerate(lines,1):
  if line.startswith('//////////// '):weather.append(line.split(maxsplit=1)[1]);weather_index+=1;label=None
  elif line.startswith('//')and line[2:]in HOURS:label=line[2:]
  elif line and not line.startswith('/'):
   tokens=line.split();assert len(tokens)==52
   assert weather_index>=0 and label==HOURS[len(rows)%8]
   floats=list(map(float,tokens));assert all(math.isfinite(x)for x in floats)
   rgb=list(map(int,tokens[9:21]));assert all(0<=x<=255 for x in rgb)
   rows.append({'physicalLine':number,'weatherIndex':weather_index,'weatherLabel':weather[-1],'timeIndex':len(rows)%8,'timeLabel':label,'nativeFlatIndex':(len(rows)%8)*23+weather_index,'skyTopRGB':rgb[:3],'skyBottomRGB':rgb[3:6],'sunCoreRGB':rgb[6:9],'sunCoronaRGB':rgb[9:12],'tokens':tokens})
 assert len(weather)==23 and len(rows)==184
 assert all(sum(x['weatherIndex']==i for x in rows)==8 for i in range(23))
 return lines,rows,weather

def run(abi,data,lines,rows):
 bits=64 if abi=='arm64-v8a'else 32;word=bits//8
 assert sha(data)==GAMES[abi]
 u=Uc(UC_ARCH_ARM64,UC_MODE_ARM)if bits==64 else Uc(UC_ARCH_ARM,UC_MODE_THUMB)
 u.mem_map(0,0x4000000);g=base.load(u,data,0)
 if bits==32:
  u.reg_write(a32.UC_ARM_REG_C1_C0_2,0xf<<20);u.reg_write(a32.UC_ARM_REG_FPEXC,0x40000000)
 PC=a64.UC_ARM64_REG_PC if bits==64 else a32.UC_ARM_REG_PC
 SP=a64.UC_ARM64_REG_SP if bits==64 else a32.UC_ARM_REG_SP
 LR=a64.UC_ARM64_REG_X30 if bits==64 else a32.UC_ARM_REG_LR
 def reg(n):return getattr(a64,'UC_ARM64_REG_X'+str(n))if bits==64 else getattr(a32,'UC_ARM_REG_R'+str(n))
 def cstring(addr,limit=4096):
  assert 0<addr<0x4000000-limit
  raw=bytes(u.mem_read(addr,limit));end=raw.find(b'\0');assert 0<=end<limit
  return raw[:end].decode('ascii')
 def ret(value=0):
  u.reg_write(reg(0),value);u.reg_write(PC,u.reg_read(LR))
 suffix='y'if bits==64 else'j'
 names={'setDir':'_ZN8CFileMgr6SetDirEPKc','open':'_ZN8CFileMgr8OpenFileEPKcS1_','loadLine':'_ZN11CFileLoader8LoadLineE'+suffix,'close':'_ZN8CFileMgr9CloseFileE'+suffix}
 stubs={g.by_name[name]['address']&~1:role for role,name in names.items()}
 scanf_slots=[]
 for section in g.sections:
  if section['type']not in(4,9):continue
  for p in range(section['offset'],section['offset']+section['size'],section['entsize']):
   offset,info=struct.unpack_from('<QQ'if bits==64 else'<II',data,p);idx=info>>(32 if bits==64 else 8)
   if g.symbols[idx]['name']=='sscanf':
    u.mem_write(offset,struct.pack('<Q'if bits==64 else'<I',SCANF));scanf_slots.append(hex(offset))
 assert len(scanf_slots)==2  # Native GLOB_DAT and JUMP_SLOT references.
 state={'line':0,'scan':0,'closed':False,'directories':[],'opened':[],'formats':set(),'callers':set(),'scanPointerRanges':[]}
 def hook(vm,pc,size,user):
  role=stubs.get(pc)
  if pc==0x3f01000:raise AssertionError(('Unexpected unresolved import',abi,hex(u.reg_read(LR))))
  if role=='setDir':state['directories'].append(cstring(u.reg_read(reg(0))));ret();return
  if role=='open':
   state['opened'].append({'path':cstring(u.reg_read(reg(0))),'mode':cstring(u.reg_read(reg(1)))});assert len(state['opened'])==1
   ret(0x1234);return
  if role=='loadLine':
   assert u.reg_read(reg(0))==0x1234 and state['line']<len(lines)
   line=lines[state['line']];state['line']+=1;raw=line.encode('ascii')+b'\0';assert len(raw)<2048
   u.mem_write(LINE,raw);ret(LINE);return
  if role=='close':
   assert u.reg_read(reg(0))==0x1234 and state['scan']==184
   state['closed']=True;u.emu_stop();return
  if pc!=SCANF:return
  text=cstring(u.reg_read(reg(0)));fmt=cstring(u.reg_read(reg(1)));state['formats'].add(fmt);state['callers'].add(hex(u.reg_read(LR)))
  specs=re.findall(r'%([df])',fmt);assert len(specs)==52 and re.sub(r'%[df]|\s','',fmt)==''
  tokens=text.split();assert tokens==rows[state['scan']]['tokens']and len(tokens)==52
  register_count=6 if bits==64 else 2;sp=u.reg_read(SP)
  pointers=[u.reg_read(reg(i+2))if i<register_count else struct.unpack('<Q'if bits==64 else'<I',bytes(u.mem_read(sp+(i-register_count)*word,word)))[0]for i in range(52)]
  assert len(set(pointers))==52 and all(STACK-0x1000<=p<=STACK-4 and p%4==0 for p in pointers)
  for typ,token,p in zip(specs,tokens,pointers):
   value=int(token)if typ=='d'else float(token);u.mem_write(p,struct.pack('<i'if typ=='d'else'<f',value))
  state['scanPointerRanges'].append([hex(min(pointers)),hex(max(pointers))]);state['scan']+=1;ret(52)
 handle=u.hook_add(UC_HOOK_CODE,hook)
 u.reg_write(SP,STACK);u.reg_write(LR,END if bits==64 else END|1);u.reg_write(reg(0),0)
 if bits==32:u.reg_write(a32.UC_ARM_REG_CPSR,0x30)
 trace=[]
 def trace_hook(vm,pc,size,user):
  trace.append(hex(pc))
  if len(trace)>40:trace.pop(0)
 def invalid(vm,access,address,size,value,user):
  target=R/('invalid-'+abi+'.json')
  report={'ABI':abi,'access':access,'address':hex(address),'size':size,'value':value,'PC':hex(u.reg_read(PC)),'SP':hex(u.reg_read(SP)),'LR':hex(u.reg_read(LR)),'registers':{str(i):hex(u.reg_read(reg(i)))for i in range(8 if bits==64 else 4)},'trace':trace,'state':{k:sorted(v)if isinstance(v,set)else v for k,v in state.items()}}
  target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True);return False
 u.hook_add(UC_HOOK_CODE,trace_hook);u.hook_add(UC_HOOK_MEM_INVALID,invalid)
 u.emu_start(g.by_name[INITIALISE]['address'],END,count=2000000)
 assert state['closed'] and state['scan']==184 and len(state['formats'])==1
 assert state['opened'][0]['path'].lower().replace('\\','/').endswith('timecyc.dat')
 u.hook_del(handle)
 symbols=[];table_comparisons=0
 for index,(name,offset)in enumerate(FIELDS):
  sym='_ZN10CTimeCycle'+str(len(name))+name+'E';symbol=g.by_name[sym];assert symbol['size']==184
  table=bytes(u.mem_read(symbol['address'],184))
  for row in rows:
   expected=int(row['tokens'][9+index]);actual=table[row['nativeFlatIndex']];assert actual==expected,(abi,name,row,actual,expected);table_comparisons+=1
  symbols.append({'symbol':sym,'address':hex(symbol['address']),'bytes':184,'tableSHA256':sha(table),'fieldOffset':hex(offset),'sourceTextZeroBasedColumn':9+index})
 ctor_comparisons=0
 for row in rows:
  u.mem_write(COLOUR,b'\xa5'*256);u.reg_write(SP,STACK);u.reg_write(LR,END if bits==64 else END|1)
  if bits==32:u.reg_write(a32.UC_ARM_REG_CPSR,0x30)
  for i,val in enumerate((COLOUR,row['timeIndex'],row['weatherIndex'])):u.reg_write(reg(i),val)
  u.emu_start(g.by_name[CTOR]['address'],END,count=20000)
  raw=bytes(u.mem_read(COLOUR,256));assert raw[220:]==b'\xa5'*36
  for index,(_,offset)in enumerate(FIELDS):
   assert struct.unpack_from('<H',raw,offset)[0]==int(row['tokens'][9+index]);ctor_comparisons+=1
 inventory={'symbol':g.by_name[INITIALISE],'bodySHA256':sha(g.bytes(g.by_name[INITIALISE]['address'],g.by_name[INITIALISE]['size'])),'instructions':base.disassemble(g,g.by_name[INITIALISE])}
 return {'passed':True,'GameSHA256':sha(data),'memoryMapBytes':0x4000000,'nativePrefixStoppedAtFirstCloseFile':True,'fullInitialiseExecuted':False,'sourceLineCalls':state['line'],'sscanfCalls':state['scan'],'nativeFormat':next(iter(state['formats'])),'sscanfGOTSlots':scanf_slots,'sscanfReturnPCs':sorted(state['callers']),'stubbedFunctions':{role:g.by_name[name]for role,name in names.items()},'stubbedDirectories':state['directories'],'stubbedOpenFile':state['opened'],'tableComparisons':table_comparisons,'actualCColourSetInstances':len(rows),'CColourSetFieldComparisons':ctor_comparisons,'sourceTables':symbols,'nativeParser':inventory}

def main():
 lines,rows,weather=parse_text(FILE.read_bytes());results={}
 with zipfile.ZipFile(APK)as z:
  for abi in GAMES:results[abi]=run(abi,z.read('lib/'+abi+'/libGame.so'),lines,rows)
 palette={'schema':'rrp-actual-timecyc-sky-sun-palette-v1','sourceFile':binding(FILE),'colorDomain':'Native authored uint8 RGB bytes; no gamma/linear/sRGB assertion','weatherLabels':weather,'timeLabelsFromFile':HOURS,'nativeFlatIndex':'timeIndex*23+weatherIndex','rows':[{k:v for k,v in row.items()if k!='tokens'}for row in rows],'nativeTimeInterpolationProven':False,'nativeWeatherInterpolationProven':False,'actualGame':False}
 dest=R/'actual-palettes.json';dest.write_text(json.dumps(palette,indent=2)+'\n','utf8')
 old=W/'work/engine-upgrade-20261208/lighting/sky-research/timecycle-field-verification.json'
 report={'schema':'rrp-actual-file-native-timecycle-parser-prefix-v1','status':'passed-bounded-native-code-in-synthetic-VM','sourceBinding':{'script':binding(Path(__file__)),'loader':binding(BASE),'actualFile':binding(FILE),'historicalSyntheticCtorProof':binding(old)},'artifactBinding':{'palette':binding(dest)},'abis':results,'tableComparisons':sum(x['tableComparisons']for x in results.values()),'nativeCColourSetComparisons':sum(x['CColourSetFieldComparisons']for x in results.values()),'actualGame':False,'AndroidExecuted':False,'GPUExecuted':False,'hooksInstalled':0,'productionModified':False,'limits':['Actual packaged native Initialise prefix and CColourSet instructions execute in separate bounded64MiB Unicorn address spaces; no original process, OS file loader, libc implementation, renderer or GPU executes.','SetDir/OpenFile/LoadLine and sscanf are explicit deterministic host stubs. sscanf uses the native captured52-conversion format and native ABI vararg destinations; standard decimal tokens only, not a general libc parser or malformed-file robustness proof.','The native prefix stops at FIRST CloseFile after184 rows, before loading the separate timecycle-property file and final Initialise tail. No claim that full Initialisation, resource mount, current weather/time selection or blending was exercised.','File comments qualify23 weather labels and8 time labels. Native loop writes transposed time*23+weather tables. File labels do not establish clock interpolation thresholds, dynamic weather choice or native sun orientation.','Authored RGB bytes are retained exactly; this proof does not identify their transfer function or a physically based atmosphere. New sky draw/context/queue ownership remains unimplemented.']}
 dest=R/'actual-file-native-parser-proof.json';dest.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({'status':report['status'],'tableComparisons':report['tableComparisons'],'CColourSetComparisons':report['nativeCColourSetComparisons'],'sha256':sha(dest.read_bytes())}))
if __name__=='__main__':main()
