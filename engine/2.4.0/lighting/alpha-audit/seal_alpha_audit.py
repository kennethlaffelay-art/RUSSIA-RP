from pathlib import Path
import csv,datetime,hashlib,json
ROOT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 path=ROOT/'alpha-audit-report.json';report=json.loads(path.read_text('utf8'));tests=json.loads((ROOT/'alpha-decoder-test-report.json').read_text('utf8'))
 assert tests['passed']and tests['tests']==10
 rows=report['textures'];assert len(rows)==47 and report['constantAlphaTextures']==0
 assert all(r['allLogicalPixelsExamined']and not r['exactConstantAlpha']and r['level0Unchanged']for r in rows)
 assert all(sum(r['decodedAlphaHistogram'])==r['logicalPixels']for r in rows)
 assert report['logicalPixelsExamined']==sum(r['logicalPixels']for r in rows)==1562624
 binary=sum(r['intermediateAlphaPixels']==0 for r in rows);multi=len(rows)-binary
 with(ROOT/'alpha-classification.csv').open('w',encoding='utf8',newline='')as f:
  writer=csv.writer(f);writer.writerow(['sourceName','namespacedName','width','height','alphaMin','alphaMax','distinctAlpha','intermediateAlphaPixels','directDiffuseReferences','materialPlugins','classification'])
  for r in rows:writer.writerow([r['sourceName'],r['name'],r['width'],r['height'],r['decodedAlphaMin'],r['decodedAlphaMax'],r['decodedDistinctAlphaValues'],r['intermediateAlphaPixels'],len(r['directDiffuseReferences']),';'.join(r['materialPluginIDs']),r['classification']])
 text=f'''Аудит47 BC3 текстур loader_car: результата для constant-alpha increment нет.

Проверены все {report['logicalPixelsExamined']} логических level0 пикселя.
Постоянная альфа255:0; постоянная0:0; другая постоянная альфа:0.
Все47 текстур содержат прозрачные и непрозрачные/полупрозрачные области.
{binary} текстур используют только0/255; {multi} содержат промежуточную альфу.
У41 диапазон0..255, у1 —0..136, у5 —0..221. Игнорировались только padding
тексели вне width/height; уровень0 сравнен побайтно с исходным donor record.

Независимый BC3 alpha decoder использует точные целые числители со знаменателем35,
покрывающим оба режима интерполяции5/7. Он сопоставлен с Pillow по всем пикселям
этих47 текстур (расхождение округления максимум1 byte).10 синтетических тестов
проверяют constant255/0/other, обе палитры, индексы, блоки, padding и bounds.

256 ссылок в настоящих production IMG/DFF подтверждают direct-RW-material
diffuse texture slot для всех47 имён. Отдельных mask-name или неучтённых
literal-name ссылок не обнаружено. Это не доказывает смысл частных material
plugins/alpha masks: их ID, material RGBA и payload hashes сохранены вJSON.

Ни одна из47 текстур не отвечает строгому критерию постоянной альфы. Без
доказанного cutout/blend/material поведения они остаются QA-only. Новые mip
пакеты не созданы; candidate, immutable pack, CacheGate, DFF и metadata не
изменялись. Полная таблица: alpha-classification.csv; доказательства и input
SHA256: alpha-audit-report.json. Это CPU/data audit, не игровой кадр телефона.
'''
 (ROOT/'SUMMARY.txt').write_text(text,encoding='utf8',newline='\n')
 files={p.name:sha(p)for p in ROOT.iterdir()if p.is_file()and p.name!='alpha-audit-seal.json'}
 seal={'schema':'rrp-bc3-alpha-audit-seal-v1','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'passed-readonly-no-eligible-constant-alpha',
  'filesSHA256':files,'textures':47,'logicalPixels':1562624,'constantAlphaTextures':0,'binaryZero255Textures':binary,'withIntermediateAlphaTextures':multi,
  'actualMaterialReferences':256,'decoderSyntheticTests':10,'assetsOrProductionModified':False,'mipsGenerated':False,'safeConstantAlphaIncrementFound':False}
 (ROOT/'alpha-audit-seal.json').write_text(json.dumps(seal,indent=2)+'\n')
 print(json.dumps({k:v for k,v in seal.items()if k!='filesSHA256'}))
 print('alpha-audit-sealSHA256 '+sha(ROOT/'alpha-audit-seal.json'))
if __name__=='__main__':main()
