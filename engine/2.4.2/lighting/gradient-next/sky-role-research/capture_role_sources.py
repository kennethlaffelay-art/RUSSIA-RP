"""Feed observed native sky flags into pinned MP builder + Game rewriter.
Only the old rewriter VM mapping extent changes128MiB->72MiB; code untouched.
"""
from pathlib import Path
import ast,hashlib,json,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[4];BASE=WS/'work/render-upgrade-20261207/materials';OLD=WS/'work/engine-upgrade-20261208'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 observed=json.loads((ROOT/'sky-role-vm.json').read_text());flags={int(c['shaderFlags'],16)for row in observed['ABIs'].values()for c in row['cases']};assert flags=={0x10}
 p=BASE/'capture_builders.py';ns={'__name__':'rrp_sky_actual_flag_builder','__file__':str(p)};exec(compile(p.read_text(),str(p),'exec'),ns)
 p2=BASE/'capture_final_sources.py';src=p2.read_text();rn={'__name__':'rrp_sky_actual_flag_rewrite','__file__':str(p2)};exec(compile(src,str(p2),'exec'),rn)
 node=next(x for x in ast.parse(src).body if isinstance(x,ast.FunctionDef)and x.name=='capture');body=ast.get_source_segment(src,node);assert body.count('u.mem_map(0,0x8000000)')==1;body=body.replace('u.mem_map(0,0x8000000)','u.mem_map(0,0x4800000)');exec(compile(body,str(ROOT/'bounded_rewriter'),'exec'),rn)
 out=ROOT/'captured';out.mkdir(exist_ok=True);report={'schema':'rrp-evening-sky-observed-flags-source-identity-v1','nativeRoleReportSHA256':sha(ROOT/'sky-role-vm.json'),'observedFlags':['0x10'],'GameBuilderABI':'arm64-v8a','MPBuilderABI':'arm64-v8a','MP_SHA256':hashlib.sha256(ns['data']).hexdigest(),'Game_SHA256':hashlib.sha256(rn['data']).hexdigest(),'builderScriptSHA256':sha(p),'rewriterScriptSHA256':sha(p2),'rewriterVMAddressMapBytes':0x4800000,'nativeInstructionsChanged':False,'GLExecuted':False,'profiles':[]}
 v,_=ns['capture']('vertex',0x10);f,_=ns['capture']('fragment',0x10)
 for q in range(4):
  stages,_=rn['capture'](v,f,q);row={'flags':'0x10','controlledQuality':q,'stages':{}}
  for kind,text in stages.items():
   fp=out/f'observed-sky-00000010-quality{q}.{kind}.glsl';fp.write_text(text,encoding='utf8',newline='\n');known=OLD/f'lighting/sky-research/controlled-shaders/flags-00000010-quality{q}.{kind}.glsl';assert fp.read_bytes()==known.read_bytes();row['stages'][kind]={'file':fp.relative_to(ROOT).as_posix(),'sha256':sha(fp),'bytes':fp.stat().st_size,'byteEqualQualifiedOriginalProfile':True}
  report['profiles'].append(row)
 report['qualifiedKnownHeaderSHA256']=sha(ROOT.parent/'known_gradient_profile.h');report['actualARM32StringBuilderExecuted']=False;report['actualRuntimeSkyProgramOrPhysicalFrameObserved']=False
 (ROOT/'observed-source-proof.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'observedFlags':['0x10'],'qualityPairs':4,'allStagesByteEqualQualifiedProfile':True,'nativeInstructionsChanged':False}))
if __name__=='__main__':main()
