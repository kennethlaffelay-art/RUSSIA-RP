"""Pin primary alpha references; bytes are read in memory, never imported/executed."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,urllib.request
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_alpha_primary_inputs',OUT/'inspect_alpha.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
def get(url):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'RRP-readonly-alpha-study/1'}),timeout=30)as r:raw=r.read(8*1024*1024)
 assert len(raw)<8*1024*1024;return raw
def entry(url,version,purpose):
 raw=get(url);return dict(URL=url,version=version,purpose=purpose,readUTC=datetime.now(timezone.utc).isoformat(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),sourceSavedOrExecuted=False)
def main():
 specs=[
 ('https://registry.khronos.org/OpenGL/extensions/EXT/EXT_texture_compression_s3tc.txt','1.6, 2013-07-15','RGB/RGBA BC1 distinction; BC3 alpha encoding, not a current GPU support proof.'),
 ('https://registry.khronos.org/OpenGL/extensions/EXT/EXT_texture_compression_dxt1.txt','1.0, 2008-08-12','DXT1-only extension defines RGB83F0 and RGBA83F1, not BC3.'),
 ('https://registry.khronos.org/OpenGL/extensions/AMD/AMD_compressed_ATC_texture.txt','revision7, 2008-02-26','ATC RGB8C92 versus explicit-alpha8C93 and interpolated-alpha87EE; full encoding is referred to Compressonator.'),
 ('https://registry.khronos.org/OpenGL/extensions/QCOM/QCOM_alpha_test.txt','revision2, 2010-10-11','Optional fixed-function alpha test, GLenum0BC0 and AlphaFuncQCOM; distinct from shader discard.'),
 ('https://registry.khronos.org/OpenGL/specs/es/2.0/es_full_spec_2.0.pdf','OpenGL ES2.0.25, 2010-11-02','Sections4.1/4.2: blending, depth test and write masks are independent operations.'),
 ('https://registry.khronos.org/OpenGL/specs/es/2.0/GLSL_ES_Specification_1.00.pdf','ESSL1.00, revision17, 2009-05-12','Fragment discard abandons a fragment and buffer updates; output alpha alone does not define blend/depth state.'),
 ('https://raw.githubusercontent.com/aap/librw/18532c2e13efbc1aa43f0b00b4459831f9414de0/src/geometry.cpp','commit18532c2e13efbc1aa43f0b00b4459831f9414de0','Primary stream reference for Material RGBA/color and Geometry PRELIT allocation; not the active mobile renderer.')]
 rows=[entry(*v)for v in specs]
 api='https://api.github.com/repos/GPUOpen-Tools/compressonator/commits/master';commit=json.loads(get(api));revision=commit['sha'];amd=[]
 for name in('cmp_compressonatorlib/atc/codec_atc.cpp','cmp_compressonatorlib/atc/codec_atc_rgba_explicit.cpp','cmp_compressonatorlib/atc/codec_atc_rgba_interpolated.cpp','cmp_compressonatorlib/dxtc/codec_dxtc_alpha.cpp'):
  url='https://raw.githubusercontent.com/GPUOpen-Tools/compressonator/'+revision+'/'+name;raw=get(url);text=raw.decode('utf-8-sig');amd.append(dict(URL=url,commit=revision,commitDate=commit['commit']['committer']['date'],readUTC=datetime.now(timezone.utc).isoformat(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),sourceSavedOrExecuted=False,alphaRelatedFunctionLines=[dict(line=i,symbol=n)for i,line in enumerate(text.splitlines(),1)for n in('DecompressRGBABlock_ExplicitAlpha','DecompressRGBABlock_InterpolatedAlpha','DecompressExplicitAlphaBlock','DecompressAlphaBlock')if n in line]))
 a.save('primary-sources.json',dict(schema='rrp-alpha-primary-reference-pins-v1',specifications=rows,AMDOfficialCompressonator=amd,scope='External documentation and source read only. No upstream code copied, compiled or executed; local reference oracles remain limited alpha controls, not universal texture/GPU certification.'))
if __name__=='__main__':main()
