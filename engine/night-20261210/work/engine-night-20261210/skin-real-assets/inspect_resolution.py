"""Bounded cache-name and IMG directory audit; never asserts live TXD resolution."""
from pathlib import Path
import hashlib,importlib.util,json,struct
R=Path(__file__).resolve().parent;W=R.parents[2];CACHE=W/'work/unified-launch-20261206/cache/materialized-g20-r2'
s=importlib.util.spec_from_file_location('rrp_texture_names',R/'prepare_textures.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
names={'miltjsgirl_body','new_texture_petro9','copgrl1'};matches=[];banks=[]
for path in sorted((CACHE/'texdb').glob('*/*.txt')):
 data=path.read_bytes();assert len(data)<4*1024**2
 rows=m.m.metadata(path);banks.append({'path':path.relative_to(W).as_posix(),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'rows':len(rows)})
 for i,row in enumerate(rows):
  if row['name'].casefold()in names:matches.append({'bank':path.parent.name,'row':i,'metadata':row})
imgrows=[];selected=[]
paths=list((CACHE/'texdb').glob('*.img'))+list((CACHE/'loader/img').glob('*.img'))
targets={'stylemilkl.txd','stylegirl_kl.txd','miltjsgirl_body.txd','copgrl1.txd','petrovich_man_model.txd'}
for path in sorted(paths):
 with path.open('rb')as f:
  header=f.read(8);magic,n=struct.unpack('<4sI',header);assert magic==b'VER2'and n<=100000;directory=f.read(n*32);assert len(directory)==n*32
 imgrows.append({'path':path.relative_to(W).as_posix(),'fileBytes':path.stat().st_size,'entryCount':n,'directorySHA256':hashlib.sha256(header+directory).hexdigest(),'wholeBankRead':False})
 for off,stream,archive,name in struct.iter_unpack('<IHH24s',directory):
  name=name.split(b'\0',1)[0].decode('ascii','replace')
  if name.casefold()in targets:selected.append({'path':path.relative_to(W).as_posix(),'entry':name,'offset':off*2048,'allocatedBytes':(stream or archive)*2048})
out={'schema':'rrp246-skin-texture-static-cache-name-resolution-v1','TEXDBMetadata':banks,'requestedNames':sorted(names),'metadataMatches':matches,'IMGDirectories':imgrows,'matchingNamedTXDEntries':selected,'actualRuntimeResolverExecuted':False,'cacheChanged':False,'limits':['Static cache-name/directory audit only. Native TXD association, streaming remaps and runtime lookup precedence are not proven.','No fallback texture is installed, no model UV/material name is guessed or rewritten.']}
p=R/'texture-resolution-audit.json';assert not p.exists();p.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'metadataBanks':len(banks),'matches':matches,'IMGDirectories':len(imgrows),'namedTXDs':selected,'reportSHA256':hashlib.sha256(p.read_bytes()).hexdigest()}))
