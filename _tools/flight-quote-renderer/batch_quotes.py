#!/usr/bin/env python3
"""Batch-render Yurida branded quote images for every route in the live
YORIDA-FARE-DATA JSON on yoridatravel.com.

Usage:
  python3 batch_quotes.py OUT_DIR

Fetches the live JSON from the site, builds one PNG per route
(32 RUH->capitals fares + the routes[] entries), named {FROM}-{TO}.png.
Prices in the JSON are already selling prices (net + 30 SAR) - use as-is.
Requires: google-chrome headless, Noto Arabic fonts, render_quote.py and
assets/ next to this script.
"""
import datetime
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from render_quote import render  # noqa: E402

SITE = "https://www.yoridatravel.com/"
LOGO_CDN = "https://airlinesimgscdn.blob.core.windows.net/images/{}.png"

AIRLINE_AR = {
    "Saudi Arabian Airlines": "الخطوط السعودية",
    "Egyptair": "مصر للطيران",
    "Nile Air": "طيران النيل",
    "Nesma Airlines": "طيران نسما",
    "Gulf Air": "طيران الخليج",
    "Royal Jordanian": "الملكية الأردنية",
    "Flynas": "طيران ناس",
    "Flyadeal": "طيران أديل",
    "Emirates": "طيران الإمارات",
    "Etihad Airways": "طيران الاتحاد",
    "Qatar Airways": "الخطوط القطرية",
    "Turkish Airlines": "الخطوط التركية",
    "Air Arabia": "العربية للطيران",
    "Air Cairo": "إير كايرو",
    "Oman Air": "الطيران العماني",
    "Kuwait Airways": "الخطوط الكويتية",
    "Middle East Airlines": "طيران الشرق الأوسط",
    "Pegasus Airlines": "طيران بيجاسوس",
}

WEEKDAYS_AR = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]
MONTHS_AR = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
             "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def fetch_fares():
    html = urllib.request.urlopen(SITE, timeout=30).read().decode("utf-8")
    m = re.search(r'<script type="application/json" id="yorida-fares-data">(.*?)</script>', html, re.S)
    if not m:
        raise SystemExit("YORIDA-FARE-DATA JSON block not found on the site")
    return json.loads(m.group(1))


def date_ar(iso: str) -> str:
    d = datetime.date.fromisoformat(iso)
    return f"{WEEKDAYS_AR[d.weekday()]} {d.day} {MONTHS_AR[d.month - 1]} {d.year}"


def time_ar(t: str) -> str:
    t = t.strip()
    if t.upper().endswith("PM"):
        return t[:-2].strip() + " م"
    if t.upper().endswith("AM"):
        return t[:-2].strip() + " ص"
    return t


def dur_ar(minutes) -> str:
    minutes = int(minutes)
    h, m = divmod(minutes, 60)
    return f"{h}س {m:02d}د" if h else f"{m}د"


def stops_ar(n) -> str:
    n = int(n)
    return {0: "مباشرة", 1: "توقف واحد", 2: "توقفان"}.get(n, f"{n} توقفات")


def bag_ar(bag: str) -> str:
    b = (bag or "").lower()
    m = re.search(r"(\d+)\s*kg baggage allowance", b)
    if m:
        return f"{m.group(1)} كجم"
    m = re.search(r"(\d+)\s*kg up to (\d+) piece", b)
    if m:
        pieces = "قطعتان" if m.group(2) == "2" else f"{m.group(2)} قطع"
        return f"{m.group(1)} كجم · {pieces}"
    m = re.search(r"(\d+)\s*kg", b)
    if m:
        return f"{m.group(1)} كجم"
    return "حسب شركة الطيران"


def ensure_logo(iata: str):
    p = HERE / "assets" / f"{iata}.png"
    if not p.exists():
        try:
            urllib.request.urlretrieve(LOGO_CDN.format(iata), p)
        except Exception:
            if p.exists():
                p.unlink()


def build_quote(origin: dict, dest: dict) -> dict:
    flights = []
    for f in (dest.get("flights") or [])[:3]:
        iata = re.sub(r"[^A-Z]", "", f.get("fn", ""))[:2]
        ensure_logo(iata)
        arr = time_ar(f["arr"])
        arr_plus = bool(f.get("arr_date") and f.get("dep_date") and f["arr_date"] > f["dep_date"])
        flights.append({
            "airline_ar": AIRLINE_AR.get(f.get("air_en", ""), f.get("air_en", "")),
            "flight_no": re.sub(r"^([A-Z]+)(\d+)$", r"\1 \2", f.get("fn", "")),
            "logo": iata,
            "origin_code": origin["code"], "dest_code": dest["code"],
            "dep": time_ar(f["dep"]), "arr": arr, "arr_plus": arr_plus,
            "duration": dur_ar(f["dur_min"]), "stops": stops_ar(f["stops"]),
            "baggage": bag_ar(f.get("bag", "")), "price": f["price"],
        })
    return {
        "origin_ar": origin["ar"], "origin_code": origin["code"],
        "dest_ar": dest["ar"], "dest_code": dest["code"],
        "date_ar": date_ar(dest["date"]),
        "flights": flights,
    }


def main():
    out_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "/downloads/quote-images")
    out_dir.mkdir(parents=True, exist_ok=True)
    data = fetch_fares()
    routes = []
    origin = data["origin"]
    for f in data.get("fares", []):
        routes.append(({"code": origin["code"], "ar": origin["ar"]},
                       {"code": f["code"], "ar": f["ar"], "date": f["date"], "flights": f.get("flights")}))
    for r in data.get("routes", []):
        routes.append(({"code": r["from"], "ar": r["from_ar"]},
                       {"code": r["code"], "ar": r["ar"], "date": r["date"], "flights": r.get("flights")}))
    import os
    if os.environ.get("EXTRA_ROUTES") and os.path.exists(os.environ["EXTRA_ROUTES"]):
        for r in json.load(open(os.environ["EXTRA_ROUTES"])):
            routes.append(({"code": r["from"], "ar": r["from_ar"]},
                           {"code": r["code"], "ar": r["ar"], "date": r["date"], "flights": r.get("flights")}))
    ok = 0
    for origin_d, dest_d in routes:
        out = out_dir / f"{origin_d['code']}-{dest_d['code']}.png"
        if os.environ.get("SKIP_EXISTING") and out.exists():
            ok += 1; continue
        q = build_quote(origin_d, dest_d)
        render(q, str(out))
        ok += 1
        print(f"{ok}/{len(routes)} {out.name}")
    print(f"done: {ok} images in {out_dir}")


if __name__ == "__main__":
    main()
