"""Read frozen geometry census; list bounded authored skinned-model candidates."""
from pathlib import Path
import json
R=Path(__file__).resolve().parent;W=R.parents[2]
p=W/'work/engine-graphics-20261209/research/vertex-color-audit/world-geometry-records-v2.json'
rows=json.loads(p.read_bytes());selected=[]
for row in rows:
 if any(g.get('skinned')for g in row.get('geometries',[])):
  selected.append(row)
(R/'skinned-cache-candidates.json').write_text(json.dumps({'source':str(p.relative_to(W)),'count':len(selected),'rows':selected},indent=2)+'\n')
print(json.dumps({'sampleRowKeys':list(rows[0]),'allRows':len(rows),'skinnedCount':len(selected),'sample':selected[:4]},ensure_ascii=False))
