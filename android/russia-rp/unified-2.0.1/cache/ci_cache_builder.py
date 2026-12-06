"""Portable GitHub Actions entry point; all four sources are public and pinned."""
import argparse,json,os,pathlib,runpy,shutil,sys
HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from download_pinned import download
def main():
 p=argparse.ArgumentParser();p.add_argument('--workspace',required=True,type=pathlib.Path);p.add_argument('--tag',default='rrp-cache-g20-r2');p.add_argument('--repository',default='kennethlaffelay-art/RUSSIA-RP');p.add_argument('--no-pack',action='store_true');p.add_argument('--raw',action='store_true');a=p.parse_args()
 work=a.workspace.resolve();work.mkdir(parents=True,exist_ok=True);plan=json.loads((HERE/'source-plan.json').read_text('utf8'))
 for key in ['stock','apk','legacy_defaults','channel20']:
  s=plan['sources'][key];size=s.get('size',s.get('bytes'));name=('Weik-' if key=='stock' else key+'-')+s['sha256']+('.apk' if key=='apk' else '.zip')
  local=download(s['url'],size,s['sha256'],name,work/'downloads')
  if key in ['apk','legacy_defaults']:s['localPath']=str(local)
 (work/'source-plan.json').write_text(json.dumps(plan,indent=2)+'\n',encoding='utf8');shutil.copyfile(HERE/'target-manifest.json',work/'target-manifest.json')
 os.environ['RRP_CACHE_HOME']=str(work);os.environ['RRP_WORKSPACE']=str(work)
 runpy.run_path(str(HERE/'materialize.py'),run_name='rrp_materialize')
 if not a.no_pack:
  from cache_tool import pack
  pack(work/'materialized-g20',work/'release-chunks',HERE/'target-manifest.json',repo=a.repository,tag=a.tag,compress=not a.raw)
  from bundle_release import bundle
  report=bundle(work/'release-chunks',work/'release')
  from verify_release import verify
  verify(work/'release')
  print(json.dumps({'release':str(work/'release'),'assets':len(report['assets']),'downloadBytes':sum(x['size'] for x in report['assets']),'logicalBytes':sum(x['size'] for x in report['files']),'compressed':not a.raw}),flush=True)
if __name__=='__main__':main()
