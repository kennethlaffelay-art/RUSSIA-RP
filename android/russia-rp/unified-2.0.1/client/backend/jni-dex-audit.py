"""Read donor DEX native signatures/path initialization without executing APK."""
import sys, json, zipfile, hashlib, re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from dex import Dex
workspace=Path(__file__).resolve().parents[4]
apk=workspace/'outputs/RUSSIA-RP-1.7.40.apk'
classes=[]
with zipfile.ZipFile(apk) as archive:
    for member in archive.namelist():
        if not re.fullmatch(r'classes\d*\.dex',member): continue
        dex=Dex(archive.read(member))
        for cls in dex.classes:
            if not re.search(r'(?:GTASA|GameActivity|NvEventQueueActivity|/Multiplayer|/Game|/WarMedia);$',cls['name']): continue
            native=[{k:m[k] for k in ('name','prototype','access','method_index')} for m in cls['methods'] if m['access']&0x100]
            anchors=[]
            for method in cls['methods']:
                try: refs=dex.references(method)
                except Exception as error:
                    anchors.append({'method':method['name'],'parse_error':type(error).__name__}); continue
                relevant=[]
                for ref in refs:
                    invoked=ref.get('invoke')
                    if invoked and (re.search(r'(?i)(?:root|director|path|files|externalstorage|loadlibrary|initializeclient|initsamp|gamebase|startgame)',invoked['name']) or invoked['class']=='Ljava/lang/System;' and invoked['name']=='loadLibrary'):
                        relevant.append(ref)
                    if 'string' in ref and (re.fullmatch(r'(?:Game|multiplayer|SCAnd|GTASA|rrpclassicmap|SA|RMHD|RMLT|RRM9|SAMP|Weik|Android|files)',ref['string']) or re.search(r'(?i)(?:^/storage/|^/sdcard/|/SAMP(?:/|$)|/RMHD(?:/|$)|/RMLT(?:/|$)|/RRM9(?:/|$)|/texdb(?:/|$))',ref['string'])):
                        relevant.append(ref)
                if relevant: anchors.append({'method':method['name'],'prototype':method['prototype'],'code_offset':method['code_offset'],'refs':relevant})
            classes.append({'dex':member,'name':cls['name'],'super':cls['super'],'source':cls['source'],'native_methods':native,'path_library_anchors':anchors})
result={'apk':str(apk),'sha256':hashlib.sha256(apk.read_bytes()).hexdigest(),'scope':'Read-only exact DEX signatures and root/library method references; no APK execution, no JNI ABI reimplementation','classes':classes,'limitations':['References/signatures alone do not prove native root path or successful gameplay; caller register flow and native init must agree.','No resource IDs or native library names are renamed.']}
out=Path(__file__).with_suffix('.json');out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
lines=['# JNI / DEX anchors, donor1.7.40','',f'APK SHA256: `{result["sha256"]}`. Read-only; no APK/native code was executed.','']
for cls in classes:
    lines += [f'## {cls["name"]}',f'DEX: `{cls["dex"]}`; superclass: `{cls["super"]}`.','',f'Native methods: {len(cls["native_methods"])}. Exact prototypes are in `jni-dex-audit.json`.','']
    for anchor in cls['path_library_anchors']:
        if 'refs' not in anchor: continue
        lines += [f'- `{anchor["method"]}{anchor["prototype"]}`: '+', '.join('`'+(r.get('invoke',{}).get('class','')+'->'+r['invoke']['name']+r['invoke']['prototype'] if 'invoke' in r else r['string'])+'`' for r in anchor['refs'])]
    lines.append('')
Path(__file__).with_suffix('.md').write_text('\n'.join(lines),encoding='utf8')
print(json.dumps({'classes':[{'name':c['name'],'super':c['super'],'native_count':len(c['native_methods']),'anchor_methods':[a['method'] for a in c['path_library_anchors'] if a.get('refs')]} for c in classes]},ensure_ascii=False))
