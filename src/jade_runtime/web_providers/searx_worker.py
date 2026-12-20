"""Idle-bounded SearXNG via its local WSGI interface. No listening port."""
import contextlib
import json
import os
import secrets
import select
import sys


def main():
    os.environ["SEARXNG_SECRET"] = secrets.token_urlsafe(34)
    with contextlib.redirect_stdout(sys.stderr):
        from searx.webapp import app
    while select.select([sys.stdin], [], [], 100)[0]:
        raw = sys.stdin.readline()
        if not raw:
            break
        request = json.loads(raw)
        with contextlib.redirect_stdout(sys.stderr):
            with app.test_client() as client:
                response = client.get("/search", query_string={
                    "q": request["q"], "format": "json", "language": "fr"},
                    headers={"X-Real-IP": "127.0.0.1"})
                if response.status_code != 200:
                    raise RuntimeError("local SearXNG unavailable")
                data = response.get_json()
        print(json.dumps({"results": data["results"][:12],
                          "unresponsive_engines": bool(data.get("unresponsive_engines"))}), flush=True)


if __name__ == "__main__":
    main()
