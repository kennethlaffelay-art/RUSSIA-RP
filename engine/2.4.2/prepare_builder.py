"""Derive a narrow 242 builder; never alter released builders or APKs."""
from pathlib import Path
import hashlib,re
R=Path(__file__).resolve().parent;OLD=R.parent/'engine-upgrade-20261208'

def once(s,a,b):
 assert s.count(a)==1,'Builder derivation marker differs: '+a
 return s.replace(a,b)

def main():
 s=(OLD/'build_apk_241.py').read_text('utf8')
 assert hashlib.sha256((OLD/'build_apk_241.py').read_bytes()).hexdigest()=='1e079877a29d307c39a206bbdf2f3fc986b691c527b91ea7d00112672a03314f'
 s=s.replace('2.4.1','2.4.2').replace('2.4.0','2.4.1').replace('241','242')
 s=re.sub(r'\b95\b','96',s);s=re.sub(r'\b94\b','95',s)
 s=s.replace('58f3e090c686e0fd5fd80a790dd8bb697be34209b4d1e9e94c898d1e6e3cfbe6','471fbe86c84b62900803c6c08592abeecb887a3cee6c06c6222172b3764cec66')
 s=once(s,"'next-integration/scene-next-build-report.json'","'build/scene-build-report.json'")
 s=once(s,"'rrp-isolated-scene-next-build-v1'","'rrp-evening-scene-build-v1'")
 s=s.replace("'multiDirectionalProfiles':20 if args.profile=='full' else 0,", "'staticMultiDirectionalProfiles':20,'skinnedMultiDirectionalEnabled':args.profile=='full',")
 s=s.replace("'nativeFallbackTo240'","'nativeFallbackTo241'")
 s=s.replace("'Released2.3.0 baseline changed'","'Released2.4.1 baseline changed'")
 dest=R/'build_apk.py'
 if dest.exists():assert dest.read_text('utf8')==s,'Refusing changed builder overwrite'
 else:dest.write_text(s,encoding='utf8',newline='\n')
 print('Prepared isolated2.4.2 builder; no APK modified')
if __name__=='__main__':main()
