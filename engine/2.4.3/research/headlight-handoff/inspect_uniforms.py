from pathlib import Path
import hashlib,importlib.util,json,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('uniform_handoff_base',OUT/'inspect_native.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)

def main():
 data=zipfile.ZipFile(m.W/'outputs/RUSSIA-RP-2.4.3.apk').read('lib/arm64-v8a/libGame.so')
 e=m.base.ELF(data);names=['_ZN9ES2ShaderC2Ev','_ZN9ES2Shader17SetVectorConstantE24RQShaderVectorConstantIDPKfi',
  '_ZN9ES2Shader17SetMatrixConstantE24RQShaderMatrixConstantIDPKf','_ZN9ES2Shader6SelectEv']
 rows={}
 for name in names:
  sym=e.by_name[name];code=m.base.disassemble(e,sym);rows[name]={'symbol':sym,'disassembly':code}
  print(name,hex(sym['address']),sym['size'])
  for row in code:print(row['address'],row['op'],row['args'])
 (OUT/'uniform-native-slices.json').write_text(json.dumps({'GameSHA256':hashlib.sha256(data).hexdigest(),'functions':rows},indent=2)+'\n','utf8')
if __name__=='__main__':main()
