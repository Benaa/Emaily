"""Start the Windows demo or reuse an already running instance."""
import urllib.request
import webbrowser
from werkzeug.serving import make_server
from app import app

url="http://127.0.0.1:5097/"
try:
    with urllib.request.urlopen(url,timeout=2) as response:
        if b"<title>Workflow emailu" not in response.read(1024):
            raise RuntimeError("Port 5097 je obsazen.")
except OSError:
    server=make_server("127.0.0.1",5097,app,threaded=True)
    webbrowser.open(url)
    print("Emaily:",url)
    server.serve_forever()
else:
    webbrowser.open(url)
