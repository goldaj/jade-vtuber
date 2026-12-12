"""Open the local Jade review scene and serve it until the operator closes the console."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import webbrowser


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=root)) as server:
        url = f"http://127.0.0.1:{server.server_port}/viewer/"
        print(f"Atelier Jade 3D : {url}\nCtrl+C ferme le serveur.", flush=True)
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
