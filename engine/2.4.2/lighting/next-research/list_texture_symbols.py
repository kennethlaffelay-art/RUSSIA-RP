from pathlib import Path
import importlib.util,json,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3]
spec=importlib.util.spec_from_file_location('rrp_sampler_symbol_list',WS/'work/scene-upgrade-20261206/native-research/audit_shadows.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.1.apk')as z:
 e=a.ELF(z.read('lib/arm64-v8a/libGame.so'))
 names=[s['name']for s in e.symbols if s['section']and s['type']==2 and s['size']and(('Texture'in s['name']and any(t in s['name']for t in('Apply','Select','Bind','State','Set','Enable','Read','Load','Init'))or'emu_glTex'in s['name']))]
 print(json.dumps(names,indent=2))
