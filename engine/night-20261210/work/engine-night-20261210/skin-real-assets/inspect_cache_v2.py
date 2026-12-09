"""Correct census field is geometry (singular); preserve first empty inspection."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[2]
p=W/'work/engine-graphics-20261209/research/vertex-color-audit/world-geometry-records-v2.json'
rows=json.loads(p.read_bytes());selected=[row for row in rows if any(g.get('skinned')for g in row.get('geometry',[]))]
out=R/'skinned-cache-candidates-v2.json';assert not out.exists();out.write_text(json.dumps({'source':str(p.relative_to(W)),'sourceSHA256':hashlib.sha256(p.read_bytes()).hexdigest(),'count':len(selected),'rows':selected},indent=2)+'\n')
print(json.dumps({'allRows':len(rows),'skinnedCount':len(selected),'sample':selected[:4]},ensure_ascii=False))
