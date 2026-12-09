"""Re-run the unchanged saved oracle matrix with only the V3 sky shader."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parent;W=R.parents[2]
OLD=W/'work/engine-sky-lab-20261209/android'
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):b=p.read_bytes();return {'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
def main():
 mpath=R/'sky-cloud-shader-manifest-v3.json';assert sha(mpath.read_bytes())=='665d6f15e69d9da0c49fd977eff4fe2d5b7e2ad2776a9d4edc534e81555df9f0';m=json.loads(mpath.read_bytes())
 parent=OLD/'build-report.json';assert sha(parent.read_bytes())=='aa0935bc9cb3ed514ecfded8cb4c5293998e498947116b1e22c110c262f41256';b=json.loads(parent.read_bytes());pins=b['sourceBinding'].copy()
 for n,h in pins.items():assert sha((W/n).read_bytes())==h
 oldshader=(OLD.parent/'shaders/sky-atmosphere-v2.fragment.glsl').read_bytes();newshader=(R/'shaders/sky-atmosphere-v3.fragment.glsl').read_bytes()
 assert sha(newshader)==m['shaders']['sky-atmosphere-v3.fragment.glsl']['sha256']
 header=(OLD/'sky_sources.h').read_bytes();assert header.count(oldshader)==1;header=header.replace(oldshader,newshader)
 cpp=(OLD/'diagnostic-v2/sky_fixture.cpp').read_bytes();cpp=cpp.replace(b'rrp-owned-sky-cloud-Android-ES2-diagnostic-v2',b'rrp-owned-sky-cloud-Android-ES2-fixture-v3')
 out=R/'android-v3';out.mkdir(exist_ok=False);source=out/'sky_fixture.cpp';source.write_bytes(cpp);h=out/'sky_sources.h';h.write_bytes(header)
 compiler=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe');binary=out/'sky-fixture-x86_64';args=[str(compiler),'--target=x86_64-linux-android26','-std=c++17','-O2','-fno-fast-math','-static-libstdc++','-Wall','-Wextra','-Werror',str(source),'-lEGL','-lGLESv2','-Wl,-z,max-page-size=16384','-o',str(binary)]
 result=subprocess.run(args,capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(out/'compile.log').write_bytes(result.stdout+result.stderr);assert result.returncode==0,(result.stdout+result.stderr).decode();assert 0<binary.stat().st_size<3*1024**2
 for p in(Path(__file__).resolve(),source,h,mpath):pins[p.relative_to(W).as_posix()]=sha(p.read_bytes())
 for row in m['shaders'].values():assert sha((W/row['path']).read_bytes())==row['sha256'];pins[row['path']]=row['sha256']
 b.update(schema='rrp-owned-sky-Android-fixture-build-v3',sourceBinding=pins,artifact=bind(binary),command=args,scope='V3 normalization precision candidate; SAME frozen double oracle, cases, thresholds, authored pixels and disabled gates as saved failingV2.',parent=bind(parent),deriver=bind(Path(__file__).resolve()),GLExecuted=False)
 report=out/'build-report.json';report.write_text(json.dumps(b,indent=2)+'\n')
 runner=(OLD/'run_fixture.py').read_text('utf8');anchor='R=Path(__file__).resolve().parent;L=R.parent;W=L.parents[1]';assert runner.count(anchor)==1;runner=runner.replace(anchor,'R=Path(__file__).resolve().parent;W=R.parents[3]')
 for a,new in(('aa0935bc9cb3ed514ecfded8cb4c5293998e498947116b1e22c110c262f41256',sha(report.read_bytes())),('589b47d619a160d8f8e38b94c78c43e0c7eb01ee96cde83476ca33325434c0fe',sha(binary.read_bytes())),('1192360',str(binary.stat().st_size)),('sky-v2-','sky-v3-'),('rrp-owned-sky-cloud-Android-ES2-execution-v1','rrp-owned-sky-cloud-Android-ES2-execution-v3')):assert a in runner;runner=runner.replace(a,new)
 (out/'run_fixture.py').write_bytes(runner.encode());print(json.dumps({'binary':bind(binary),'report':bind(report)}))
if __name__=='__main__':main()
