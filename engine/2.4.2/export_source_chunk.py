"""Bounded export of the already audited text-only source checkpoint."""
from pathlib import Path
import json,sys
p=Path(__file__).resolve().parent/'source-checkpoint-public.json';s=p.read_text('utf8')
if sys.argv[1]=='meta':print(json.dumps({'characters':len(s),'files':len(json.loads(s)['files'])}))
else:
 start=int(sys.argv[1]);count=int(sys.argv[2]);assert start>=0 and 0<count<=16000
 print(json.dumps(s[start:start+count],ensure_ascii=True))
