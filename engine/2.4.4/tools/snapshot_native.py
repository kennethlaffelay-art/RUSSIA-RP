"""Preserve a complete compiled-input snapshot before changing the next candidate."""
from pathlib import Path
import argparse,hashlib,json,re
R=Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--label',required=True);ap.add_argument('--report-sha256',required=True);a=ap.parse_args()
 assert re.fullmatch('[A-Za-z0-9_-]{1,64}',a.label)and re.fullmatch('[0-9a-f]{64}',a.report_sha256)
 raw=(R/'build/scene-build-report.json').read_bytes();assert sha(raw)==a.report_sha256;d=json.loads(raw);files={}
 for name,pin in d['sourceSHA256'].items():
  p=(R/name).resolve();assert p.is_relative_to(R.resolve())and not p.is_symlink();b=p.read_bytes();assert sha(b)==pin;files[name]=b
 for row in d['artifacts'].values():
  p=(R/row['file']).resolve();assert p.is_relative_to(R.resolve());b=p.read_bytes();assert sha(b)==row['sha256']and len(b)==row['bytes'];files[row['file']]=b
 files['build/scene-build-report.json']=raw;files['toolchain/ndk.json']=(R/'toolchain/ndk.json').read_bytes()
 dest=R/'build/native-history'/a.label;assert dest.resolve().is_relative_to((R/'build/native-history').resolve())and not dest.exists();dest.mkdir(parents=True)
 for name,b in files.items():
  p=dest/name;p.parent.mkdir(parents=True,exist_ok=True)
  with p.open('xb')as f:f.write(b)
 report={'schema':'rrp-native-input-snapshot-v1','nativeReportSHA256':a.report_sha256,'originalFilesChanged':False,'files':{n:{'sha256':sha(b),'bytes':len(b)}for n,b in sorted(files.items())}}
 (dest/'snapshot.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'snapshotRoot':str(dest),'files':len(files),'nativeReportSHA256':a.report_sha256}))
if __name__=='__main__':main()
