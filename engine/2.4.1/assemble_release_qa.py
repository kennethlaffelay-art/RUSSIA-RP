"""Bind existing independent qualifications to the exact signed release candidates."""
from pathlib import Path
import datetime,hashlib,json
R=Path(__file__).resolve().parent
NAMES=('asset','lighting-material','normal','postprocess','private-world-api','vehicle-preview','world-resolve','arm-translation','colorspace','apk-update','scene-abi')
SCOPES={
 'asset':'Decoded-content mip sampling, native RGB565, native-instruction consumer and ART migration; exact limits in seal.',
 'lighting-material':'Historical pre-normal wrapper plus unchanged standalone directional/skin transforms. Current normal-aware wrapper is qualified separately.',
 'normal':'Current normal-aware material wrapper and explicitly documented comment-only adapter rebind; exact matrix/skin limits in seal.',
 'apk-update':'Android installation/update identity and a preserved preference witness only; no client or Game Activity startup.',
 'scene-abi':'Load and safe absent-Game JNI lifecycle of the exact ARM scene libraries through Android translation; no installed Game hooks.'}

def sha(b):return hashlib.sha256(b).hexdigest()

def main():
 reports={k:json.loads((R/'build/game'/('merged-'+k+'-build-report.json')).read_text('utf8')) for k in ('full','compat')}
 for k,b in reports.items():
  p=Path(b['candidate']);assert sha(p.read_bytes())==b['apkSHA256'] and p.stat().st_size==b['apkBytes']
  assert b['signatureV2Verified'] and b['zipAlignment16KiBVerified'] and b['all14OtherDEXPreserved'] and b['allGameAndMPPreserved']
 current_sources={}
 for n in ('native','scene'):
  p=R/'build'/(n+'-build-report.json');d=json.loads(p.read_text('utf8'))
  for rel,h in d['sourceSHA256'].items():
   path=R/('native/'+rel if n=='native' else rel);assert sha(path.read_bytes())==h;current_sources[path.relative_to(R).as_posix()]=h
 validations=[];seals={}
 for short in NAMES:
  name=short+'-independent-qualification.json';p=R/'validation'/name;raw=p.read_bytes();d=json.loads(raw);assert d['status']=='passed',name
  scope=d.get('scope') or d.get('testedScope') or SCOPES.get(short)
  limits=d.get('limits') or d.get('additionalLimits') or d.get('limitations')
  if short=='vehicle-preview':limits={'producerLimitations':d['producerLimitations'],'additionalLimits':d['additionalLimits']}
  assert scope and limits,'Explicit scope/limits absent: '+name
  reference={'path':'validation/'+name,'sha256':sha(raw)}
  src={k:v for k,v in d.items() if 'source' in k.lower() or k in ('finalManifest','commentOnlyRebind','qualifiedCurrentNormalAdapterSHA256')}
  artifacts={k:v for k,v in d.items() if any(s in k.lower() for s in ('binary','artifact','receipt','build','matrix','stages','native')) or k in ('candidateLabAPK_SHA256','worldAPK','actualART','actualGLES','GPUReceipts','datasetManifest')}
  validations.append({'name':name,'passed':True,'reportSHA256':sha(raw),'scope':scope,'limits':limits,'sourceBinding':{'immutableQualification':reference,'fieldsAsReported':src,'interpretation':SCOPES.get(short,'Source identity and scope are those in the referenced seal; historical artifacts are not relabeled as current.')},'artifactBinding':{'immutableQualification':reference,'fieldsAsReported':artifacts,'interpretation':'Only the artifacts actually named in this immutable qualification are certified by it.'}})
  seals[short]=d
 app=seals['apk-update']['appUpdate'];assert all(app[k] is True for k in ('passed','sameAppUID','preferencesPreserved')) and all(app[k] is False for k in ('forcedGameStart','clientActivityStarted','productionConnectionsAttempted'))
 native={n:v['sha256'] for n,v in reports['full']['modifiedEntries'].items() if n.endswith('.so')}
 q={'schema':'rrp-render240-qa-v1','status':'passed','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'profileAPKSHA256':{k:v['apkSHA256'] for k,v in reports.items()},'nativeLibrarySHA256':native,'currentReleaseSourceSHA256':current_sources,'nativeBuildReports':{n:{'path':'build/'+n+'-build-report.json','sha256':sha((R/'build'/(n+'-build-report.json')).read_bytes())} for n in ('native','scene')},'physicalARMGameVerified':False,'gameBridgeInstalled':False,'appUpdate':app,'validations':validations,'qualificationScope':'Component-level engineering qualification plus installation/update preservation; not an actual Game gameplay or physical-phone performance certificate.','limits':['No physical ARM GPU or full Game frame/FPS/temperature measurement.','Game before-HUD bridge is OFF; no new native queue observer hooks installed.','Native BC compressed-driver sampling and EGL sRGB output remain explicitly unqualified.','Current artwork resolution/models, new sky pass, new headlight sources and new shadow casters are not added by this release.']}
 target=R/'qa.json';assert not target.exists(),'QA freeze already exists';target.write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'qa':str(target),'sha256':sha(target.read_bytes()),'validations':len(validations),'profileAPKSHA256':q['profileAPKSHA256']}),flush=True)
if __name__=='__main__':main()
