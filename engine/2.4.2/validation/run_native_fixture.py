"""Run pinned source-owned Android ELF only on our isolated emulator.

Optional .rgba files are losslessly exported to PNG; no visual filtering or
creative image editing is performed. The original byte hashes remain evidence.
"""
import argparse,hashlib,json,math,pathlib,re,struct,subprocess,zlib,uuid
import setup_owned as owned
ROOT=pathlib.Path(__file__).resolve().parent;PROJECT=ROOT.parent
def sha(b):return hashlib.sha256(b).hexdigest()
def command(*args,check=True,timeout=60):
    r=owned.adb(*map(str,args),timeout=timeout)
    if check and r.returncode:raise RuntimeError('Owned fixture ADB command failed')
    return r
def png_rgba(raw,width,height,lower_left=True):
    assert 0<width<=4096 and 0<height<=4096 and len(raw)==width*height*4
    rows=[]
    for y in range(height):
        at=(height-1-y if lower_left else y)*width*4;rows.append(b'\0'+raw[at:at+width*4])
    def chunk(name,data):return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(rows),9))+chunk(b'IEND',b'')
def finite(x):
    if isinstance(x,float):return math.isfinite(x)
    if isinstance(x,dict):return all(finite(v) for v in x.values())
    if isinstance(x,list):return all(finite(v) for v in x)
    return True
def main():
    a=argparse.ArgumentParser();a.add_argument('--binary',type=pathlib.Path,required=True);a.add_argument('--sha256',required=True);a.add_argument('--suite',required=True);a.add_argument('--gles',type=int,choices=[2,3],required=True);a.add_argument('--dataset-file',type=pathlib.Path);a.add_argument('--dataset-sha256');a.add_argument('--args',nargs=argparse.REMAINDER,default=[]);v=a.parse_args()
    assert re.fullmatch(r'[A-Za-z0-9_-]{1,48}',v.suite);assert re.fullmatch(r'[0-9a-f]{64}',v.sha256)
    binary=v.binary.resolve();assert (binary.is_relative_to(PROJECT.resolve()) or binary.is_relative_to((PROJECT.parents[1]/'work/render-upgrade-20261207').resolve())) and binary.is_file()
    raw=binary.read_bytes();assert sha(raw)==v.sha256 and raw[:5]==b'\x7fELF\x02' and struct.unpack_from('<H',raw,18)[0]==62
    owned.verify_owned();nonce=uuid.uuid4().hex[:8];name='rrp-render-upgrade-'+v.suite+'-'+v.sha256[:12]+'-'+nonce;remote='/data/local/tmp/'+name;out=ROOT/'results'/('fx-'+v.suite[:20]+'-'+v.sha256[:8]+'-'+nonce+'-es'+str(v.gles));out.mkdir(parents=True,exist_ok=False)
    command('push',binary,remote);command('shell','chmod','700',remote)
    dataset=None;remoteAssets=remote+'-assets'
    if v.dataset_file:
        datafile=v.dataset_file.resolve();assert datafile.is_relative_to(PROJECT.resolve()) and re.fullmatch(r'[A-Za-z0-9_.-]+',datafile.name)
        assert v.dataset_sha256 and re.fullmatch(r'[0-9a-f]{64}',v.dataset_sha256) and sha(datafile.read_bytes())==v.dataset_sha256
        command('shell','mkdir',remoteAssets);command('push',datafile,remoteAssets+'/'+datafile.name)
        uploaded=command('shell','sha256sum',remoteAssets+'/'+datafile.name).stdout.decode().split()[0];assert uploaded==v.dataset_sha256
        dataset={'file':str(datafile),'sha256':v.dataset_sha256,'uploadedSHA256':uploaded,'bytes':datafile.stat().st_size}
    else:assert v.dataset_sha256 is None
    # Exact caller-provided fixture arguments may use {out} for the one owned
    # output prefix. They never contain shell concatenation or user input.
    assert all(not re.search(r'[;&|`$\r\n]',x) for x in v.args)
    args=[x.replace('{out}',remote).replace('{assets}',remoteAssets) for x in v.args]
    r=command('shell',remote,*args,check=False);(out/'stdout.txt').write_bytes(r.stdout);(out/'stderr.txt').write_bytes(r.stderr)
    obj=None
    for line in r.stdout.decode('utf8','replace').splitlines():
        if line.startswith('{'):
            try:obj=json.loads(line,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('Non-finite JSON')))
            except json.JSONDecodeError:pass
    assert obj is not None,'No fixture JSON result';assert finite(obj)
    major=re.match(r'^OpenGL ES(?:-CM)?\s+(\d+)',str(obj.get('actualGLVersion',obj.get('glVersion',''))))
    assert major and int(major[1])==v.gles,'Actual GLES branch differs or missing'
    checks=obj.get('checks',obj.get('assertions'))
    assert type(checks) is int and checks>0,'Missing positive assertion count'
    images={}
    for row in obj.get('images',[]):
        leaf=row['file']
        absolute_file=leaf if leaf.startswith(remote+'-') else None
        if absolute_file:leaf=leaf[len(remote)+1:]
        assert re.fullmatch(r'[A-Za-z0-9_.-]+\.rgba',leaf)
        # A fixture must explicitly report its own absolute output file; no
        # arbitrary Android paths are read from fixture output.
        remote_image=row.get('path',absolute_file or remote+'-'+leaf);assert remote_image.startswith(remote+'-') and '/' not in remote_image[len(remote)+1:]
        q=command('exec-out','cat',remote_image);data=q.stdout;assert len(data)==row['width']*row['height']*4
        (out/leaf).write_bytes(data);png=png_rgba(data,row['width'],row['height'],row.get('lowerLeftOrigin',True));(out/(leaf+'.png')).write_bytes(png)
        images[leaf]={'rawSHA256':sha(data),'PNG_SHA256':sha(png),'losslessExport':True}
    if v.dataset_file:assert sha(v.dataset_file.resolve().read_bytes())==v.dataset_sha256
    report={'schema':'rrp-native-specialized-fixture-host-v1','hostReportPath':str(out/'report.json'),'suite':v.suite,'requestedGLES':v.gles,'binarySHA256':v.sha256,'dataset':dataset,'exitCode':r.returncode,'fixture':obj,'finiteJSON':True,'images':images,'serial':owned.SERIAL,'adbPort':5062,'userDevicesTouched':False,'physicalPhoneOrGameFrameTested':False}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
    if r.returncode or obj.get('passed') is not True:raise SystemExit(2)
if __name__=='__main__':main()
