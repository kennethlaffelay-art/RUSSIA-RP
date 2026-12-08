"""Run exact asset-owned texture fixtures on verified isolated Android GLES."""
import argparse,pathlib,json,hashlib,uuid,re,math
import setup_owned as owned
from run_native_fixture import png_rgba,finite
V=pathlib.Path(__file__).resolve().parent;A=V.parent/'assets/gpu-fixture'
def sha(b):return hashlib.sha256(b).hexdigest()
def adb(*args,check=True,timeout=60):
 r=owned.adb(*map(str,args),timeout=timeout)
 if check:assert r.returncode==0,(r.stdout+r.stderr).decode('utf8','replace')[:500]
 return r
def main():
 p=argparse.ArgumentParser();p.add_argument('--gles',type=int,choices=[2,3],required=True);p.add_argument('--decoded',action='store_true');p.add_argument('--fixtures-version',choices=['initial','final-v2'],default='initial');v=p.parse_args();owned.verify_owned()
 F=A if v.fixtures_version=='initial' else A/'final-v2'
 manifest=F/'manifest.json';assert sha(manifest.read_bytes())==('75b70ac3516614bfbfb37ac23bc6cb8072f13775fdc5ae0e7ee8536ca150574e'if v.fixtures_version=='initial'else'f6211a86784d5c28e72ce6c6f997c91b6569ed3570cdeb4ec0ca955fc071e3e2')
 m=json.loads(manifest.read_bytes());exe=A/('texture-decoded-content-x86_64' if v.decoded else 'texture-fixture-x86_64');assert sha(exe.read_bytes())==('b2e35f429c1613d4e76f995069a75bca7b3415785b4bf203870f23a3fd148b5e'if v.decoded else'69f125be853109df9a324df117755c333abe5d034ebe25fd832034e4d4371e73')
 inputs=[exe]
 for row in m['allFixtures']:
  f=F/pathlib.Path(row['file']['path']).name;assert f.is_file()and sha(f.read_bytes())==row['file']['sha256'];inputs.append(f)
 assert len(inputs)==7
 name='rrp-engine-texture-'+v.fixtures_version+'-'+('decoded-'if v.decoded else'')+uuid.uuid4().hex;remote='/data/local/tmp/'+name;out=V/'results'/(name+'-gles'+str(v.gles));out.mkdir(parents=True,exist_ok=False)
 adb('shell','mkdir',remote)
 for f in inputs:
  adb('push',f,remote+'/'+f.name)
  r=adb('shell','sha256sum',remote+'/'+f.name);assert r.stdout.decode().split()[0]==sha(f.read_bytes())
 adb('shell','chmod','700',remote+'/'+exe.name)
 r=adb('shell',remote+'/'+exe.name,'--gles',v.gles,'--fixtures',remote,'--out',remote+'/result',check=False)
 (out/'stdout.txt').write_bytes(r.stdout);(out/'stderr.txt').write_bytes(r.stderr)
 obj=json.loads(r.stdout,parse_constant=lambda x:(_ for _ in()).throw(ValueError(x)));assert finite(obj)
 actual=re.match(r'^OpenGL ES\s+(\d+)',obj.get('actualGLVersion',''));assert actual and int(actual[1])==v.gles
 executed=0;sampled=0;images={}
 for row in obj['fixtures']:
  if row['supported']:
   executed+=1;assert row['mips'] and row['uploadErrors'];sampled+=len(row['mips'])
   for mip in row['mips']:
    for image in mip['images']:
     path=image['path'];assert path.startswith(remote+'/result-')and'/'not in path[len(remote)+1:]
     leaf=path[len(remote)+1:];assert re.fullmatch(r'[A-Za-z0-9_.-]+',leaf)
     raw=adb('exec-out','cat',path).stdout;(out/leaf).write_bytes(raw)
     item={'sha256':sha(raw),'bytes':len(raw)}
     if leaf.endswith('.rgba'):
      assert image['channels']==4;png=png_rgba(raw,image['width'],image['height'],image['lowerLeftOrigin']);(out/(leaf+'.png')).write_bytes(png);item['PNG_SHA256']=sha(png)
     images[leaf]=item
  else:assert row['passed'] is None and row['reason']
 assert executed==obj['executedFixtures'] and executed>=2 and sampled>0
 assert any(x['name']=='actual-RGB565'and x['supported']for x in obj['fixtures'])
 report={'schema':'rrp-texture-fixture-independent-host-v1','requestedGLES':v.gles,'actualBranchMatched':True,'binarySHA256':sha(exe.read_bytes()),'manifestSHA256':sha(manifest.read_bytes()),'inputSHA256':{f.name:sha(f.read_bytes())for f in inputs},'fixture':obj,'executedFixtureCount':executed,'sampledMipCount':sampled,'images':images,'exitCode':r.returncode,'serial':owned.SERIAL,'adbPort':5062,'physicalARMGameTested':False,'userDevicesTouched':False}
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({'report':str(out/'report.json'),'passed':obj['passed'],'exitCode':r.returncode,'executedFixtures':executed,'sampledMips':sampled,'allFormatsSupported':obj.get('allFormatsSupported'),'decodedContentSampling':obj.get('decodedContentSampling',False),'nativeCompressedDriverProof':obj.get('nativeCompressedDriverProof'),'actualGLVersion':obj['actualGLVersion'],'GLRenderer':obj['GLRenderer'],'fixtureResults':[{k:x[k]for k in('name','supported','passed')}for x in obj['fixtures']]}))
 assert r.returncode==0 and obj['passed']is True
 for row in obj['fixtures']:
  if row['supported']:assert row['passed']is True and all(x['passed']is True and x['glError']==0 for x in row['mips'])and all(x==0 for x in row['uploadErrors'])
if __name__=='__main__':main()
