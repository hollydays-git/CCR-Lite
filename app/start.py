"""Start Streamlit when installed, otherwise serve the bundled offline replay locally."""
import functools
import http.server
from importlib.util import find_spec
from pathlib import Path
import subprocess
import sys

root=Path(__file__).resolve().parents[1]
if find_spec("streamlit"):
    sys.exit(subprocess.call([sys.executable,"-m","streamlit","run",str(root/"app/main.py"),"--server.address=127.0.0.1","--server.headless=true","--browser.gatherUsageStats=false"]))
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=root/"app/offline")
print("Archived replay at http://127.0.0.1:8501 · Ctrl-C to stop. Install requirements-demo.txt for live Streamlit.",flush=True)
with http.server.ThreadingHTTPServer(("127.0.0.1",8501),handler) as server:
    server.serve_forever()
