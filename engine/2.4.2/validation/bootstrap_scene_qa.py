import pathlib,sys,json,subprocess,secrets,hashlib
V=pathlib.Path(__file__).resolve().parent;W=V.parents[2];sys.path.insert(0,str(V));import setup_owned as o
H=V/'scene-abi';H.mkdir(exist_ok=True);old=W/'work/engine-upgrade-20261208/validation/scene-abi'
owner=json.loads((o.PRIVATE/'owner.json').read_text());assert owner['owner']==o.OWNER
key=o.PRIVATE/'lab-sign.p12';password=o.PRIVATE/'lab-sign.pass';tc=json.loads((W/'work/unified-launch-20261206/toolchain/toolchain.json').read_text())
if not key.exists():
 assert not password.exists();password.write_text(secrets.token_urlsafe(36)+'\n')
 r=subprocess.run([tc['keytool'],'-genkeypair','-keystore',str(key),'-storetype','PKCS12','-storepass:file',str(password),'-keypass:file',str(password),'-alias','owned-lab','-keyalg','RSA','-keysize','2048','-validity','30','-dname','CN=Owned Synthetic Engine Evening QA'],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);assert r.returncode==0,'Private QA key creation failed'
assert key.is_file()and password.is_file()
copied={}
for name in ['ShadowBridge.java','SceneABIActivity.java','build_probe.py','run_probe.py']:
 target=H/name;assert not target.exists();data=(old/name).read_bytes();target.write_bytes(data);copied[name]=hashlib.sha256(data).hexdigest()
(H/'copy-provenance.json').write_text(json.dumps({'historicalSourceRoot':str(old),'copiedSHA256':copied,'privateKeyExported':False,'productionKeyUsed':False},indent=2)+'\n');print(json.dumps({'copied':list(copied),'ownKeyReady':True}))
