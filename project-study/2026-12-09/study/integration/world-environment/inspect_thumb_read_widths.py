"""Bounded Thumb static check of ordinary valid payload ReadBits widths only.
No cache/caller-layout equivalence claim, clock-control body or native execution.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,struct,subprocess,sys
sys.dont_write_bytecode=True
from elf_view import ELFView
from inspect_native_calls import OBJ
OUT=Path(__file__).resolve().parent
WS=OUT.parents[4]
NAMES={'_Z9WorldTimeP13RPCParameters':1,'_Z9SetTimeExP13RPCParameters':2,'_Z7WeatherP13RPCParameters':1}
def sha(b):return hashlib.sha256(b).hexdigest()
def plt_symbol(view,target):
 """Resolve the observed three-instruction ARM PLT recipe to its GOT relocation.
 Numeric code/relocation addresses are transient and never exported.
 """
 raw=view.at(target,12)
 if raw is None:return None
 value=None
 for i,word in enumerate(struct.unpack('<III',raw)):
  if (word>>25)&7==1 and (word>>21)&15==4:
   rn=(word>>16)&15;rd=(word>>12)&15
   if rd!=12:return None
   n=word&255;rot=((word>>8)&15)*2;n=((n>>rot)|(n<<(32-rot)))&0xffffffff if rot else n
   base=target+i*4+8 if rn==15 else value if rn==12 else None
   if base is None:return None
   value=(base+n)&0xffffffff
  elif (word>>26)&3==1 and (word>>20)&1 and (word>>16)&15==12 and (word>>12)&15==15:
   if value is None or not ((word>>24)&1):return None
   delta=word&4095;loc=value+delta if (word>>23)&1 else value-delta
   rel=view.relocations.get(loc);return rel['symbol'] if rel and rel['symbol'] else None
  else:return None
 return None
def main():
 inv=json.loads((OUT/'native-inventory.json').read_text('utf8'));pin=next(x for x in inv['libraries'] if x['APKMember']=='lib/armeabi-v7a/libmultiplayer.so')
 p=WS/pin['path'];data=p.read_bytes();assert (len(data),sha(data))==(pin['bytes'],pin['sha256']);view=ELFView(data);rows=[]
 for name,count in NAMES.items():
  s=view.by_name[name];start=s['value']&~1;assert s['value']&1 and 0<s['size']<=4096
  r=subprocess.run([str(OBJ),'-d','--triple=thumbv7-linux-androideabi','--no-show-raw-insn','--demangle','--start-address='+str(start),'--stop-address='+str(start+s['size']),str(p)],capture_output=True,text=True,timeout=10,creationflags=subprocess.CREATE_NO_WINDOW);assert r.returncode==0
  regs={};reads=[];decoded=0
  for line in r.stdout.splitlines():
   m=re.match(r'\s*[0-9a-f]+:\s+([a-z0-9.]+)\s*(.*)',line)
   if not m:continue
   op=m.group(1);args=m.group(2).split('@',1)[0].strip();parts=[x.strip() for x in args.split(',')];decoded+=1
   if op in ('mov','movs','mov.w','movs.w','movw') and len(parts)>=2:
    n=re.fullmatch(r'#(-?(?:0x[0-9a-f]+|[0-9]+))',parts[1]);regs[parts[0]]=int(n.group(1),0) if n else regs.get(parts[1])
   if op in ('bl','blx'):
    # Keep @plt in the original line for exact labels, not the parsed operand.
    target=re.search(r'<([^>]+)>',m.group(2));target=target.group(1) if target else ''
    direct=re.match(r'(0x[0-9a-f]+)',m.group(2));resolved=plt_symbol(view,int(direct.group(1),16)) if direct else None
    if target=='_ZN6RakNet9BitStream8ReadBitsEPhib@plt' or resolved=='_ZN6RakNet9BitStream8ReadBitsEPhib':reads.append({'bits':regs.get('r2'),'rightAligned':regs.get('r3')==1})
    for rr in ('r0','r1','r2','r3','r12'):regs.pop(rr,None)
  assert len(reads)==count and all(x=={'bits':8,'rightAligned':True} for x in reads),(name,reads)
  rows.append({'symbol':name,'bodyBytes':s['size'],'bodySHA256':sha(view.at(start,s['size'])),'ThumbModeForced':True,'instructionsOrDataDecoded':decoded,'ordinaryReadBitsCalls':reads,'assertedReadCount':count})
 result={'schema':'rrp-world-environment-thumb-ordinary-read-widths-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'static_read_widths_only','memberSHA256':pin['sha256'],'functions':rows,'allAssertionsPassed':True,'limits':['Forced Thumb decoding and low-bit masking; automatic ARM decoding is inappropriate for these functions.','Only static ReadBits argument widths/right alignment are qualified; no full ARM32 cache store/order/setter or registration equivalence claim.','This is a linear immediate-value trace, not handler execution, received capture or transport envelope.','No clock-control caller, raw disassembly, numeric addresses, Game/VM/network execution or edits.']}
 (OUT/'thumb-read-widths.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps({'bodies':len(rows),'ReadBitsCalls':sum(len(x['ordinaryReadBitsCalls']) for x in rows),'allWidths8':True,'nativeExecuted':False}))
if __name__=='__main__':main()
