"""Compile source-bound independent fragment-intermediate fixture only."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess
R=Path(__file__).resolve().parent;P=R.parent;W=R.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):b=p.read_bytes();return {'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
def main():
 manifest=P/'manifest.json';assert sha(manifest.read_bytes())=='30ca0c3198a8300d77bfc30efebceb95353b8a425c877ab14a86c8b726e9afcf';m=json.loads(manifest.read_bytes());old=W/'work/engine-sky-lab-20261209';vertex=old/'shaders/sky.vertex.glsl';assert sha(vertex.read_bytes())=='5c70d57709f72896e0c7cef962ef5923ffbb7b9c33b2d3a4152f1843c3dce11c';casefile=old/'android/source-receipt.json';cases=json.loads(casefile.read_bytes())['skyCases'];cases=[c for c in cases if c['name']in('enabled-day','small-sun-axis','large-sun-axis')];assert len(cases)==3
 pins={manifest.relative_to(W).as_posix():sha(manifest.read_bytes()),vertex.relative_to(W).as_posix():sha(vertex.read_bytes()),casefile.relative_to(W).as_posix():sha(casefile.read_bytes())};lines=['static const char* skyVertex=R"RRPD('+vertex.read_text('utf8')+')RRPD";','struct Variant{const char* name;const char* fragment;};static const Variant variants[]={']
 for name,b in m['diagnosticFragments'].items():
  p=P.parent/b['path'];data=p.read_bytes();assert sha(data)==b['sha256'];pins[p.relative_to(W).as_posix()]=sha(data);lines.append('{'+json.dumps(name)+',R"RRPD('+data.decode()+')RRPD"},')
 lines.append('};struct SunCase{const char* name;float sun[4];};static const SunCase cases[]={')
 for c in cases:lines.append('{'+json.dumps(c['name'])+',{'+','.join(format(x,'.10e')+'f'for x in c['sun'])+'}},')
 lines.append('};');header=R/'sources.h';header_bytes=('\n'.join(lines)+'\n').encode()
 if header.exists():assert header.read_bytes()==header_bytes
 else:header.write_bytes(header_bytes)
 compiler=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe');binary=R/'normalization-fixture-x86_64';assert not binary.exists()
 args=[str(compiler),'--target=x86_64-linux-android26','-std=c++17','-O2','-fno-fast-math','-static-libstdc++','-Wall','-Wextra','-Werror',str(R/'fixture.cpp'),'-lEGL','-lGLESv2','-Wl,-z,max-page-size=16384','-o',str(binary)];result=subprocess.run(args,capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(R/'compile.log').write_bytes(result.stdout+result.stderr);assert result.returncode==0,(result.stdout+result.stderr).decode();assert 0<binary.stat().st_size<3*1024**2
 for p in(Path(__file__),R/'fixture.cpp',header):pins[p.relative_to(W).as_posix()]=sha(p.read_bytes())
 report={'schema':'rrp-independent-normalization-Android-build-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'sourceBinding':pins,'artifact':bind(binary),'command':args,'actualGame':False,'GLExecuted':False,'scope':'Three source-bound lab normalizations;27 GLES2 draws; RGB24 intermediate observations, not a normative intrinsic precision guarantee.'}
 for n,h in pins.items():assert sha((W/n).read_bytes())==h
 p=R/'build-report.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'artifact':bind(binary),'buildReport':bind(p)}))
if __name__=='__main__':main()
