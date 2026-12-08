"""Extend the frozen MP patch VM with bounded compiler-rt/import handling.
Only Unicorn memory is modified. No runtime patch, file extraction or Game
process is used. A completed routine is not all-MP startup/lifecycle closure.
"""
from pathlib import Path
import hashlib,json,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2]
SOURCE=W/'work/engine-upgrade-20261208/world/capture_mp_mode_patches.py'
PIN='ba88845fa85d6df9276aff949910a2993cdea0ee20446ede1adfbd8a16d8e482'
def sha(b):return hashlib.sha256(b).hexdigest()
def load():
 raw=SOURCE.read_bytes();assert sha(raw)==PIN
 s=raw.decode('utf8')
 start="        elif plt['address'] <= address < plt['address'] + plt['size']:\n            return"
 replacement="""        elif name in ('memcpy','memmove','__memcpy_chk','__aeabi_memcpy','__aeabi_memcpy4','__aeabi_memcpy8','memset','__memset_chk','__aeabi_memset','__aeabi_memset4','__aeabi_memset8'):
            allregs=(arm.UC_ARM64_REG_X0,arm.UC_ARM64_REG_X1,arm.UC_ARM64_REG_X2) if is64 else (arm.UC_ARM_REG_R0,arm.UC_ARM_REG_R1,arm.UC_ARM_REG_R2)
            values=[u.reg_read(r)for r in allregs];destination=values[0]
            if name.startswith('__aeabi_memset'):count,value=values[1:];source=None
            elif 'memset'in name:value,count=values[1:];source=None
            else:source,count=values[1:]
            if not 0<=count<=4*1024*1024:raise ValueError('Memory helper bound exceeded')
            payload=bytes([value&255])*count if source is None else bytes(u.mem_read(source,count))
            if count:u.mem_write(destination,payload)
            if base<=destination<base+0x2000000:
                if destination+count>base+0x2000000:raise ValueError('Memory helper crosses Game boundary')
                writes.append({'offset':hex(destination-base),'bytes':count,'sha256':arm.m.sha(payload),'via':name})
            calls.append({'api':name,'bytes':count,'destinationIsGame':base<=destination<base+0x2000000});ret(destination)
        elif name in ('mprotect','cacheflush','__clear_cache'):
            calls.append({'api':name,'stub':'VM memory protection/cache only'});ret()
        elif name in ('strlen','__strlen_chk'):
            ret(len(cstring(u.reg_read(regs[0]))))
        elif text['address'] <= address < text['address'] + text['size']:
            # Actual packaged compiler-rt, ARM/Thumb veneers and internal
            # helper instructions remain inside the finite CPU VM.
            return
        elif plt['address'] <= address < plt['address'] + plt['size']:
            return"""
 assert s.count(start)==1;s=s.replace(start,replacement)
 s=s.replace("    plt = next(s for s in e.sections if s['name'] == '.plt')","    plt = next(s for s in e.sections if s['name'] == '.plt')\n    text = next(s for s in e.sections if s['name'] == '.text')")
 s=s.replace("    u.emu_start(entry['address'], 0x7000000, count=100000)","    u.emu_start(entry['address'], 0x7000000, count=100000)\n    if u.reg_read(pc)!=0x7000000:raise ValueError('Native instruction budget ended before original return')")
 namespace={'__file__':str(SOURCE),'__name__':'rrp_mp_frozen_refinement'};exec(compile(s,str(SOURCE)+'[bounded-refinement]','exec'),namespace)
 return namespace
def main():
 ns=load();out={'schema':'rrp-world-next-mp-startup-refinement-v1','installedHooks':0,'actualGameProcess':False,'allMPPathsProven':False,'ABIs':[]}
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.3.0.apk')as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   mp,game=[z.read('lib/'+abi+'/'+name)for name in('libmultiplayer.so','libGame.so')];rows=[]
   for name in('_Z19ApplyPatches_level0v','_Z22ApplySAMPPatchesInGamev'):
    try:rows.append({'completed':True,**ns['capture'](mp,game,abi,name)})
    except Exception as error:rows.append({'routine':name,'completed':False,'reason':str(error)})
   out['ABIs'].append({'abi':abi,'MPSHA256':sha(mp),'GameSHA256':sha(game),'routines':rows})
   print(json.dumps({'abi':abi,'routines':[{'routine':r['routine'],'completed':r['completed'],'reason':r.get('reason'),'writes':len(r.get('GameWrites',[])),'constructorWrites':len(r.get('constructorWrites',[]))}for r in rows]}),flush=True)
 out['frozenInputSHA256']=PIN;out['sourceSHA256']=sha(Path(__file__).read_bytes())
 (R/'mp-startup-refinement.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
