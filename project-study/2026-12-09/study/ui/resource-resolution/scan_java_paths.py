"""Inventory direct DEX references relevant to resources and snapshot ownership.

All15 DEX read individually; only selected references and finite method bodies saved.
No class loading/Android execution or claims about native/reflection indirect calls.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,re,sys
import zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
dex=load('resolution_dex',W/'work/unified-launch-20261206/client/backend/dex.py')
life=load('resolution_life',OUT.parent/'gui-lifecycle/inspect_lifecycle.py')
def sha(b):return hashlib.sha256(b).hexdigest()
ENTITY='Lcom/wn/blackrussia/game/ui/util/EntitySnaps;';INV='Lcom/russiarp/inventory/'
def directTarget(call):
 return(call['class']==ENTITY or call['class'].startswith(INV)or
        call['name']=='getIdentifier'and call['prototype']=='(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)I'or
        call['name']in('addAssetPath','addAssetPathAsSharedLibrary','addAssetPathAsSharedLibrary','setApkAssets','addLoaders','removeLoaders','clearLoaders','createPackageContext','createContextForSplit')and call['class'].startswith('Landroid/'))
def relevantClass(name):return(name==ENTITY or name.startswith(INV)or name in(
 'Lcom/russiarp/render/RenderGameActivity;','Lcom/wn/blackrussia/game/Multiplayer;','Lcom/wn/blackrussia/game/Game;',
 'Lcom/russiarp/render/RenderGameActivity$1;','Lcom/wn/blackrussia/game/ui/BrDialogWindow;',
 'Lblackrussia/online/MirageApplication;',
 'Lcom/wn/blackrussia/game/ui/donate/DonateTileAdapter;',
 'Landroidx/appcompat/app/AppCompatActivity;','Landroidx/appcompat/widget/ResourcesWrapper;',
 'Landroidx/appcompat/widget/VectorEnabledTintResources;'))
def main():
 rows=[];dexPins={};classIndex={};selected={};lookupBodies=[];identifierDefinitions=[];totalMethods=0
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  for filename in(n for n in z.namelist()if re.fullmatch(r'classes\d*\.dex',n)):
   raw=z.read(filename);d=dex.Dex(raw);dexPins[filename]={'bytes':len(raw),'sha256':sha(raw)}
   for c in d.classes:
    classIndex[c['name']]={'DEX':filename,'super':c['super'],'contextOverrides':[m for m in c['methods']if m['name']in('getResources','getAssets','getPackageName','getApplicationInfo','attachBaseContext','createPackageContext')]}
    for m in c['methods']:
     totalMethods+=1;refs=d.references(m);matched=[r for r in refs if'invoke'in r and directTarget(r['invoke'])]
     if m['name']=='getIdentifier'and m['prototype']=='(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)I':
      identifierDefinitions.append({'DEX':filename,'method':{k:v for k,v in m.items()if k!='code_offset'},'references':refs})
     if matched:
      strings=[r for r in refs if'string'in r];rows.append({'DEX':filename,'method':{k:v for k,v in m.items()if k!='code_offset'},
                    'codeWordsSHA256':life.method_report(d,m)['codeWordsSHA256'],'calls':matched,'strings':strings})
      if c['name'].startswith(('Lcom/wn/blackrussia/game/','Lcom/nvidia/devtech/','Lcom/russiarp/'))and any(r['invoke']['name']=='getIdentifier'for r in matched):
       lookupBodies.append({'DEX':filename,**life.method_report(d,m)})
    if relevantClass(c['name']):selected[c['name']]={'DEX':filename,'super':c['super'],'fields':c['fields'],
                         'methods':[life.method_report(d,m)for m in c['methods']if c['name']==ENTITY or c['name'].startswith(INV)or c['name']=='Lblackrussia/online/MirageApplication;'or c['name'].startswith('Lcom/russiarp/render/RenderGameActivity')and m['name'].startswith('access$')or m['name']in('onCreate','onPause','onResume','onDestroy','getResources','getAssets','getPackageName','attachBaseContext','getIdentifier','shouldBeUsed','bindImage','drawableFor','<init>','show','close','tempToggle','showOriginal','showDialog','lambda$showDialog$0$com-wn-blackrussia-game-Multiplayer')]}
   del d,raw
 chain=[];name='Lcom/russiarp/render/RenderGameActivity;'
 while name in classIndex:
  c=classIndex[name];chain.append({'class':name,**c});name=c['super']
 report={'schema':'rrp-resource-snapshot-current-direct-java-paths-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
         'APK':'outputs/RUSSIA-RP-2.4.3.apk','DEX':dexPins,'classCount':len(classIndex),'methodsScanned':totalMethods,
         'activitySuperChain':chain,'firstSuperclassOutsideAPK':name,'directCallSites':rows,'selectedClasses':selected,'gameDynamicLookupBodies':lookupBodies,
         'identifierMethodDefinitions':identifierDefinitions,
         'limits':['Normal invoke-* / invoke-*/range symbolic references in all inventoried method bodies only; invoke-custom/polymorphic indirection, reflection and native-generated callbacks are not expanded.',
                   'Opcode references are static, not evidence that the branch runs or which thread/Activity instance owns it.',
                   'No Android method/class/native code executed; no UI inflated or resources resolved.']}
 (OUT/'java-paths-raw.json').write_text(json.dumps(report,indent=2,ensure_ascii=True)+'\n','utf8')
 compact={'schema':'rrp-resource-snapshot-current-direct-java-index-v1','DEX':dexPins,'classCount':len(classIndex),'methodsScanned':totalMethods,
          'activitySuperChain':chain,'firstSuperclassOutsideAPK':name,'directCallSites':rows,'identifierMethodDefinitions':identifierDefinitions,
          'selectedMethods':{n:[m['method']['name']+m['method']['prototype']for m in c['methods']]for n,c in selected.items()},
          'limits':report['limits']}
 (OUT/'java-paths-index.json').write_text(json.dumps(compact,indent=2,ensure_ascii=True)+'\n','utf8')
 print(json.dumps({'classes':len(classIndex),'methods':totalMethods,'callsiteMethods':len(rows),'selectedClasses':len(selected),
                   'activityChain':[r['class']for r in chain]}))
if __name__=='__main__':main()
