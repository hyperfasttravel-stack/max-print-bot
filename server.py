from http.server import BaseHTTPRequestHandler, HTTPServer
from main import handler, init_db

class H(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode("utf-8")
        handler({"body": body}, None)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

if __name__ == "__main__":
    init_db()
    HTTPServer(("0.0.0.0", 8080), H).serve_forever()