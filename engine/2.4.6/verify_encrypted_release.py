"""Independent Python AES-GCM and member-hash verification; never extracts files."""
from pathlib import Path,PurePosixPath
import argparse,hashlib,io,json,struct,zipfile
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

import os
def fs(p):
 text=str(p.absolute())
 if os.name!='nt'or text.startswith('\\\\?\\'):return p
 return type(p)('\\\\?\\UNC\\'+text[2:]if text.startswith('\\\\')else'\\\\?\\'+text)
R=fs(Path(__file__).resolve().parent)

def sha(b):return hashlib.sha256(b).hexdigest()

def main():
 ap=argparse.ArgumentParser();ap.add_argument('cipher',type=Path);args=ap.parse_args()
 p=fs(args.cipher.resolve());assert p.is_relative_to((R/'backup').resolve()) and p.name.endswith('.zip.enc') and not p.is_symlink()
 b=p.read_bytes();assert 76<len(b)<512*1024**2 and b[:8]==b'RRPBK01\0'
 receipt=json.loads(Path(str(p)+'.json').read_text('utf8'));assert len(b)==receipt['bytes'] and sha(b)==receipt['sha256']
 key=(Path.home()/'.codex/private/russia-rp-unified/renderer-source-aes256.key').read_bytes();assert len(key)==32
 plain=AESGCM(key).decrypt(b[8:20],b[60:],b[:60]);assert len(plain)==struct.unpack_from('<Q',b,20)[0] and sha(plain)==b[28:60].hex()==receipt['plaintextSHA256']
 with zipfile.ZipFile(io.BytesIO(plain)) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
  m=json.loads(z.read('RECOVERY-MANIFEST.json'));assert m['noSigningKeyOrMasterAESKeyIncluded'] and m['secretCanaryPassed'] and m['gameBridgeInstalled'] is False
  names={'RECOVERY-MANIFEST.json'}
  for row in m['members']:
   rel=row['path'];assert isinstance(rel,str) and 0<len(rel)<=1024
   member=PurePosixPath(rel)
   assert not member.is_absolute() and '\\' not in rel and ':' not in rel and '\0' not in rel
   assert member.as_posix()==rel and all(part not in ('','.','..') for part in member.parts)
   n='work/engine-skin-20261210/'+rel
   raw=z.read(n);assert len(raw)==row['bytes'] and sha(raw)==row['sha256'];names.add(n)
  assert names==set(z.namelist())
 receipt.update(independentDecryptionVerified=True,independentVerifier='Python cryptography AESGCM + ZIP CRC + every member SHA256; no extraction',plaintextBytes=len(plain),allMemberHashesVerified=True,memberCount=len(names),profileAPKSHA256={k:v['sha256'] for k,v in m['candidateAPKs'].items()},privateKeyIncluded=False)
 Path(str(p)+'.json').write_text(json.dumps(receipt,indent=2)+'\n')
 print(json.dumps({k:v for k,v in receipt.items() if k!='file'}),flush=True)
if __name__=='__main__':main()
