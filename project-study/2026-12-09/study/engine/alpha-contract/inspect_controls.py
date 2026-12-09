"""Current native alpha/blend/depth control and shader generator static slices."""
import importlib.util,zipfile
from pathlib import Path
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_alpha_inputs',OUT/'inspect_alpha.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
NAMES=['_Z12emu_glEnablej','_Z13emu_glDisablej','_Z36_rwOpenGLLightsSetMaterialPropertiesPK10RpMaterialj','_ZN9EmuShader19EvaluateRenderFlagsEv','_Z16BuildPixelSourcej','_Z17BuildVertexSourcej','_Z24emu_DisableAlphaModulatev','_Z23emu_EnableAlphaModulatef','_Z16GetAlphaModulatev']
def main():
 with zipfile.ZipFile(a.WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  for abi,pin in a.b.PINS.items():
   for lib in('Game','multiplayer'):
    d=z.read('lib/'+abi+'/lib'+lib+'.so');e,inv=a.b.chain.base.inventory(d,NAMES)
    for f in inv['functions'].values():
     for c in f['calls']:c.pop('precedingInstructions',None)
    a.save('controls-'+lib+'-'+abi+'.json',{'sha256':a.sha(d),'functions':inv['functions']})
if __name__=='__main__':main()
