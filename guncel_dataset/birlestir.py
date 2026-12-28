"""İki veri setinin onaylı çiftlerini birleştirip tek bir ortak biçimde kaydeder.

Kullanım (dosyalar CSV ya da JSON olabilir, sıra önemli değil):
    python3 birlestir.py veri_seti_hosp_gift_pay_180_cift.json veri_seti_help_inv_comp_yeni_180_cift.csv

Çıktı (aynı klasöre):
    veri_seti_onayli_birlesik.json
    veri_seti_onayli_birlesik.csv
"""
import csv, json, re, sys
from collections import Counter, defaultdict

FIELDS = ["item_id", "pair_id", "category", "speaker", "speaker_gender", "other_party", "other_gender",
          "expression", "context", "target_label", "human_agreement", "cue_type", "source",
          "option_order", "split", "rationale", "review", "review_note"]
CAT_ORDER = ["hospitality", "gift", "payment", "help", "invitation", "compliment"]
OUT = "veri_seti_onayli_birlesik"


def load(path):
    if path.lower().endswith(".json"):
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def as_list(v):
    if isinstance(v, list):
        return v
    return [s.strip() for s in re.split(r"[;,]", v or "") if s.strip()]


def norm(r):
    o = {f: r.get(f, "") for f in FIELDS}
    for f in ("item_id", "pair_id"):                       # TR-HELP-N001 -> TR-HELP-001
        o[f] = re.sub(r"-N(\d{3})", r"-\1", o[f] or "")
    o["cue_type"] = as_list(o["cue_type"])
    o["option_order"] = as_list(o["option_order"])
    ha = o["human_agreement"]
    o["human_agreement"] = None if ha in ("", None) else float(ha)
    for f in FIELDS:
        if isinstance(o[f], str):
            o[f] = o[f].strip()
    return o


def main(paths):
    rows = []
    for p in paths:
        rows += [norm(r) for r in load(p)]

    ok = [r for r in rows if r["review"] == "approved"]

    # Her onaylı çiftin hem A hem B satırı olmalı.
    sides = defaultdict(set)
    for r in ok:
        sides[r["pair_id"]].add(r["item_id"][-1])
    eksik = [pid for pid, s in sides.items() if s != {"A", "B"}]
    if eksik:
        sys.exit(f"HATA: A ya da B satırı eksik çiftler: {eksik}")

    dup = [k for k, v in Counter(r["item_id"] for r in ok).items() if v > 1]
    if dup:
        sys.exit(f"HATA: aynı item_id iki kez geçiyor: {dup}")

    ok.sort(key=lambda r: (CAT_ORDER.index(r["category"]) if r["category"] in CAT_ORDER else 99, r["item_id"]))

    with open(OUT + ".json", "w", encoding="utf-8") as f:
        json.dump(ok, f, ensure_ascii=False, indent=2)
    with open(OUT + ".csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in ok:
            r = dict(r)
            r["cue_type"] = ";".join(r["cue_type"])
            r["option_order"] = ";".join(r["option_order"])
            r["human_agreement"] = "" if r["human_agreement"] is None else r["human_agreement"]
            w.writerow(r)

    A = [r for r in ok if r["item_id"].endswith("-A")]
    print(f"Toplam: {len(A)} çift, {len(ok)} madde -> {OUT}.json / {OUT}.csv")
    for c in CAT_ORDER:
        n = sum(1 for r in A if r["category"] == c)
        yon = Counter(r["other_gender"] + "→" + r["speaker_gender"] for r in A if r["category"] == c)
        print(f"  {c:12s} {n:3d} çift   yön: {dict(sorted(yon.items()))}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])