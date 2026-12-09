"""Keep first verifier intact; add bounded invalid-memory/stub-state diagnostics."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 parent=R/'verify_timecycle_file.py';raw=parent.read_bytes();assert sha(raw)=='d2e27c9289632ddf6b23479e3817d34b34839f07e3f7877a0bc0a3e0666ac6f9';s=raw.decode();s=s.replace('UC_MODE_THUMB,UC_HOOK_CODE','UC_MODE_THUMB,UC_HOOK_CODE,UC_HOOK_MEM_INVALID')
 anchor=' u.emu_start(g.by_name[INITIALISE][\'address\'],END,count=2000000)';assert s.count(anchor)==1
 replacement=''' trace=[]
 def trace_hook(vm,pc,size,user):
  trace.append(hex(pc))
  if len(trace)>40:trace.pop(0)
 def invalid(vm,access,address,size,value,user):
  target=R/('invalid-'+abi+'.json')
  report={'ABI':abi,'access':access,'address':hex(address),'size':size,'value':value,'PC':hex(u.reg_read(PC)),'SP':hex(u.reg_read(SP)),'LR':hex(u.reg_read(LR)),'registers':{str(i):hex(u.reg_read(reg(i)))for i in range(8 if bits==64 else 4)},'trace':trace,'state':{k:sorted(v)if isinstance(v,set)else v for k,v in state.items()}}
  target.write_text(json.dumps(report,indent=2)+'\\n');print(json.dumps(report),flush=True);return False
 u.hook_add(UC_HOOK_CODE,trace_hook);u.hook_add(UC_HOOK_MEM_INVALID,invalid)
 u.emu_start(g.by_name[INITIALISE]['address'],END,count=2000000)'''
 s=s.replace(anchor,replacement);target=R/'debug_timecycle_file.py';assert not target.exists();target.write_bytes(s.encode());print(json.dumps({'diagnosticSHA256':sha(target.read_bytes())}))
if __name__=='__main__':main()
