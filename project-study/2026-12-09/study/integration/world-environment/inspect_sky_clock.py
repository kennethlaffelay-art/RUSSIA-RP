"""Pinned native sky clock table + a valid-time mathematical model only.
No native function, Game, GPU or model rendering is executed.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,struct,subprocess,sys
sys.dont_write_bytecode=True
from elf_view import ELFView
OUT=Path(__file__).resolve().parent
WS=OUT.parents[4]
OBJ=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/llvm-objdump.exe')
NAME='_ZN7CSkyBox19UpdateFromGameClockEv'
def sha(b):return hashlib.sha256(b).hexdigest()
def f32(n):return struct.unpack('<f',struct.pack('<f',n))[0]
def model(anchor,t):
 assert 0<=t<1440
 index=next((i for i in range(3,-1,-1)if t>=anchor[i]),3)
 duration=(anchor[(index+1)&3]-anchor[index])%1440
 elapsed=(t-anchor[index])%1440
 ratio=f32(f32(elapsed)/f32(duration))
 mix=0.0 if ratio<=0.5 else min(1.0,max(0.0,f32(f32(ratio-0.5)*2.0)))
 return {'skyIndex':index,'mix':mix}
def main():
 inv=json.loads((OUT/'native-inventory.json').read_text('utf8'));pin=next(r for r in inv['libraries']if r['APKMember']=='lib/arm64-v8a/libmultiplayer.so')
 p=WS/pin['path'];data=p.read_bytes();assert sha(data)==pin['sha256'];view=ELFView(data);s=view.by_name[NAME]
 proc=subprocess.run([str(OBJ),'-d','--no-show-raw-insn','--demangle','--start-address='+str(s['value']),
   '--stop-address='+str(s['value']+s['size']),str(p)],capture_output=True,text=True,timeout=10,creationflags=subprocess.CREATE_NO_WINDOW);assert proc.returncode==0
 match=re.search(r'\badr\s+x10,\s*(0x[0-9a-f]+)',proc.stdout);assert match
 table=view.at(int(match.group(1),16),16);assert table is not None
 anchors=list(struct.unpack('<4I',table));assert anchors==[300,540,1080,1320]
 assert all(0<=a<1440 for a in anchors)and anchors==sorted(anchors)
 # Bind the mathematical recipe to explicit constants/operators, without saving instructions/addresses.
 assert re.search(r'\bmadd\s+w9,\s*w8,\s*w10,\s*w9',proc.stdout)
 assert re.search(r'\bmov\s+w10,\s*#0x3c',proc.stdout)
 assert re.search(r'\band\s+w11,\s*w11,\s*#0x3',proc.stdout)
 assert proc.stdout.count('#0x5a0')==2
 assert '#0.50000000' in proc.stdout and '#-0.50000000' in proc.stdout
 assert re.search(r'\bfadd\s+s0,\s*s0,\s*s0',proc.stdout)
 values=[model(anchors,t)for t in range(1440)]
 assert all(0<=r['skyIndex']<=3 and 0<=r['mix']<=1 for r in values)
 samples=sorted({0,1439,*anchors,*[(x-1)%1440 for x in anchors],*[(anchors[i]+((anchors[(i+1)&3]-anchors[i])%1440)//2)%1440 for i in range(4)]})
 consumers=json.loads((OUT/'native-consumers-arm64.json').read_text('utf8'));proof=next(r for r in consumers['functions']if r['symbol']==NAME)
 symbols=[r['symbol']for r in proof['linearReferenceObservations']if r['operation']=='GOT_reference']
 assert '_ZN6CClock18ms_nGameClockHoursE' in symbols and '_ZN6CClock20ms_nGameClockMinutesE' in symbols
 assert not any('Weather' in x for x in symbols)
 result={'schema':'rrp-current-sky-clock-static-recipe-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'status':'pinned_static_math_model_not_native_render','memberSHA256':pin['sha256'],'symbol':NAME,
  'bodyBytes':s['size'],'bodySHA256':sha(view.symbol_bytes(NAME)),
  'anchorMinutes':anchors,'anchorTimes':['05:00','09:00','18:00','22:00'],'anchorTableSHA256':sha(table),
  'recipe':{'clockInput':'unsigned hour*60+unsigned minute','intervals':'four cyclic anchor intervals; previous night interval before first anchor',
    'coefficient':'0 during first half; clamp(2*elapsed/duration-1,0,1) during second half; native float32 arithmetic',
    'outputs':['m_iSkyType','m_fSkyMixCoef'],'directWeatherInputObservedInThisHelper':False},
  'validTimeModelChecks':{'cases':1440,'indexAlways0To3':True,'coefficientAlways0To1':True,'nativeFunctionExecuted':False},
  'boundaryModelSamples':[{'hour':t//60,'minute':t%60,**model(anchors,t)}for t in samples],
  'limits':['This is a mathematical model tied to decoded constants/operators, not execution of native code or a captured sky frame.',
   'Actual sky texture order, caller scheduling, loader/global alias binding and physical rendering remain unqualified.',
   'No direct weather read in this helper does not establish that the entire sky renderer ignores weather.',
   'Raw disassembly, numeric addresses and Game offsets are not published; no shared graphics or cache change.']}
 (OUT/'sky-clock-recipe.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
 print(json.dumps({'anchors':result['anchorTimes'],'validTimeModelCases':1440,'nativeFunctionExecuted':False}))
if __name__=='__main__':main()
