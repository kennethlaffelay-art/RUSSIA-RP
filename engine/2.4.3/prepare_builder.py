"""Derive a narrow243 builder from the exact published242 builder."""
from pathlib import Path
import hashlib,re
R=Path(__file__).resolve().parent;OLD=R.parent/'engine-evening-20261208'
def once(s,a,b):
 assert s.count(a)==1,'Builder derivation marker differs: '+a
 return s.replace(a,b)
def main():
 p=OLD/'build_apk.py';assert hashlib.sha256(p.read_bytes()).hexdigest()=='22f00ed77e258b02dc9e8bebee4cae0671989bcb5954c17bd2a841cdba823f9a'
 s=p.read_text('utf8').replace('2.4.2','2.4.3').replace('2.4.1','2.4.2').replace('242','243')
 s=re.sub(r'\b96\b','97',s);s=re.sub(r'\b95\b','96',s)
 s=s.replace('471fbe86c84b62900803c6c08592abeecb887a3cee6c06c6222172b3764cec66','bfa73b587658a8cba06c7b3a04941eb5733e013d3c426555ac14fe9a4ff7770f')
 s=once(s,"'rrp-evening-scene-build-v1'","'rrp-late-scene-build-v1'")
 s=once(s,'def sha(p):return bh(pathlib.Path(p).read_bytes())',"def sha(p):\n h=hashlib.sha256()\n with pathlib.Path(p).open('rb')as f:\n  for b in iter(lambda:f.read(1048576),b''):h.update(b)\n return h.hexdigest()")
 s=s.replace("'skinnedMultiDirectionalEnabled':args.profile=='full'","'skinnedMultiDirectionalEnabled':True")
 s=s.replace("'nativeFallbackTo241'","'nativeFallbackTo242'")
 s=once(s,"'existingDirectionalUniformTransport':True,", "'existingDirectionalUniformTransport':True,'nativeSamplerAdapterPresent':args.profile=='full','anisotropyOwnRequestCap':4 if args.profile=='full' else None,'anisotropyPolicy':'native mip-trigger; persistent object state; existing higher values retained','gradientNumericPatchVersionsAccepted':args.profile=='full','worldBeforeHUDHookEnabled':False,'samplerHookPhysicalGameVerified':False,")
 s=s.replace("'all14OtherDEXPreserved':True","'all15DEXPreserved':True")
 out=R/'build_apk.py'
 if out.exists():assert out.read_text('utf8')==s,'Never overwrite changed builder'
 else:out.write_text(s,encoding='utf8',newline='\n')
 print('Prepared243 builder; no APK built or overwritten')
if __name__=='__main__':main()
