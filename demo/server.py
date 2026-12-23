"A controlled HTTP target for the local lab."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from time import sleep
class Handler(BaseHTTPRequestHandler):
   def do_GET(self):
      if self.path == "/slow":
         sleep(3)
      status = {"/health": 200, "/empty": 204, "/slow": 200,
            "/error": 503}.get(self.path, 404)
      self.send_response(status)
      self.end_headers()
      if status != 204:
          self.wfile.write(f"demo status {status}\n".encode())
   def do_POST(self):
      self.send_response(200 if self.path == "/echo" else 404)
      self.end_headers()
if __name__ == "__main__":
      ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()