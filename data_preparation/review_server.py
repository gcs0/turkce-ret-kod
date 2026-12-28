"""Local review site for the pair datasets.

Run:  python data_preparation/review_server.py   then open http://localhost:8765
Two datasets can be reviewed (picked from the dropdown on the page):
  hgp  veri_seti_hosp_gift_pay_180_cift.json  -> decision goes into a `review` field on each item
  ana  veri_seti_180_cift.csv                 -> decision goes into the `review` column
Both A and B items of a pair get the same value: approved / rejected / empty.
For hgp, Claude's pre-review suggestions are read from data_preparation/on_inceleme_hgp.json (read-only).
"""
import csv, json, os, re, tempfile, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PAGE = os.path.join(HERE, "review.html")
PORT = int(os.environ.get("REVIEW_PORT", "8765"))
COL = "review"
VALID = {"approved", "rejected", ""}
lock = threading.Lock()

DATASETS = {
    "hgp": {"label": "HOSP / GIFT / PAY", "kind": "json",
            "path": os.path.join(ROOT, "veri_seti_hosp_gift_pay_180_cift.json"),
            "flags": os.path.join(HERE, "on_inceleme_hgp.json")},
    "ana": {"label": "HELP / INV / COMP", "kind": "csv",
            "path": os.environ.get("REVIEW_CSV") or os.path.join(ROOT, "veri_seti_180_cift.csv")},
}
DEFAULT_DS = "hgp"


def atomic_write(path, write):
    # write to a temp file first, then swap, so a crash never leaves a half-written file
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(path)), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8" if path.endswith(".json") else "utf-8-sig", newline="") as f:
            write(f)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


# ---------- CSV dataset (HELP / INV / COMP) ----------
def csv_read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fields = list(reader.fieldnames)
        rows = list(reader)
    if COL not in fields:
        fields.append(COL)
        for r in rows:
            r[COL] = ""
    return fields, rows


def csv_pairs(ds):
    _, rows = csv_read(ds["path"])
    pairs = {}
    for r in rows:
        p = pairs.setdefault(r["pair_id"], {
            "pair_id": r["pair_id"], "category": r["category"], "cue_type": [r["cue_type"]],
            "expression": r["expression"], "review": r.get(COL, ""), "items": []})
        p["items"].append({"side": r["item_id"][-1], "context": r["context"], "label": r["target_label"]})
    return {"pairs": list(pairs.values()), "notes": []}


def csv_set(ds, pid, status):
    fields, rows = csv_read(ds["path"])
    hit = 0
    for r in rows:
        if r["pair_id"] == pid:
            r[COL] = status
            hit += 1
    if hit:
        def w(f):
            dw = csv.DictWriter(f, fieldnames=fields)
            dw.writeheader()
            dw.writerows(rows)
        atomic_write(ds["path"], w)
    return hit


# ---------- JSON dataset (HOSP / GIFT / PAY) ----------
def json_read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def json_pairs(ds):
    items = json_read(ds["path"])
    flags = json_read(ds["flags"]) if os.path.exists(ds["flags"]) else {}
    fl = flags.get("pairs", {})
    names = flags.get("arapca_farsca_isimler", [])
    name_re = re.compile(r"(?<!\w)(" + "|".join(map(re.escape, names)) + r")(?!\w)") if names else None
    pairs = {}
    for it in items:
        pid = it["pair_id"]
        p = pairs.get(pid)
        if p is None:
            f = fl.get(pid, {})
            p = pairs[pid] = {
                "pair_id": pid, "category": it["category"], "cue_type": it.get("cue_type") or [],
                "expression": it["expression"], "speaker": it.get("speaker", ""),
                "other_party": it.get("other_party", ""), "review": it.get(COL) or "",
                "flag": f.get("flag", ""), "flag_reason": f.get("neden", ""), "names": [], "items": []}
        p["items"].append({"side": it["item_id"][-1], "context": it["context"],
                           "label": it["target_label"], "rationale": it.get("rationale", "")})
        if name_re:
            # only the speaker / other-party fields: context text also has words like "Ramazan" (the month)
            text = " ".join([it.get("speaker", ""), it.get("other_party", "")])
            for m in name_re.findall(text):
                if m not in p["names"]:
                    p["names"].append(m)
    return {"pairs": list(pairs.values()), "notes": flags.get("genel", [])}


def json_set(ds, pid, status):
    items = json_read(ds["path"])
    hit = 0
    for it in items:
        if it["pair_id"] == pid:
            it[COL] = status
            hit += 1
    if hit:
        atomic_write(ds["path"], lambda f: f.write(json.dumps(items, ensure_ascii=False, indent=2)))
    return hit


HANDLERS = {"csv": (csv_pairs, csv_set), "json": (json_pairs, json_set)}


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _json(self, code, obj):
        self._send(code, json.dumps(obj, ensure_ascii=False))

    def do_GET(self):
        u = urlparse(self.path)
        if u.path in ("/", "/index.html"):
            with open(PAGE, "rb") as f:
                return self._send(200, f.read(), "text/html; charset=utf-8")
        if u.path == "/api/datasets":
            return self._json(200, {"default": DEFAULT_DS,
                                    "datasets": [{"id": k, "label": v["label"]} for k, v in DATASETS.items()]})
        if u.path == "/api/pairs":
            key = parse_qs(u.query).get("ds", [DEFAULT_DS])[0]
            ds = DATASETS.get(key)
            if not ds:
                return self._json(404, {"error": "unknown dataset"})
            return self._json(200, HANDLERS[ds["kind"]][0](ds))
        self._json(404, {"error": "not found"})

    def do_POST(self):
        if urlparse(self.path).path != "/api/review":
            return self._json(404, {"error": "not found"})
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            ds = DATASETS[body.get("ds") or DEFAULT_DS]
            pid, status = body["pair_id"], body["review"]
            if status not in VALID:
                raise ValueError("bad review value")
        except (KeyError, ValueError, json.JSONDecodeError) as e:
            return self._json(400, {"error": str(e)})
        with lock:
            try:
                hit = HANDLERS[ds["kind"]][1](ds, pid, status)
            except PermissionError:
                return self._json(409, {"error": "dosya kilitli (başka bir programda açık olabilir)"})
        if not hit:
            return self._json(404, {"error": "unknown pair"})
        self._json(200, {"ok": True, "pair_id": pid, "review": status})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print(f"Review site: http://localhost:{PORT}")
    for k, v in DATASETS.items():
        print(f"  {k}: {os.path.abspath(v['path'])}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
