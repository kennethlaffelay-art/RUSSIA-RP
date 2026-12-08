from pathlib import Path
R=Path(__file__).resolve().parent
def main():
 s=(R.parent/'host-preview/extract_shaders.py').read_text('utf8')
 s=s.replace('import hashlib,importlib.util,json,struct,sys','import gc,hashlib,importlib.util,json,struct,sys,time,shutil')
 s=s.replace('def main():','def extract_case(index):',1)
 s=s.replace('index=info>>32','symbol_index=info>>32').replace('if index>=len(e.symbols)','if symbol_index>=len(e.symbols)').replace('sym=e.symbols[index]','sym=e.symbols[symbol_index]').replace('target=0x3e00000+index*16','target=0x3e00000+symbol_index*16')
 s=s.replace("u.hook_add(UC_HOOK_CODE,hook)","hook_handle=u.hook_add(UC_HOOK_CODE,hook)")
 s=s.replace('def call(name,arg=0):','def call(name,arg=0,arg1=0):')
 s=s.replace('u.reg_write(UC_ARM64_REG_X0,arg);u.emu_start','u.reg_write(UC_ARM64_REG_X0,arg);u.reg_write(UC_ARM64_REG_X1,arg1);u.emu_start')
 s=s.replace("flags=call('PreviewSelection');assert flags==6,flags;stages={}","assert call('CrossCount')==56;profile=cstring(call('CrossName',index)).decode('ascii');flags=call('CrossSelect',index);assert flags==3,(index,profile,flags);stages={}")
 s=s.replace("p=call('PreviewSource',i)","p=call('CrossSource',index,i)")
 s=s.replace("f=ROOT/(label+'.glsl')","f=ROOT/(f'{index:02d}-'+label+'.glsl')")
 a=s.index(" out={'schema':");b=s.index("if __name__=='__main__':",a)
 s=s[:a]+''' out={'index':index,'profile':profile,'Bones':96,'actual242SkinnedCandidateReady':True,'actualNormalAdapterApplied':True,'selectionBits':flags,'stages':stages,'boundedVMMapBytes':0x4000000,'allocatorCalls':allocations,'allocatorBytes':heap-0x2000000,'nativeOSLoaded':False,'manualShaderTranslation':False}
 u.hook_del(hook_handle)
 return out

def main():
 assert shutil.disk_usage(ROOT).free>=800*1024**2,'Reserve800MiB required'
 start=time.monotonic();cases=[]
 for index in range(56):
  row=extract_case(index);cases.append(row);gc.collect();print(json.dumps({'index':index,'profile':row['profile'],'allocatorBytes':row['allocatorBytes'],'seconds':round(time.monotonic()-start,2)}),flush=True)
 assert len({r['profile']for r in cases})==56
 for r in cases:
  for stage in r['stages'].values():assert sha((ROOT/stage['file']).read_bytes())==stage['sha256']
 build=json.loads((ROOT/'shader-build-report.json').read_text())
 out={'schema':'rrp-host-cross-driver-actual242-shader-manifest-v1','status':'ready-for-independent-Intel-GLES3-compile-link','profiles':cases,'profileCount':56,'Bones':96,'probeSHA256':build['probeSHA256'],'sourceBuildReceiptSHA256':sha((ROOT/'shader-build-report.json').read_bytes()),'sourceSHA256':build['sourceSHA256'],'extractorSHA256':sha(Path(__file__).read_bytes()),'ELFLoaderSHA256':sha(Path(base.__file__).read_bytes()),'maximumVMMapBytesPerCase':0x4000000,'maximumAllocatorBytesPerCase':max(r['allocatorBytes']for r in cases),'freshVMPerCase':True,'nativeOSLoaded':False,'actualGLCompilePerformedByExtractor':False,'GameFrameVerified':False,'totalSeconds':time.monotonic()-start}
 total=sum(p.stat().st_size for p in ROOT.iterdir()if p.is_file());assert total<5*1024**2,total
 (ROOT/'shader-manifest.json').write_text(json.dumps(out,indent=2)+'\\n');print(json.dumps({'ready':True,'profiles':56,'files':224,'outputBytes':total,'manifestSHA256':sha((ROOT/'shader-manifest.json').read_bytes())}))
''' +s[b:]
 (R/'extract_all.py').write_text(s,'utf8')
if __name__=='__main__':main()
