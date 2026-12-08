"""Copy reviewed lab sources into the new isolated task; never edits ancestors."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[2];OLD=W/'work/render-upgrade-20261207/validation'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 audit=json.loads((R/'initial-audit.json').read_text('utf8'));lineage={}
 def write(name,s,ancestor):
  p=R/name;assert not p.exists(),str(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf8',newline='\n');lineage[name]={'ancestor':str(ancestor.relative_to(W)),'ancestorSHA256':sha(ancestor),'newSHA256':sha(p)}
 for name in audit['sourceAncestor']:
  if name=='setup_owned.py':continue
  src=OLD/name;assert sha(src)==audit['sourceAncestor'][name]
  s=src.read_text('utf8').replace('com.russiarp.renderupgradelab','com.russiarp.engineupgradelab').replace('render-upgrade-20261207-validation','engine-upgrade-20261208-validation')
  target=name.replace('/renderupgradelab/','/engineupgradelab/')
  if name=='AndroidManifest.xml':s=s.replace('0.2.0','0.3.0').replace('RUSSIA GPU Validation','RUSSIA Engine GPU Validation')
  if name=='build_lab.py':s=s.replace('(2026,12,7,0,0,0)','(2026,12,8,0,0,0)')
  if name=='run_lab.py':
   s=s.replace('import argparse,hashlib,json,pathlib,re,subprocess,time','import argparse,hashlib,json,pathlib,re,subprocess,time,uuid')
   s=s.replace("runLabel=v.label+('-control' if v.control else '')","runLabel=v.label+('-control' if v.control else '')+'-'+uuid.uuid4().hex[:8]")
   s=s.replace('out.mkdir(parents=True,exist_ok=True)','out.mkdir(parents=True,exist_ok=False)')
   s=s.replace("'files/'+remote,check=False)\n    r=command('shell','am'","'files/'+remote)\n    r=command('shell','am'")
   s=s.replace("AVD5596/ADB5050","AVD5610/ADB5062")
   s=s.replace("    major=re.match(","    assert report.get('passed') is True and report.get('failures')==0,'Lab reported failures'\n    assert isinstance(report.get('checks'),list) and report['checks'] and all(x.get('passed') is True for x in report['checks']),'Missing/failed assertion evidence'\n    major=re.match(")
  if name=='run_native_fixture.py':
   s=s.replace('import argparse,hashlib,json,math,pathlib,re,struct,subprocess,zlib','import argparse,hashlib,json,math,pathlib,re,struct,subprocess,zlib,uuid')
   s=s.replace("assert binary.is_relative_to(PROJECT.resolve()) and binary.is_file()","assert (binary.is_relative_to(PROJECT.resolve()) or binary.is_relative_to((PROJECT.parents[1]/'work/render-upgrade-20261207').resolve())) and binary.is_file()")
   s=s.replace("v.sha256[:12];remote=","v.sha256[:12]+'-'+uuid.uuid4().hex[:8];remote=")
   s=s.replace("out=ROOT/'results'/(v.suite+'-gles'+str(v.gles));out.mkdir(parents=True,exist_ok=True)","out=ROOT/'results'/(name+'-gles'+str(v.gles));out.mkdir(parents=True,exist_ok=False)")
   s=s.replace("assert obj is not None,'No fixture JSON result';assert finite(obj)","assert obj is not None,'No fixture JSON result';assert finite(obj)\n    major=re.match(r'^OpenGL ES(?:-CM)?\\s+(\\d+)',str(obj.get('actualGLVersion','')))\n    assert major and int(major[1])==v.gles,'Actual GLES branch differs or missing'\n    checks=obj.get('checks',obj.get('assertions'))\n    assert type(checks) is int and checks>0,'Missing positive assertion count'")
   s=s.replace("'adbPort':5050","'adbPort':5062")
  write(target,s,src)
 (R/'source-lineage.json').write_text(json.dumps({'schema':'rrp-engine20261208-lab-lineage-v1','files':lineage,'ancestorsUnmodified':all(sha(OLD/n)==h for n,h in audit['sourceAncestor'].items())},indent=2)+'\n')
 print(json.dumps({'copiedFiles':len(lineage),'oldFilesChanged':False}))
if __name__=='__main__':main()
