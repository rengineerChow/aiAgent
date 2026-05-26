import http.server
import os
from pathlib import Path

PORT = int(os.environ.get("HTTP_PORT", "8888"))
REPORTS_DIR = Path(__file__).parent / "reports"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(REPORTS_DIR), **kwargs)

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    with http.server.HTTPServer(("0.0.0.0", PORT), QuietHandler) as httpd:
        print(f"[HTTP] 0.0.0.0:{PORT} → {REPORTS_DIR}")
        httpd.serve_forever()
