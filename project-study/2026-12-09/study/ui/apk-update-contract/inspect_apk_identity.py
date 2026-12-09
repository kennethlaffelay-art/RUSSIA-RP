"""Read bounded APK metadata and public signing certificates, never private keys.

EOCD/signing block/manifest/central-directory metadata only. No entire APK hash,
payload signature verification, signer execution, install/uninstall/ADB or Game.
Whole APK integrity assertions stay qualified by existing official tool receipts.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(path):
 raw=path.read_bytes();return {'path':path.relative_to(W).as_posix(),'bytes':len(raw),'sha256':sha(raw)}
s=importlib.util.spec_from_file_location('update_axml',W/'work/unified-launch-20261206/client/backend/axml.py');axml=importlib.util.module_from_spec(s);s.loader.exec_module(axml)
def lp(data,at=0):
 assert at+4<=len(data);n=struct.unpack_from('<I',data,at)[0];at+=4;assert at+n<=len(data)
 return data[at:at+n],at+n
def sequence(data):
 out=[];at=0
 while at<len(data):
  assert len(out)<64;item,at=lp(data,at);out.append(item)
 assert at==len(data);return out
def signing(path):
 with path.open('rb')as f:
  size=path.stat().st_size;tailSize=min(size,65557);f.seek(size-tailSize);tail=f.read(tailSize)
  at=tail.rfind(b'PK\x05\x06');assert at>=0 and at+22<=len(tail)
  comment=struct.unpack_from('<H',tail,at+20)[0];assert at+22+comment==len(tail)
  disk,diskCD,nDisk,nTotal,cdSize,cd=struct.unpack_from('<4H2I',tail,at+4)
  assert disk==diskCD==0 and nDisk==nTotal and cdSize<8*1024*1024 and cd+cdSize==size-tailSize+at
  f.seek(cd-24);footer=f.read(24);blockSize=struct.unpack_from('<Q',footer)[0]
  assert footer[8:]==b'APK Sig Block 42'and 24<=blockSize<1024*1024
  begin=cd-blockSize-8;assert begin>=0;f.seek(begin);block=f.read(blockSize+8)
  assert struct.unpack_from('<Q',block)[0]==blockSize
 pairs=[];cursor=8;schemes=[]
 while cursor<len(block)-24:
  n=struct.unpack_from('<Q',block,cursor)[0];cursor+=8;assert 4<=n<=len(block)-24-cursor
  ident=struct.unpack_from('<I',block,cursor)[0];value=block[cursor+4:cursor+n];cursor+=n
  pairs.append({'id':f'0x{ident:08x}','bytes':len(value),'sha256':sha(value)})
  if ident not in(0x7109871a,0xf05368c0,0x1b93ad61):continue
  payload,end=lp(value);assert end==len(value);signers=[]
  for signer in sequence(payload):
   signedData,pos=lp(signer);digestData,spos=lp(signedData);certData,spos=lp(signedData,spos)
   minimum=maximum=None
   if ident in(0xf05368c0,0x1b93ad61):minimum,maximum=struct.unpack_from('<II',signedData,spos);spos+=8
   attrs,spos=lp(signedData,spos);trailing=signedData[spos:]
   certs=sequence(certData);attrRows=[]
   for attr in sequence(attrs):
    assert len(attr)>=4;aid=struct.unpack_from('<I',attr)[0];attrRows.append({'id':f'0x{aid:08x}','bytes':len(attr)-4,'sha256':sha(attr[4:])})
   signers.append({'certificateCount':len(certs),'certificateSHA256':[sha(cert)for cert in certs],
                   'signedDataSHA256':sha(signedData),'signedMinSDK':minimum,'signedMaxSDK':maximum,
                   'additionalAttributes':attrRows,'unparsedSignedDataTrailingBytes':len(trailing),
                   'trailingSHA256':sha(trailing),'proofOfRotationAttributePresent':any(a['id']=='0x3ba06f8c'for a in attrRows)})
  schemes.append({'id':f'0x{ident:08x}','scheme':'v2'if ident==0x7109871a else('v3'if ident==0xf05368c0 else'v3.1'),'signers':signers})
 assert cursor==len(block)-24
 return {'APKBytes':size,'EOCDOffset':size-tailSize+at,'centralDirectoryOffset':cd,'centralDirectoryBytes':cdSize,
         'signingBlockOffset':begin,'signingBlockBytes':len(block),'signingBlockSHA256':sha(block),'pairs':pairs,'schemes':schemes,
         'bytesReadForSigningMetadata':tailSize+24+len(block),'cryptographicPayloadVerificationPerformed':False}
def identity(path):
 with zipfile.ZipFile(path)as z:
  info=z.getinfo('AndroidManifest.xml');assert info.file_size<256*1024;raw=z.read(info);events=axml.inspect(raw)
  def attrs(tag):return {a['name']:a['value']for a in next(row['attributes']for row in events if row['tag']==tag)}
  manifest=attrs('manifest');sdk=attrs('uses-sdk');app=attrs('application')
  abis=sorted({n.split('/')[1]for n in z.namelist()if n.startswith('lib/')and n.endswith('.so')})
  native=[{'entry':i.filename,'bytes':i.file_size,'compressed':i.compress_type!=0}for i in z.infolist()if i.filename.startswith('lib/')and i.filename.endswith('.so')]
  splitHints={k:v for k,v in manifest.items()if'split'in k.lower()or'sharedUserId'in k}
 return {'path':path.relative_to(W).as_posix(),'bytes':path.stat().st_size,'manifestSHA256':sha(raw),
         'package':manifest['package'],'versionCode':manifest['versionCode'],'versionName':manifest['versionName'],
         'minSDK':sdk.get('minSdkVersion'),'targetSDK':sdk.get('targetSdkVersion'),'applicationClass':app.get('name'),
         'extractNativeLibs':app.get('extractNativeLibs'),'ABI':abis,'nativeEntries':native,'splitOrSharedUIDAttributes':splitHints,
         'signingMetadata':signing(path),'wholeAPKRehashed':False,'APKModified':False}
def main():
 qualification=W/'work/engine-late-20261208/validation/qualification/apk243-static-independent-qualification.json';q=json.loads(qualification.read_text('utf8'))
 historical=W/'work/unified-launch-20261206/client/public-proof/runtime-2.0.1.json';old=json.loads(historical.read_text('utf8'))
 profiles={}
 for name,filename in(('full','RUSSIA-RP-2.4.3.apk'),('compat','RUSSIA-RP-2.4.3-compat.apk'),('retained201','RUSSIA-RP-2.0.1.apk')):
  row=identity(W/'outputs'/filename)
  if name!='retained201':
   expected=q['profiles'][name];assert row['bytes']==expected['artifact']['bytes']and row['package']==expected['identity']['package']and row['versionCode']==97
   row['expectedFullAPKSHA256']=expected['artifact']['sha256'];row['existingOfficialSignatureReceipt']=pin(W/f'work/engine-late-20261208/validation/apk243-static/{name}.signature.txt')
   assert all(s['signers'][0]['certificateSHA256'][0]==expected['signature']['singleSignerSHA256']for s in row['signingMetadata']['schemes'])
  else:
   assert row['bytes']==135256905 and row['versionCode']==old['versionCode']==82 and row['versionName']==old['version']=='2.0.1'
   row['expectedFullAPKSHA256']=old['apkSHA256'];row['historicalRuntimeReceipt']=pin(historical)
  profiles[name]=row
 certs={s['signers'][0]['certificateSHA256'][0]for row in profiles.values()for s in row['signingMetadata']['schemes']}
 report={'schema':'rrp-apk-update-bounded-identity-proof-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'profiles':profiles,
         'presentedCertificateSHA256Set':sorted(certs),'samePresentedCertificateAcrossProfiles':len(certs)==1,
         'existingCurrentQualification':pin(qualification),'historical201Receipt':pin(historical),'AXMLReader':pin(Path(axml.__file__)),
         'limits':['Fresh bounded public certificate/signing-block and manifest/archive metadata only. No private key/keystore is read or printed.',
                   'No fresh whole APK digest or cryptographic payload signature verification. Existing full/compat official receipts retain their prior scope and exact expected whole hashes.',
                   'Presence of v3 is not proof of key rotation; extracted rotation attributes are reported, not cryptographically replayed. Trailing signed-data bytes are retained as a hash/count, not treated as an APK validity result.',
                   'No install/uninstall/ADB/phone/Android or Game execution; user prior package-installer error cause remains unknown.']}
 (OUT/'apk-identity-proof.json').write_text(json.dumps(report,indent=2,ensure_ascii=True)+'\n','utf8')
 print(json.dumps({'identities':{k:{v:r[v]for v in('package','versionCode','versionName','minSDK','targetSDK','ABI')}for k,r in profiles.items()},
                   'samePresentedCertificate':len(certs)==1,'certificateSHA256':sorted(certs)}))
if __name__=='__main__':main()
