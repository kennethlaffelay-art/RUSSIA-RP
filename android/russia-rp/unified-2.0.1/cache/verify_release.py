"""Reconstruct hashes from raw/DEFLATE release assets without writing decoded files."""
import hashlib,json,pathlib,re,sys,zlib
def verify(root):
 root=pathlib.Path(root).resolve();m=json.loads((root/'manifest.json').read_text('utf8'));assets={};assertions=0
 for x in m['assets']:
  if not re.fullmatch(r'cache-[0-9a-f]{64}\.bin',x['name']) or x['name'] in assets or not 0<x['size']<=512*1024*1024:raise ValueError('Unsafe asset declaration')
  assets[x['name']]=x
 for a in assets.values():
  p=root/a['name'];h=hashlib.sha256()
  if p.is_symlink() or p.stat().st_size!=a['size']:raise ValueError('Changed whole asset length')
  with p.open('rb') as src:
   for b in iter(lambda:src.read(1024*1024),b''):h.update(b)
  if h.hexdigest()!=a['sha256']:raise ValueError('Whole bundle SHA mismatch')
  assertions+=1
 seen=set();total=0
 for f in m['files']:
  path=f['path'];parts=path.split('/')
  if not path or '\\' in path or ':' in path or any(x in ('','.','..') for x in parts) or path.lower() in seen:raise ValueError('Unsafe/duplicate target path')
  seen.add(path.lower());h=hashlib.sha256();offset=0
  for s in f['segments']:
   if s['fileOffset']!=offset or s['asset'] not in assets:raise ValueError('Noncontiguous segments')
   a=assets[s['asset']];p=root/a['name'];n=s.get('decodedSize',s['size']);encoded=hashlib.sha256();decoded=hashlib.sha256();done=0
   if not isinstance(n,int) or not 0<n<=512*1024*1024 or not isinstance(s['assetOffset'],int) or s['assetOffset']<0 or s['size']>a['size']-s['assetOffset']:raise ValueError('Asset range outside bundle')
   mode=s.get('encoding','raw');decoder=zlib.decompressobj(-15) if mode=='deflate' else None
   if mode not in ('raw','deflate'):raise ValueError('Unsupported encoding')
   def accept(block):
    nonlocal done
    done+=len(block)
    if done>n:raise ValueError('Decoded asset exceeds declared size')
    h.update(block);decoded.update(block)
   with p.open('rb') as src:
    src.seek(s['assetOffset']);remaining=s['size']
    while remaining:
     b=src.read(min(1024*1024,remaining))
     if not b:raise ValueError('Truncated bundle range')
     remaining-=len(b)
     encoded.update(b)
     if decoder:
      pending=b
      while pending:
       block=decoder.decompress(pending,1024*1024);accept(block);pending=decoder.unconsumed_tail
     else:accept(b)
   if decoder and (not decoder.eof or decoder.unused_data or decoder.unconsumed_tail):raise ValueError('Incomplete/trailing compressed stream')
   if done!=n or encoded.hexdigest()!=s['sha256'] or decoded.hexdigest()!=s.get('decodedSHA256',decoded.hexdigest()):raise ValueError('Encoded/decoded SHA mismatch')
   offset+=done;assertions+=1
  if offset!=f['size'] or h.hexdigest()!=f['sha256']:raise ValueError('Final reconstructed file hash mismatch: '+path)
  assertions+=1;total+=offset
 report={'pass':True,'files':len(m['files']),'logicalBytes':total,'downloadBytes':sum(x['size'] for x in assets.values()),'assets':len(assets),'assertions':assertions,'runtimeOrPhoneTested':False}
 (root/'verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');return report
if __name__=='__main__':print(json.dumps(verify(sys.argv[1])))
