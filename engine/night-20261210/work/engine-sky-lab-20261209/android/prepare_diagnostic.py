"""Preserve first failing fixture and derive detailed sample diagnostics only."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parent;W=R.parents[2]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out=R/'diagnostic-v2';out.mkdir(exist_ok=False)
 old=(R/'sky_fixture.cpp').read_bytes();s=old.decode();anchor='check(error<=2.5,"separate double analytic sky sample");'
 assert s.count(anchor)==1
 replacement='check(error<=2.5,std::string("sky|")+c.name+"|variant="+std::to_string(which)+"|xy="+std::to_string(samples[s][0])+","+std::to_string(samples[s][1])+"|channel="+std::to_string(ch)+"|actual="+std::to_string(actual[ch])+"|expected="+std::to_string(skyExpected[i][which][s][ch]));'
 s=s.replace(anchor,replacement).replace('rrp-owned-sky-cloud-Android-ES2-fixture-v1','rrp-owned-sky-cloud-Android-ES2-diagnostic-v2')
 cpp=out/'sky_fixture.cpp';cpp.write_bytes(s.encode());header=out/'sky_sources.h';header.write_bytes((R/'sky_sources.h').read_bytes())
 compiler=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe');binary=out/'sky-fixture-x86_64';args=[str(compiler),'--target=x86_64-linux-android26','-std=c++17','-O2','-fno-fast-math','-static-libstdc++','-Wall','-Wextra','-Werror',str(cpp),'-lEGL','-lGLESv2','-Wl,-z,max-page-size=16384','-o',str(binary)]
 result=subprocess.run(args,capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(out/'compile.log').write_bytes(result.stdout+result.stderr);assert result.returncode==0,(result.stdout+result.stderr).decode()
 build=json.loads((R/'build-report.json').read_bytes());build['sourceBinding'][cpp.relative_to(W).as_posix()]=sha(cpp.read_bytes());build['sourceBinding'][header.relative_to(W).as_posix()]=sha(header.read_bytes());build['artifact']={'path':binary.relative_to(W).as_posix(),'bytes':binary.stat().st_size,'sha256':sha(binary.read_bytes())};build['diagnosticChangesOnly']=True;build['parentFixtureSHA256']=sha(old);report=out/'build-report.json';report.write_text(json.dumps(build,indent=2)+'\n')
 runner=(R/'run_fixture.py').read_text('utf8');runner=runner.replace("R=Path(__file__).resolve().parent;L=R.parent;W=L.parents[1]","R=Path(__file__).resolve().parent;L=R.parents[1];W=L.parents[1]")
 for a,b in(('aa0935bc9cb3ed514ecfded8cb4c5293998e498947116b1e22c110c262f41256',sha(report.read_bytes())),('589b47d619a160d8f8e38b94c78c43e0c7eb01ee96cde83476ca33325434c0fe',sha(binary.read_bytes())),('1192360',str(binary.stat().st_size)),('sky-v2-','sky-diagnostic-v2-')):runner=runner.replace(a,b)
 (out/'run_fixture.py').write_bytes(runner.encode());print(json.dumps({'binarySHA256':sha(binary.read_bytes()),'buildReportSHA256':sha(report.read_bytes())}))
if __name__=='__main__':main()
