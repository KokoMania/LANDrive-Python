import http.server
import socketserver
import socket
import os
import qrcode
from urllib.parse import unquote, quote

# --- Custom TCPServer that allows port reuse (fixes WinError 10048) ---
class ThreadedTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True


PORT = 8000
SERVER_DIR = os.path.join(os.getcwd(), "shared")
os.makedirs(SERVER_DIR, exist_ok=True)

# Global server instance for shutdown access
server_instance = None

# --- Get local IP ---
def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    finally:
        s.close()
    return ip

# --- Print QR code in terminal ---
def print_ascii_qr(data: str):
    qr = qrcode.QRCode(border=1)
    qr.add_data(data)
    qr.make(fit=True)
    qr.print_ascii(invert=True)

# --- Custom handler ---
class UploadHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path in ["/", "/index.html"]:
            # Read external index.html and inject file list into the {{FILES}} placeholder
            index_path = os.path.join(os.path.dirname(__file__), "index.html")
            try:
                with open(index_path, "r", encoding="utf-8") as f:
                    content = f.read()
            except FileNotFoundError:
                # Fallback to a minimal inline page if index.html isn't present
                content = (
                    "<html><head><title>LocalDrive Upload</title></head><body>"
                    "<h2>Upload files to laptop</h2>"
                    "<form enctype=\"multipart/form-data\" method=\"post\">"
                    "<input name=\"file\" type=\"file\" multiple>"
                    "<input type=\"submit\" value=\"Upload\">"
                    "</form><hr><h3>Download / browse files:</h3>{{FILES}}"
                    "</body></html>"
                )

            page = content.replace("{{FILES}}", self.list_files_html())
            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            self.wfile.write(page.encode("utf-8"))
        else:
            file_path = os.path.join(SERVER_DIR, unquote(self.path.lstrip("/")))
            if os.path.isfile(file_path):
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Content-Disposition", f'attachment; filename="{os.path.basename(file_path)}"')
                self.send_header("Content-Length", str(os.path.getsize(file_path)))
                self.end_headers()
                with open(file_path, "rb") as f:
                    self.wfile.write(f.read())
            else:
                self.send_error(404, "File not found")

    def do_POST(self):
        content_type = self.headers.get('Content-Type', '')
        if 'multipart/form-data' in content_type:
            boundary = content_type.split("boundary=")[1].encode()
            content_length = int(self.headers.get('Content-Length'))
            body = self.rfile.read(content_length)
            parts = body.split(b'--' + boundary)
            for part in parts:
                if b'Content-Disposition' in part and b'filename="' in part:
                    disposition = part.split(b'\r\n')[1]
                    filename = disposition.split(b'filename="')[1].split(b'"')[0].decode()
                    file_data = part.split(b'\r\n\r\n', 1)[1].rsplit(b'\r\n',1)[0]
                    with open(os.path.join(SERVER_DIR, filename), 'wb') as f:
                        f.write(file_data)
                    print(f"📥 Uploaded: {filename}")
            self.send_response(303)
            self.send_header('Location', '/')
            self.end_headers()
        else:
            self.send_response(400)
            self.end_headers()
            self.wfile.write(b"Invalid upload")

    def list_files_html(self):
        items = os.listdir(SERVER_DIR)
        html = "<ul>"
        for item in items:
            # URL-encode the filename for the href while showing the raw name in the link text
            html += f'<li><a href="{quote(item)}">{item}</a></li>'
        html += "</ul>"
        return html

# --- Function to run server ---
def start_server():
    global server_instance
    Handler = UploadHandler
    httpd = ThreadedTCPServer(("", PORT), Handler)
    server_instance = httpd
    local_ip = get_local_ip()
    print("💾 Local File Server (QR + Upload + Forced Download + Multi-threaded)")
    print(f" -> On your laptop : http://localhost:{PORT}")
    print(f" -> On your phone  : http://{local_ip}:{PORT}\n")
    print_ascii_qr(f"http://{local_ip}:{PORT}")
    print(f"\n📂 Serving folder : {SERVER_DIR}\n")
    print("Press CTRL+C to stop server.\n")
    httpd.serve_forever()

def shutdown_server():
    """Shutdown the server if it's running"""
    global server_instance
    if server_instance:
        server_instance.shutdown()
        server_instance.server_close()
        print("Server shutdown complete.")

# Optional: allow standalone run
if __name__ == "__main__":
    start_server()
