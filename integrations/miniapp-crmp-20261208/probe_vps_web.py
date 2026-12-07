"""Read public root metadata without printing page contents or sensitive URLs."""
from pathlib import Path
import json,re,urllib.request,urllib.error
P=Path.home()/'.codex/private/russia-rp-unified/miniapp-connect-20261208'
R=Path(__file__).resolve().parent
def main():
 out={'host':'72.56.109.163','credentialsSent':False}
 try:
  with urllib.request.urlopen(urllib.request.Request('http://72.56.109.163/',headers={'User-Agent':'RRP-integration-inventory'}),timeout=10)as response:
   b=response.read(262145);(P/'vps-public-root.html').write_bytes(b)
   text=b.decode('utf8','replace')
   out.update(status=response.status,server=response.headers.get('Server'),bytes=len(b),title=re.findall(r'<title[^>]*>([^<]{0,180})</title>',text)[:1],scriptPaths=re.findall(r'<script[^>]+src=[\"\x27]([^\"\x27]{0,160})',text)[:10])
 except urllib.error.HTTPError as e:out.update(status=e.code,server=e.headers.get('Server'))
 except Exception as e:out.update(errorType=type(e).__name__)
 (R/'vps-public-inventory.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
if __name__=='__main__':main()
