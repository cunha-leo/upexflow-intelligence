from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
import json, os, re, hmac
from pathlib import Path
import psycopg
from psycopg.rows import dict_row
DSN=os.getenv("DATABASE_URL","postgresql://intelligence:intelligence_dev@localhost:55435/intelligence")
class Handler(BaseHTTPRequestHandler):
 def reply(self,code,data):
  body=json.dumps(data,default=str).encode()
  self.send_response(code);self.send_header("Content-Type","application/json");self.send_header("Access-Control-Allow-Origin","http://localhost:5174");self.send_header("Access-Control-Allow-Headers","Content-Type,Authorization");self.send_header("Access-Control-Allow-Methods","GET,POST,OPTIONS");self.send_header("Content-Length",str(len(body)));self.end_headers();self.wfile.write(body)
 def do_OPTIONS(self):self.reply(200,{})
 def execute(self,sql,params=()):
  with psycopg.connect(DSN,row_factory=dict_row) as c:
   with c.cursor() as cur:cur.execute(sql,params);return cur.fetchall()
 def do_GET(self):
  try:
   path=urlparse(self.path).path
   if path=="/health":self.execute("SELECT 1");return self.reply(200,{"status":"ok"})
   if path=="/api/portfolios":return self.reply(200,self.execute("SELECT id,name,slug FROM core.portfolios ORDER BY id"))
   if path=="/api/products":return self.reply(200,self.execute("SELECT id,portfolio_id,name,slug FROM core.products ORDER BY id"))
   if path=="/api/campaigns":return self.reply(200,self.execute("SELECT id,product_id,name,external_id,source,medium,events_enabled FROM marketing.campaigns ORDER BY id DESC"))
   if path.startswith("/api/campaigns/") and path.endswith("/tracking"):
    id=int(path.split("/")[3])
    rows=self.execute("SELECT c.id,c.external_id,c.source,c.medium,c.events_enabled,p.slug product,f.slug portfolio FROM marketing.campaigns c JOIN core.products p ON p.id=c.product_id JOIN core.portfolios f ON f.id=p.portfolio_id WHERE c.id=%s",(id,))
    if not rows:return self.reply(404,{"error":"not_found"})
    r=rows[0];return self.reply(200,{"utm_source":r["source"],"utm_medium":r["medium"],"utm_campaign":r["external_id"],"portfolio":r["portfolio"],"product":r["product"],"events_enabled":r["events_enabled"]})
   self.reply(404,{"error":"not_found"})
  except Exception as e:self.reply(503,{"error":type(e).__name__})
 def do_POST(self):
  token=os.getenv("INTELLIGENCE_ADMIN_TOKEN")
  supplied=self.headers.get("Authorization","")
  if not token or not hmac.compare_digest(supplied,"Bearer "+token):return self.reply(401,{"error":"unauthorized"})
  try:
   n=int(self.headers.get("Content-Length","0"))
   if n>8192:return self.reply(413,{"error":"too_large"})
   data=json.loads(self.rfile.read(n));path=urlparse(self.path).path
   if not isinstance(data,dict):return self.reply(400,{"error":"invalid_payload"})
   if any(len(str(v))>300 for v in data.values()):return self.reply(400,{"error":"field_too_long"})
   if "slug" in data and not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}",data["slug"]):return self.reply(400,{"error":"invalid_slug"})
   if path=="/api/portfolios":
    result=self.execute("INSERT INTO core.portfolios(name,slug) VALUES(%s,%s) RETURNING id,name,slug",(data["name"],data["slug"]))
   elif path=="/api/products":
    result=self.execute("INSERT INTO core.products(portfolio_id,name,slug) VALUES(%s,%s,%s) RETURNING id,name,slug",(int(data["portfolio_id"]),data["name"],data["slug"]))
   elif path=="/api/campaigns":
    result=self.execute("INSERT INTO marketing.campaigns(product_id,name,external_id,source,medium) VALUES(%s,%s,%s,%s,%s) RETURNING id,name,external_id",(int(data["product_id"]),data["name"],data["external_id"],data.get("source","meta"),data.get("medium","paid")))
   else:return self.reply(404,{"error":"not_found"})
   self.reply(201,result[0])
  except (KeyError,ValueError,json.JSONDecodeError):self.reply(400,{"error":"invalid_payload"})
  except Exception as e:self.reply(409,{"error":type(e).__name__})
if __name__=="__main__":ThreadingHTTPServer(("127.0.0.1",18080),Handler).serve_forever()
