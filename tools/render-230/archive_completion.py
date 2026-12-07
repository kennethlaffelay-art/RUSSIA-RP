from pathlib import Path
import datetime,hashlib,json,subprocess,zipfile
R=Path(__file__).resolve().parent;W=R.parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(v,why):
 if not v:raise ValueError(why)
def main():
 names=['verify_publication_MERGED.py','verify_published_downloads.py','published-release-assets.json','published-download-verification.json','publication-MERGED-push.json','publication-MERGED-local-verification.json','integration-MERGED-jni-compatibility.json','publication-MERGED-independent-review.json','publication-MERGED-validator-qa.json','validation/merged-final-verification.json','backup/standalone-recovery-MERGED-verification.json']
 names+=['runtime-diagnostics/'+n for n in ('diagnose_runtime_stats.py','RUNTIME-DIAGNOSTICS.txt','smoke-report.json','independent-review.json','test_diagnostics.py')]
 require(json.loads((R/'published-download-verification.json').read_text('utf8'))['status']=='passed','Public downloads not passed')
 require(json.loads((R/'runtime-diagnostics/independent-review.json').read_text('utf8'))['status']=='passed','Diagnostics review not passed')
 plain=R/'backup/engine-release-230-completion.zip';cipher=Path(str(plain)+'.enc');require(not plain.exists()and not cipher.exists(),'Completion archive already exists')
 rows=[]
 for name in names:
  p=R/name;require(p.is_file()and not p.is_symlink()and p.stat().st_size<1048576,'Unsafe completion member');rows.append({'name':name,'sha256':sha(p),'bytes':p.stat().st_size})
 with zipfile.ZipFile(plain,'x',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  for row in rows:
   p=R/row['name'];require(sha(p)==row['sha256'],'Completion input raced');z.writestr(row['name'],p.read_bytes())
  z.writestr('MANIFEST.json',json.dumps({'mainSourceCipherSHA256':'8db7dbf25992cd53cff75a27ff787a37b9735f0b9d0e1ca8421a4e9065c15511','mainSourceCipherBytes':3567786,'files':rows},indent=2))
 with zipfile.ZipFile(plain)as z:require(z.testzip()is None,'Completion ZIP CRC differs')
 for row in rows:require(sha(R/row['name'])==row['sha256'],'Completion source raced')
 node=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe';helper=W/'work/scene-upgrade-20261206/encrypt_source_backup.cjs'
 require(sha(helper)=='43e7eae4b89662efa236915d7a5a151b6ab0d4483ee5840b821151d3bd7b6910','Encryption helper changed')
 p=subprocess.run([str(node),str(helper),str(plain),str(cipher)],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);require(p.returncode==0,'Completion encryption failed')
 enc=json.loads(Path(str(cipher)+'.json').read_text('utf8'));require(enc['roundTripVerified']and enc['sha256']==sha(cipher)and enc['plaintextSHA256']==sha(plain),'Completion authenticated roundtrip differs')
 report={'status':'passed','file':str(cipher),'bytes':cipher.stat().st_size,'sha256':sha(cipher),'plaintextSHA256':sha(plain),'roundTripVerified':True,'keyUploaded':False,'files':len(rows),'mainSourceCipherSHA256':'8db7dbf25992cd53cff75a27ff787a37b9735f0b9d0e1ca8421a4e9065c15511','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat()}
 (R/'backup/engine-release-230-completion-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
