"""Reconstruct the unsigned overlay from pinned public donors and reviewed DEX."""
import argparse,copy,hashlib,json,pathlib,re,struct,sys,zipfile
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'client/backend'))
from axml import patch_launcher
STAMP=(2026,12,6,0,0,0)
def fixed_info(name):
 info=zipfile.ZipInfo(name,STAMP);info.create_system=0;info.external_attr=0o600<<16;info.compress_type=zipfile.ZIP_STORED
 return info
def raw_copy(source,dest,entry):
 if entry.flag_bits&8:raise ValueError('Streaming ZIP unsupported')
 info=copy.copy(entry);source.fp.seek(entry.header_offset);header=source.fp.read(30)
 name,extra=struct.unpack_from('<HH',header,26);info.header_offset=dest.fp.tell();dest.fp.write(header)
 left=name+extra+entry.compress_size
 while left:
  b=source.fp.read(min(left,1024*1024))
  if not b:raise EOFError(entry.filename)
  dest.fp.write(b);left-=len(b)
 dest.start_dir=dest.fp.tell();dest.filelist.append(info);dest.NameToInfo[info.filename]=info;dest._didModify=True
def assemble(base,defaults,dex,assets,output,version='2.0.0',version_code=81):
 assets=pathlib.Path(assets);plan=json.loads((assets/'unified/source-plan.json').read_text('utf-8'));extra={}
 for name in ('source-plan.json','target-manifest.json'):extra['assets/unified/'+name]=(assets/'unified'/name).read_bytes()
 # Launcher-only artwork is separate from the hash-pinned game cache recipe.
 ui=assets/'unified/ui'
 if ui.is_dir():
  for path in sorted(ui.rglob('*')):
   if path.is_file():
    if path.is_symlink():raise ValueError('UI asset cannot be a symbolic link')
    extra['assets/'+path.relative_to(assets).as_posix()]=path.read_bytes()
 def recipe(x,arc):
  if isinstance(x,dict):
   if x.get('source')=='legacy_defaults':
    b=arc.read(x['member'])
    if len(b)!=x['size'] or hashlib.sha256(b).hexdigest()!=x['sha256']:raise ValueError('Pinned defaults mismatch')
    extra['assets/'+x['androidAsset']]=b
   for value in x.values():recipe(value,arc)
  elif isinstance(x,list):
   for value in x:recipe(value,arc)
 if hashlib.sha256(pathlib.Path(base).read_bytes()).hexdigest()!=plan['sources']['apk']['sha256']:raise ValueError('Base APK hash')
 if hashlib.sha256(pathlib.Path(defaults).read_bytes()).hexdigest()!=plan['sources']['legacy_defaults']['sha256']:raise ValueError('Defaults hash')
 with zipfile.ZipFile(defaults) as z:recipe(plan['files'],z)
 with zipfile.ZipFile(base) as z,zipfile.ZipFile(output,'w',allowZip64=False) as out:
  numbers=[int(m.group(1) or 1) for n in z.namelist() if (m:=re.fullmatch(r'classes(\d*)\.dex',n))]
  name='classes'+str(max(numbers)+1)+'.dex'
  for e in z.infolist():
   if re.fullmatch(r'META-INF/(MANIFEST\.MF|[^/]+\.(RSA|DSA|EC|SF))',e.filename,re.I):continue
   if e.filename=='AndroidManifest.xml':
    info=copy.copy(e);info.compress_type=zipfile.ZIP_STORED
    out.writestr(info,patch_launcher(z.read(e.filename),version_name=version,version_code=version_code))
   else:raw_copy(z,out,e)
  out.writestr(fixed_info(name),pathlib.Path(dex).read_bytes())
  for name,b in sorted(extra.items()):
   if name in z.namelist():
    if z.read(name)!=b:raise ValueError('Asset collision')
   else:out.writestr(fixed_info(name),b)
 return [name for name in extra]
if __name__=='__main__':
 p=argparse.ArgumentParser();
 for name in ['base','defaults','dex','assets','output']:p.add_argument('--'+name,required=True,type=pathlib.Path)
 p.add_argument('--version',default='2.0.0');p.add_argument('--version-code',type=int,default=81)
 a=p.parse_args();assemble(a.base,a.defaults,a.dex,a.assets,a.output,a.version,a.version_code)
