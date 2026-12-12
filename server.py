"""Cocktail Swipe server (stdlib only). Run: python server.py [port]"""
import json, os, random, sys, threading, mimetypes
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, unquote

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(ROOT, "votes.json")
LOCK = threading.Lock()

with open(os.path.join(ROOT, "cocktails.json"), encoding="utf-8") as f:
    RAW = json.load(f)

COCKTAILS = {}
for c in RAW:
    instr = c.get("instructions") or {}
    COCKTAILS[str(c["id"])] = {
        "id": str(c["id"]),
        "name": c["name"],
        "image": c.get("image_local"),
        "ingredients": c.get("ingredients") or [],
        "base_alcohol": c.get("base_alcohol") or "Unknown",
        "difficulty": c.get("difficulty"),
        "glass": c.get("glass"),
        "instructions": instr.get("EN") or next(iter(instr.values()), "") if isinstance(instr, dict) else "",
    }


def load():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save(d):
    tmp = DATA_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, DATA_FILE)


def user_entry(d, name):
    return d.setdefault(name, {"likes": [], "dislikes": []})


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        p = u.path
        if p == "/api/users":
            with LOCK:
                return self.send(200, sorted(load().keys()))
        if p == "/api/next":
            with LOCK:
                e = user_entry(load(), q.get("user", ""))
            seen = set(e["likes"]) | set(e["dislikes"])
            left = [c for i, c in COCKTAILS.items() if i not in seen]
            if not left:
                return self.send(200, {"done": True, "remaining": 0})
            # a small queue so the client can preload next cards
            picks = random.sample(left, min(3, len(left)))
            return self.send(200, {"cocktails": picks, "remaining": len(left)})
        if p == "/api/me":
            with LOCK:
                e = user_entry(load(), q.get("user", ""))
            return self.send(200, {
                "likes": [COCKTAILS[i] for i in e["likes"] if i in COCKTAILS],
                "dislikes": [COCKTAILS[i] for i in e["dislikes"] if i in COCKTAILS],
                "total": len(COCKTAILS)})
        if p == "/api/common":
            with LOCK:
                d = load()
            a = set(user_entry(d, q.get("user", ""))["likes"])
            b = set(d.get(q.get("friend", ""), {"likes": []})["likes"])
            return self.send(200, {
                "common": [COCKTAILS[i] for i in a & b if i in COCKTAILS],
                "friend_likes": len(b)})
        if p.startswith("/images/"):
            fp = os.path.normpath(os.path.join(ROOT, unquote(p.lstrip("/"))))
            if fp.startswith(os.path.join(ROOT, "images")) and os.path.isfile(fp):
                with open(fp, "rb") as f:
                    return self.send(200, f.read(), mimetypes.guess_type(fp)[0] or "image/jpeg")
            return self.send(404, {"error": "not found"})
        if p in ("/", "/index.html"):
            p = "/index.html"
        fp = os.path.normpath(os.path.join(ROOT, "app", unquote(p.lstrip("/"))))
        if fp.startswith(os.path.join(ROOT, "app")) and os.path.isfile(fp):
            with open(fp, "rb") as f:
                ctype = {".webmanifest": "application/manifest+json", ".html": "text/html; charset=utf-8"}.get(
                    os.path.splitext(fp)[1], mimetypes.guess_type(fp)[0] or "application/octet-stream")
                return self.send(200, f.read(), ctype)
        self.send(404, {"error": "not found"})

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n) or b"{}")
        if self.path == "/api/login":
            name = str(body.get("name", "")).strip()[:30]
            if not name:
                return self.send(400, {"error": "name required"})
            with LOCK:
                d = load(); user_entry(d, name); save(d)
            return self.send(200, {"name": name})
        if self.path == "/api/vote":
            name, cid, vote = body.get("user"), str(body.get("id")), body.get("vote")
            if cid not in COCKTAILS or vote not in ("like", "dislike", "none"):
                return self.send(400, {"error": "bad request"})
            with LOCK:
                d = load(); e = user_entry(d, name)
                for k in ("likes", "dislikes"):
                    if cid in e[k]:
                        e[k].remove(cid)
                if vote != "none":
                    e[vote + "s"].append(cid)
                save(d)
                matches = sorted(u for u, v in d.items()
                                 if vote == "like" and u != name and cid in v["likes"])
            return self.send(200, {"ok": True, "matches": matches})
        self.send(404, {"error": "not found"})


def lan_ip():
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "<your-pc-ip>"
    finally:
        s.close()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print("Cocktail Swipe is running.")
    print(f"  On this PC:      http://localhost:{port}")
    print(f"  Friends (same Wi-Fi): http://{lan_ip()}:{port}")
    ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()
