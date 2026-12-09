"""Derive compact alpha facts from sealed metadata and pinned shader source only."""
import collections,importlib.util,json,re
from pathlib import Path
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_alpha_input_census',OUT/'inspect_alpha.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
def main():
 attr=a.ROOT/'engine/model-attributes/attributes.json';obj=json.loads(attr.read_text(encoding='utf-8-sig'));models=[];hist=collections.Counter();tot=collections.Counter()
 for m in obj['models']:
  mh=collections.Counter();row=dict(targetID=m['targetID'],kind=m['kind'],target=m['target'],sourceDFF_SHA256=m['sourceSHA256'],geometry=len(m['geometry']),nonOpaqueMaterials=[])
  for g in m['geometry']:
   tot['geometry']+=1;tot['prelightGeometry']+=bool(g['prelightFlag'])
   for mat in g['materials']:
    alpha=mat['RGBA'][3];hist[alpha]+=1;mh[alpha]+=1;tot['materials']+=1
    if alpha<255:
     tot['nonOpaqueMaterials']+=1;tot['nonOpaqueInModulateGeometry']+=bool(g['modulateMaterialColorFlag']);tot['nonOpaqueTextured']+=bool(mat['textured']);row['nonOpaqueMaterials'].append(dict(geometryIndex=g['index'],materialIndex=mat['index'],alpha=alpha,textured=mat['textured'],geometryModulateMaterialColorFlag=g['modulateMaterialColorFlag'],geometryPrelightFlag=g['prelightFlag']))
  row['alphaHistogram']=dict(sorted(mh.items()));models.append(row)
 assert tot['materials']==3248 and tot['nonOpaqueMaterials']==417 and tot['prelightGeometry']==0
 a.save('selected-material-alpha.json',dict(schema='rrp-selected94-alpha-metadata-projection-v1',input=a.pin(attr),totals=dict(tot),alphaHistogram=dict(sorted(hist.items())),models=models,limits=['Projection of existing sealed metadata; no DFF/TEXDB/IMG was reparsed.','Material alpha, modulate flag and prelight presence do not prove active pipeline, uniform value, blend mode, depth mask or visual transparency.','This94-model selection contains73 cars and21 skins; accessory/object materials outside the selection are not inventoried.']))
 shader=[]
 for p in sorted((a.WS/'work/engine-late-20261208/lighting').rglob('known*profile*.h')):
  raw=re.findall(r'R"([A-Za-z_0-9]+)\((.*?)\)\1"',p.read_text(),re.S)
  # Gradient header has three independent named strings, not pairs.
  rows=[]
  for i,(_,src)in enumerate(raw):
   text=re.sub(r'\s+','',src);stage='vertex'if'gl_Position'in src else'fragment'if'gl_FragColor'in src else'other'
   rows.append(dict(index=i,stage=stage,sourceSHA256=a.sha(src.encode()),bytes=len(src),hasDiscard='discard'in src,hasGlobalColorAttribute='attributevec4GlobalColor;'in text,hasAlphaModulate='AlphaModulate'in src,alphaRelevantStatements=[x[-280:]+';'for x in text.split(';')if any(t in x for t in('Out_Color=','fcolor=','fcolor*=','fcolor.a','gl_FragColor=','discard'))]))
  shader.append(dict(input=a.pin(p),rawStrings=len(rows),vertexSources=sum(x['stage']=='vertex'for x in rows),fragmentSources=sum(x['stage']=='fragment'for x in rows),sources=rows))
 a.save('known-source-alpha-census.json',dict(schema='rrp-frozen-known-source-alpha-census-v1',headers=shader,limits=['Text census of exact frozen profile literals, not final dynamic shader selection.','No discard in these profile literals does not prove that native/MP builders lack alpha-test variants; the separate alpha-only builder census covers a controlled case.','Alpha equations are reported only where explicitly present; GlobalColor attribute presence does not identify a real bound vertex array or default value.']))
if __name__=='__main__':main()
