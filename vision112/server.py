import json,base64,webbrowser,threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.request import Request,urlopen
host='127.0.0.1:8812'
names=['bottle','cube','ball']
lock=threading.Lock()
class Lab(BaseHTTPRequestHandler):
 def reply(self,code,data=b'',mime='application/json'):
  self.send_response(code)
  self.send_header('Content-Type',mime)
  self.send_header('Content-Length',str(len(data)))
  self.send_header('X-Frame-Options','DENY')
  self.end_headers()
  self.wfile.write(data)
 def do_GET(self):
  if self.headers.get('Host')!=host or self.path!='/':return self.reply(404)
  self.reply(200,Path(__file__).with_name('NOVA-1-v1.12.html').read_bytes(),'text/html; charset=utf-8')
 def do_POST(self):
  if self.path!='/ground' or self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or self.headers.get('Content-Type')!='application/json':return self.reply(403)
  if not lock.acquire(False):return self.reply(429)
  try:
   n=int(self.headers['Content-Length'])
   if not 0<n<500000:return self.reply(400)
   d=json.loads(self.rfile.read(n))
   ids=d['ids']
   if type(ids)!=list or not 1<=len(ids)<=3 or any(type(i)!=int or i not in range(3) for i in ids):return self.reply(400)
   if not base64.b64decode(d['image'],validate=True).startswith(b'\x89PNG'):return self.reply(400)
   targets=[names[i] for i in ids]
   prompt='Overhead image. Red circle = bottle, orange square = cube, blue circle = ball. Return JSON {"visible":[]} listing only visible names from '+str(targets)+' in requested order.'
   req=dict(model='qwen3-vl:2b-instruct',stream=False,format='json',messages=[dict(role='user',content=prompt,images=[d['image']])],options=dict(temperature=0,num_predict=90))
   with urlopen(Request('http://127.0.0.1:11434/api/chat',data=json.dumps(req).encode(),headers={'Content-Type':'application/json'}),timeout=100) as f:
    items=json.loads(json.load(f)['message']['content'])['visible']
   if type(items)!=list or any(x not in targets for x in items):return self.reply(502)
   self.reply(200,json.dumps(dict(visible=items)).encode())
  except Exception:self.reply(502)
  finally:lock.release()
if __name__=='__main__':
 server=ThreadingHTTPServer(('127.0.0.1',8812),Lab)
 webbrowser.open('http://'+host+'/')
 server.serve_forever()
