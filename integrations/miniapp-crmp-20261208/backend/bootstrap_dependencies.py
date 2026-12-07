from pathlib import Path
import base64,hashlib,io,json,os,subprocess,tarfile,urllib.request
R=Path(__file__).resolve().parent
T=Path.home()/'.cache/rrp-miniapp-node-20261208';T.mkdir(exist_ok=True)
version='12.2.3'
info=json.load(urllib.request.urlopen('https://registry.npmjs.org/npm/'+version,timeout=20))
assert info['version']==version and info['dist']['integrity']=='sha512-ovmNRRe76Jvcp1E6iOePQ6H9Zr4XMOrqgfaeGNhtRvP3XSl2Lo/a9C1N5/jRlLLrsqCem/omgGdZHpZ5a6yn1Q=='
dest=T/'npm-12.2.3';entry=dest/'package/bin/npm-cli.js'
if not (dest/'EXTRACTION-COMPLETE.json').exists():
 raw=urllib.request.urlopen(info['dist']['tarball'],timeout=30).read(10*1024*1024)
 assert base64.b64encode(hashlib.sha512(raw).digest()).decode()==info['dist']['integrity'].split('-',1)[1]
 dest.mkdir(exist_ok=True)
 with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz')as t:
  assert len(t.getmembers())<5000
  for member in t.getmembers():
   out=(dest/member.name).resolve();assert out.is_relative_to(dest.resolve()) and not member.issym() and not member.islnk()
   assert member.size<5*1024*1024
  t.extractall(dest,filter='data')
 (dest/'EXTRACTION-COMPLETE.json').write_text(json.dumps({'npmVersion':version,'integrity':info['dist']['integrity']}))
cfg=T/'empty.npmrc';cfg.write_text('registry=https://registry.npmjs.org/\n',encoding='utf8')
env=os.environ.copy();env['NPM_CONFIG_USERCONFIG']=str(cfg);env['NPM_CONFIG_CACHE']=str(T/'npm-cache');env.pop('NPM_TOKEN',None);env.pop('NODE_AUTH_TOKEN',None)
node=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe'
p=subprocess.run([str(node),str(entry),'install','--ignore-scripts','--no-fund','--no-audit','--save-exact'],cwd=R,env=env,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
(T/'npm-install.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,'Pinned install failed'
print(json.dumps({'npmVersion':version,'mysql2Version':json.loads((R/'node_modules/mysql2/package.json').read_text('utf8'))['version'],'installScriptsExecuted':False,'packageLockSHA256':hashlib.sha256((R/'package-lock.json').read_bytes()).hexdigest()}))
