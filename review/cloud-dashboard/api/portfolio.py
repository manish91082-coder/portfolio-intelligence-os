from http.server import BaseHTTPRequestHandler
from p34.http import configured,handler,respond
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def finish_response(self,r):
  status,headers,body=r;self.send_response(status)
  for k,v in headers.items():self.send_header(k,v)
  self.end_headers();self.wfile.write(body)
 def do_POST(self):
  try:
   if any(len(self.headers.get_all(k,[]))>1 for k in ('content-length','host','origin','cookie','authorization','content-encoding','content-type','sec-fetch-site')):raise ValueError()
   n=int(self.headers.get('content-length','0'))
   if n<1 or n>8192 or self.headers.get('transfer-encoding'):raise ValueError()
   auth,db=configured();r=handler('POST',self.path,{k.lower():v for k,v in self.headers.items()},self.rfile.read(n),auth,db)
  except Exception:r=respond(503,{'status':'PRIVATE_RUNTIME_CLOSED'})
  self.finish_response(r)
 def do_GET(self):self.finish_response(respond(403,{'status':'DENIED'}))
