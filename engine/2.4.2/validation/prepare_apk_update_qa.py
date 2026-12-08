import pathlib,json,hashlib,subprocess,re,datetime,zipfile
V=pathlib.Path(__file__).resolve().parent;W=V.parents[2];O=W/'work/engine-upgrade-20261208/validation';H=V/'apk242';H.mkdir(exist_ok=True)
def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def members(p):
 with zipfile.ZipFile(p)as z:
  names=z.namelist();assert len(names)==len(set(names));return {n:hashlib.sha256(z.read(n)).hexdigest()for n in names if n!='META-INF/MANIFEST.MF'and not re.fullmatch(r'META-INF/[^/]+\.(SF|RSA|DSA|EC)',n,re.I)}
probe=V/'apk-chain/probe-build-v2';probe.mkdir(parents=True,exist_ok=True)
for name in ['prefs-probe.jar','build-report.json']:
 dest=probe/name
 if not dest.exists():dest.write_bytes((O/'apk-chain/probe-build-v2'/name).read_bytes())
assert sha(probe/'prefs-probe.jar')==json.loads((probe/'build-report.json').read_text())['jarSHA256']and (probe/'prefs-probe.jar').read_bytes()==(O/'apk-chain/probe-build-v2/prefs-probe.jar').read_bytes()
s=(O/'multi-directional-next/apk241/run_chain.py').read_text();s=s.replace('V=HERE.parents[1]','V=HERE.parent');s=s.replace("'RUSSIA-RP-2.4.0.apk','RUSSIA-RP-2.4.1.apk','RUSSIA-RP-2.4.1-compat.apk','RUSSIA-RP-2.4.1.apk'","'RUSSIA-RP-2.4.1.apk','RUSSIA-RP-2.4.2.apk','RUSSIA-RP-2.4.2-compat.apk','RUSSIA-RP-2.4.2.apk'");s=s.replace("['2.4.0','2.4.1','2.4.1-compat','2.4.1']","['2.4.1','2.4.2','2.4.2-compat','2.4.2']").replace('rrp-owned-apk241-update-chain-v1','rrp-owned-apk242-update-chain-v1');(H/'run_chain.py').write_text(s)
tc=json.loads((W/'work/unified-launch-20261206/toolchain/toolchain.json').read_text());cert='464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939';artifacts=[]
for name,version,code in [('RUSSIA-RP-2.4.1.apk','2.4.1',95),('RUSSIA-RP-2.4.2.apk','2.4.2',96),('RUSSIA-RP-2.4.2-compat.apk','2.4.2-compat',96)]:
 p=W/'outputs'/name;assert p.is_file();r=subprocess.run([tc['aapt2'],'dump','badging',str(p)],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);assert r.returncode==0;t=r.stdout.decode();(H/(name+'.badging.txt')).write_text(t);m=re.search(r"package: name='([^']+)' versionCode='([^']+)' versionName='([^']+)'",t);assert m and m.groups()==('com.russiarp.client',str(code),version)
 r=subprocess.run([tc['java'],'-jar',tc['apksigner_jar'],'verify','--verbose','--print-certs',str(p)],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);assert r.returncode==0;t=(r.stdout+r.stderr).decode();(H/(name+'.signature.txt')).write_text(t);assert cert in t.lower()and 'Verified using v2 scheme (APK Signature Scheme v2): true'in t;artifacts.append({'file':str(p.resolve()),'sha256':sha(p),'bytes':p.stat().st_size,'package':'com.russiarp.client','versionCode':code,'versionName':version,'certificateSHA256':cert,'signatureV2':True})
review={}
for profile,suffix in [('full',''),('compat','-compat')]:
 base=W/'outputs/RUSSIA-RP-2.4.1.apk';build=json.loads((V.parent/'build/game'/('242-'+profile+'-build-report.json')).read_text());assert sha(base)==build['baseAPK_SHA256']=='471fbe86c84b62900803c6c08592abeecb887a3cee6c06c6222172b3764cec66'
 a=members(base);b=members(W/'outputs'/('RUSSIA-RP-2.4.2'+suffix+'.apk'));changed=sorted(n for n in a.keys()&b.keys()if a[n]!=b[n]);added=sorted(b.keys()-a.keys());removed=sorted(a.keys()-b.keys());expected=['AndroidManifest.xml']+(['lib/arm64-v8a/librrpshadows.so','lib/armeabi-v7a/librrpshadows.so']if profile=='full'else[]);assert changed==sorted(expected),(profile,changed);assert added==['assets/render-upgrade-242/feature.json']and not removed,(added,removed)
 dex=[n for n in a if re.fullmatch(r'classes\d*\.dex',n)];assert len(dex)==15 and all(a[n]==b[n]for n in dex);review[profile]={'changed':changed,'added':added,'removed':removed,'all15DEXPreserved':True,'allOtherCacheUIGameMPRendererMembersPreserved':True,'comparedBase':str(base)}
(H/'static-review.json').write_text(json.dumps({'artifacts':artifacts},indent=2)+'\n');(H/'byte-allowlist-review.json').write_text(json.dumps({'status':'passed','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'profiles':review,'scope':'Every actual decompressed ZIP member byte hash except signing META-INF; no Game execution'},indent=2)+'\n');print(json.dumps({'staticAndZIPPassed':True,'artifacts':artifacts,'profiles':review}))
