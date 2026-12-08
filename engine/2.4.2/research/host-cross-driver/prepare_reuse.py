from pathlib import Path
R=Path(__file__).resolve().parent
def main():
 s=(R/'extract_all.py').read_text('utf8');a=s.index('def extract_case(index):');b=s.index(" assert call('CrossCount')",a);c=s.index(' u.hook_del(hook_handle)',b)
 pre=s[:a];setup=s[a:b].replace('def extract_case(index):','def create_vm():',1)
 setup=setup.replace('allocations=0','allocations=0;live={};freeblocks=[]')
 old="assert a<=1024*1024;p=heap;heap+=(max(a,16)+15)&~15;assert heap<0x3400000;uc.mem_write(p,bytes(max(a,16)));allocations+=1;ret(p)"
 new="""assert a<=1024*1024;needed=(max(a,16)+15)&~15;p=None
   for block,(address,capacity) in enumerate(freeblocks):
    if capacity>=needed:p=address;freeblocks.pop(block);live[p]=capacity;break
   if p is None:p=heap;heap+=needed;assert heap<0x3400000;live[p]=needed
   uc.mem_write(p,bytes(max(a,16)));allocations+=1;ret(p)"""
 assert old in setup;setup=setup.replace(old,new)
 setup=setup.replace("elif name in('free','__cxa_atexit','__cxa_finalize'):ret()","""elif name=='free':
   if a:assert a in live;freeblocks.append((a,live.pop(a)))
   ret()
  elif name in('__cxa_atexit','__cxa_finalize'):ret()""")
 setup+=" return call,cstring,lambda:(allocations,heap),u,hook_handle\n"
 tail=s[b:c].replace("f'{index:02d}-'","f'all56-{index:02d}-'")
 tail=tail.replace(" out={'index':index", " allocations,heap=metrics()\n out={'index':index,'name':profile")
 body="\ndef extract_case(index,vm):\n call,cstring,metrics,u,hook_handle=vm\n"+tail+" return out\n"
 main=s[s.index('def main():',c):].replace('start=time.monotonic();cases=[]','start=time.monotonic();cases=[];vm=create_vm()').replace('row=extract_case(index)','row=extract_case(index,vm)').replace("'freshVMPerCase':True","'freshVMPerCase':False,'trackedFreeListAllocator':True")
 (R/'extract_reuse.py').write_text(pre+setup+body+'\n'+main,'utf8')
if __name__=='__main__':main()
