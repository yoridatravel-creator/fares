#!/usr/bin/env python3
"""Render a branded Yurida Travel flight-quote image (Arabic RTL, selling prices in SAR).

Usage:
  python3 render_quote.py quote.json out.png

quote.json shape:
{
  "origin_ar": "الرياض", "origin_code": "RUH",
  "dest_ar": "القاهرة",   "dest_code": "CAI",
  "date_ar": "الاثنين 14 ديسمبر 2026",
  "flights": [
    {"airline_ar": "طيران النيل", "flight_no": "NP 252", "logo": "NP",
     "dep": "16:10", "arr": "18:20", "duration": "3س 10د",
     "stops": "مباشرة", "baggage": "30 كجم", "price": 435}
  ]
}
price = portal net + 30 SAR (integer). Never put the net in the image.
logo = IATA airline code; the renderer embeds assets/<CODE>.png if present.
"""
import base64
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ASSETS = Path(__file__).parent / "assets"
WHATSAPP = "966920003242"

NAVY = "#0A2540"
BLUE = "#1B6FB8"
LIGHT = "#EAF3FB"
ORANGE = "#FF6B35"


def b64(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()


def esc(s) -> str:
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def flight_card(f: dict) -> str:
    logo_file = ASSETS / f"{f.get('logo', '')}.png"
    logo_html = (
        f'<img src="{b64(logo_file)}" style="width:52px;height:52px;object-fit:contain">'
        if logo_file.exists()
        else f'<div style="width:52px;height:52px;border-radius:12px;background:{LIGHT};display:flex;align-items:center;justify-content:center;font-weight:700;color:{NAVY}">{esc(f.get("logo", ""))}</div>'
    )
    cabin = f.get("cabin", "")
    bag = esc(f["baggage"]) + (f" + {esc(cabin)} كابينة" if cabin else "")
    return f"""
    <div class="card">
      <div class="airline">
        {logo_html}
        <div>
          <div class="airline-name">{esc(f['airline_ar'])}</div>
          <div class="flight-no">{esc(f['flight_no'])}</div>
        </div>
      </div>
      <div class="times">
        <div class="time-block">
          <div class="time">{esc(f['dep'])}</div>
          <div class="code">{esc(f.get('origin_code',''))}</div>
        </div>
        <div class="mid">
          <div class="duration">{esc(f['duration'])}</div>
          <div class="line"><span class="dot"></span><span class="rule"></span><span class="plane">✈</span><span class="rule"></span><span class="dot"></span></div>
          <div class="stops">{esc(f['stops'])}</div>
        </div>
        <div class="time-block">
          <div class="time">{esc(f['arr'])}{'<span class="plus1">+1</span>' if f.get('arr_plus') else ''}</div>
          <div class="code">{esc(f.get('dest_code',''))}</div>
        </div>
      </div>
      <div class="bag"><span class="bag-label">الأمتعة</span>{bag}</div>
      <div class="price-block">
        <div class="price">{esc(f['price'])}<span class="cur"> ريال</span></div>
        <div class="per">للفرد · شامل الضريبة</div>
      </div>
    </div>"""


def render(data: dict, out: str) -> None:
    logo = b64(ASSETS / "yorida-logo.png")
    cards = "\n".join(flight_card(f) for f in data["flights"])
    n = len(data["flights"])
    height = 265 + n * 182
    html = f"""<!DOCTYPE html>
<html dir="rtl" lang="ar">
<head><meta charset="utf-8">
<style>
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  body {{ font-family:'Noto Sans Arabic','Noto Kufi Arabic',sans-serif; background:#F2F6FA; width:880px; padding:22px; }}
  .header {{ background:linear-gradient(135deg,{NAVY},{BLUE}); border-radius:20px; padding:20px 26px; display:flex; align-items:center; justify-content:space-between; }}
  .header img {{ height:52px; background:#fff; border-radius:12px; padding:6px 12px; }}
  .route {{ color:#fff; }}
  .route h1 {{ font-size:26px; font-weight:800; }}
  .route .date {{ font-size:15px; opacity:.9; margin-top:4px; }}
  .sub {{ color:{NAVY}; font-size:14px; margin:14px 6px 10px; font-weight:600; }}
  .card {{ background:#fff; border-radius:18px; padding:18px 22px; margin-bottom:14px; display:flex; align-items:center; gap:18px; box-shadow:0 2px 8px rgba(10,37,64,.07); }}
  .airline {{ display:flex; align-items:center; gap:10px; width:190px; flex-shrink:0; }}
  .airline-name {{ font-size:15px; font-weight:700; color:{NAVY}; }}
  .flight-no {{ font-size:13px; color:#6b7a8d; direction:ltr; text-align:right; }}
  .times {{ display:flex; align-items:center; gap:14px; flex:1; }}
  .time-block {{ text-align:center; min-width:64px; }}
  .time {{ font-size:22px; font-weight:800; color:{NAVY}; direction:ltr; }}
  .code {{ font-size:13px; color:#6b7a8d; font-weight:600; }}
  .plus1 {{ font-size:12px; color:{ORANGE}; font-weight:700; vertical-align:super; }}
  .mid {{ flex:1; text-align:center; }}
  .duration {{ font-size:13px; color:{NAVY}; font-weight:600; }}
  .line {{ display:flex; align-items:center; gap:4px; margin:3px 0; }}
  .rule {{ flex:1; height:2px; background:{BLUE}; opacity:.35; }}
  .dot {{ width:7px; height:7px; border-radius:50%; background:{ORANGE}; }}
  .plane {{ color:{ORANGE}; font-size:15px; transform:scaleX(-1); }}
  .stops {{ font-size:12px; color:#1c7a3d; font-weight:700; }}
  .bag {{ font-size:13px; color:{NAVY}; background:{LIGHT}; border-radius:10px; padding:8px 12px; white-space:nowrap; font-weight:600; }}
  .bag-label {{ color:{BLUE}; font-size:11px; display:block; font-weight:700; }}
  .price-block {{ text-align:center; min-width:110px; flex-shrink:0; border-right:2px dashed #d8e3ee; padding-right:16px; }}
  .price {{ font-size:24px; font-weight:800; color:{ORANGE}; direction:ltr; }}
  .cur {{ font-size:15px; font-weight:700; }}
  .per {{ font-size:11.5px; color:#6b7a8d; margin-top:2px; }}
  .footer {{ background:{NAVY}; border-radius:16px; padding:16px 24px; display:flex; align-items:center; justify-content:space-between; }}
  .footer .cta {{ color:#fff; font-size:17px; font-weight:700; }}
  .footer .wa {{ direction:ltr; color:#7BE0A8; font-size:19px; font-weight:800; }}
  .note {{ text-align:center; font-size:12px; color:#8494a7; margin-top:10px; }}
</style></head>
<body>
  <div class="header">
    <img src="{logo}">
    <div class="route">
      <h1>{esc(data['origin_ar'])} ← {esc(data['dest_ar'])}</h1>
      <div class="date">{esc(data['date_ar'])} · ذهاب فقط · درجة اقتصادية</div>
    </div>
  </div>
  <div class="sub">الرحلات المتاحة ({n}) — الأسعار بالريال السعودي</div>
  {cards}
  <div class="footer">
    <div class="cta">للحجز والاستفسار واتساب</div>
    <div class="wa">{WHATSAPP}</div>
  </div>
  <div class="note">الأسعار والمقاعد متاحة وقت إصدار هذا العرض وقد تتغير حتى تأكيد الحجز.</div>
</body></html>"""
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as t:
        t.write(html)
        tmp = t.name
    subprocess.run(
        [
            "google-chrome", "--headless=new", "--disable-gpu", "--no-sandbox",
            f"--screenshot={out}", f"--window-size=924,{height}",
            "--hide-scrollbars", "--force-device-scale-factor=2",
            f"file://{tmp}",
        ],
        check=True, capture_output=True,
    )
    Path(tmp).unlink()


if __name__ == "__main__":
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    render(data, sys.argv[2])
    print(sys.argv[2])
