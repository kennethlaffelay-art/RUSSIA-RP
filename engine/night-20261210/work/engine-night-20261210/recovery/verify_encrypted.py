"""Authenticate a new night checkpoint and every ZIP member, no extraction."""
from pathlib import Path,PurePosixPath
import argparse,hashlib,io,json,struct,zipfile
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
R=Path(__file__).resolve().parent.parent
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('cipher',type=Path);a=ap.parse_args();p=a.cipher.resolve();assert p.is_relative_to((R/'backup').resolve())and not p.is_symlink()and p.name.endswith('.zip.enc')and 76<p.stat().st_size<=128*1024**2
 raw=p.read_bytes();receipt_path=Path(str(p)+'.json');r=json.loads(receipt_path.read_bytes());assert len(raw)==r['bytes']and sha(raw)==r['sha256']and raw[:8]==b'RRPBK01\0'
 key=(Path.home()/'.codex/private/russia-rp-unified/renderer-source-aes256.key').read_bytes();assert len(key)==32;plain=AESGCM(key).decrypt(raw[8:20],raw[60:],raw[:60]);assert len(plain)==struct.unpack_from('<Q',raw,20)[0]and sha(plain)==raw[28:60].hex()==r['plaintextSHA256']
 with zipfile.ZipFile(io.BytesIO(plain))as z:
  assert 1<len(z.infolist())<=4096 and len({n.casefold()for n in z.namelist()})==len(z.namelist())and sum(i.file_size for i in z.infolist())<=128*1024**2 and z.testzip()is None
  m=json.loads(z.read('NIGHT-CHECKPOINT.json'));assert m['secretCanaryPassed']and not m['privateKeysIncluded'];names={'NIGHT-CHECKPOINT.json'}
  for row in m['members']:
   n=row['path'];rel=PurePosixPath(n);assert rel.as_posix()==n and not rel.is_absolute()and all(x not in('','.','..')for x in rel.parts)and not any(x in n for x in('\\',':','\0'))and n.startswith('work/')
   b=z.read(n);assert len(b)==row['bytes']and sha(b)==row['sha256']and key not in b;names.add(n)
  assert set(z.namelist())==names
 r.update(independentDecryptionVerified=True,independentVerifier='Separate Python cryptography AESGCM plus ZIP CRC and all member SHA256; no extraction',plaintextBytes=len(plain),allMemberHashesVerified=True,memberCount=len(names),privateKeyIncluded=False,verificationSourceSHA256=sha(Path(__file__).read_bytes()))
 receipt_path.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({k:v for k,v in r.items()if k!='file'}))
if __name__=='__main__':main()
