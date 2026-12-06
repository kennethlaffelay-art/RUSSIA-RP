"""Exercise the actual downloader against a local fault-injecting HTTP server."""
import hashlib,http.server,json,pathlib,re,sys,tempfile,threading,urllib.parse
import download_pinned as module
DATA=bytes(range(256))*1600;attempts={};checks=0
class Handler(http.server.BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  a,b=map(int,re.fullmatch(r'bytes=(\d+)-(\d+)',self.headers['Range']).groups());key=(self.path.split('?')[0],a);attempts[key]=attempts.get(key,0)+1
  if a==12345 and attempts[key]==1:
   self.send_response(206);self.send_header('Content-Range','bytes '+str(a)+'-'+str(b)+'/'+str(len(DATA)));self.send_header('Content-Length',str(b-a+1));self.end_headers();self.wfile.write(DATA[a:a+100]);self.wfile.flush();self.close_connection=True;return
  if a==12345 and attempts[key]==2:
   self.send_response(200);self.send_header('Content-Length','0');self.end_headers();return
  self.send_response(206);self.send_header('Content-Range','bytes '+str(a)+'-'+str(b)+'/'+str(len(DATA)));self.send_header('Content-Length',str(b-a+1));self.end_headers();self.wfile.write(DATA[a:b+1])
def main():
 global checks
 module.CHUNK=65536;s=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=s.serve_forever,daemon=True).start()
 try:
  with tempfile.TemporaryDirectory() as t:
   d=pathlib.Path(t);(d/'test.bin.part').write_bytes(DATA[:12345]);u='http://127.0.0.1:'+str(s.server_port)+'/asset'
   p=module.download(u,len(DATA),hashlib.sha256(DATA).hexdigest(),'test.bin',d,workers=3);assert p.read_bytes()==DATA;checks+=1
   assert attempts[('/asset',12345)]>=3;checks+=1
   assert not (d/'test.bin.part').exists();checks+=1
   p2=module.download(u,len(DATA),hashlib.sha1(DATA).hexdigest(),'sha1.bin',d,workers=2,algorithm='sha1');assert module.digest(p2,'sha1')==hashlib.sha1(DATA).hexdigest();checks+=1
   try:module.download(u,len(DATA),'0'*64,'invalid.bin',d,workers=2);raise AssertionError('accepted bad hash')
   except ValueError:assert not (d/'invalid.bin').exists();checks+=1
  report={'pass':True,'actualDownloaderChecks':checks,'truncatedHTTPRetried':True,'HTTP200NotAppended':True,'prefixResumeVerified':True,'SHA1AndSHA256Verified':True,'wrongHashNotActivated':True,'externalNetworkUsed':False}
  (pathlib.Path(__file__).parent/'downloader-checks.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(json.dumps(report))
 finally:s.shutdown();s.server_close()
if __name__=='__main__':main()
