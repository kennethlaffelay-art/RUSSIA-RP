"""Bind existing 3/4-influence source profiles to exact published libraries.
Only reads source/build receipt/APK and writes metadata, never loads native code.
"""
from pathlib import Path
from datetime import datetime,timezone
import collections,hashlib,json,re,zipfile
R=Path(__file__).resolve().parent;W=R.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def main():
 stage=W/'work/engine-late-20261208';header=stage/'lighting/known_skin_profiles.h';buildpath=stage/'build/scene-build-report.json';build=json.loads(buildpath.read_text('utf8'))
 assert sha(header.read_bytes())==build['sourceSHA256']['lighting/known_skin_profiles.h'];pairs=[];texts=[]
 for m in re.finditer(r'\{"([^\"]+)",R"RRP_SKIN\((.*?)\)RRP_SKIN",R"RRP_SKIN\((.*?)\)RRP_SKIN"\}',header.read_text('utf8'),re.S):
  name,v,f=m.groups();main=v.split('void main()',1)[1];main=re.sub(r'/\*.*?\*/|//[^\n]*','',main,flags=re.S)
  indices=set(re.findall(r'Bones\s*\[\s*BlendIndexArray\.([xyzw])\s*\*\s*3',main));weights=set(re.findall(r'BoneWeight\.([xyzw])',main))
  assert indices==weights and len(indices)in(3,4)
  letters=[c for c in 'xyzw'if c in indices];pairs.append({'name':name,'matrixContributionIndices':letters,'weightComponents':letters,'influencesInThisText':len(letters),'vertexSHA256':sha(v.encode()),'fragmentSHA256':sha(f.encode()),'vertexBytes':len(v.encode()),'fragmentBytes':len(f.encode())});texts.append((v.encode(),f.encode()))
 assert len(pairs)==28;libs={}
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  for abi in ('armeabi-v7a','arm64-v8a'):
   n='lib/'+abi+'/librrpshadows.so';info=z.getinfo(n);assert info.file_size<2*1024**2;b=z.read(n);h=sha(b);expected=build['artifacts'][abi]
   assert len(b)==expected['bytes']and h==expected['sha256']
   matches=[{'name':p['name'],'vertexLiteralFound':v+b'\0'in b,'fragmentLiteralFound':f+b'\0'in b}for p,(v,f)in zip(pairs,texts)]
   assert all(r['vertexLiteralFound']and r['fragmentLiteralFound']for r in matches)
   libs[abi]={'APKEntry':n,'bytes':len(b),'sha256':h,'matchesBuildReport':True,'exactSourceLiteralsFound':len(matches),'matches':matches}
 report={'schema':'rrp-published-skin-profile-influence-inventory-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'sourceHeader':pin(header),'buildReport':pin(buildpath),'sourceStageCommit':'b74b6a7ec7ef2693b6e484484874c55e982f97da','profilePairs':len(pairs),'influenceGroups':dict(collections.Counter(p['influencesInThisText']for p in pairs)),'profiles':pairs,'libraries':libs,'scope':{'nativeLibrariesRehashedFromCurrentAPK':True,'allMatchedSourceLiteralsSearched':True,'newNativeCPUOrGPUOrGameExecution':False,'actualDrawVariantSelectionProven':False,'allImportedAssetsUseTheseProfilesProven':False,'fourWeightsDroppedInCurrentGameProven':False,'note':'One xyz-only historical capture does not exhaust existing 2.4.3 profile data. The matcher also has xyzw profiles; availability of strings is not a draw/use witness.'},'sourceSHA256':sha(Path(__file__).read_bytes())}
 (R/'profile-influences-v1.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'profilePairs':len(pairs),'influenceGroups':report['influenceGroups'],'matchedPublishedLibraries':len(libs),'actualDrawSelectionProven':False}))
if __name__=='__main__':main()
