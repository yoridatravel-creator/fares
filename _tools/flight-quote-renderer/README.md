# Yurida flight-quote image renderer

Renders a branded Arabic RTL flight-results image (PNG) Ahmed forwards to customers
who ask for quotes. Prices are HIS selling prices: portal net + 30 SAR, never the net.

## Files
- `render_quote.py` — the renderer (Python stdlib only)
- `assets/yorida-logo.png` — Yurida logo (from yoridatravel.com)
- `assets/<IATA>.png` — airline logos, 120x120, from the TicketFactory CDN
  pattern `https://airlinesimgscdn.blob.core.windows.net/images/<IATA>.png`.
  Download any new airline logo into `assets/` once and it is reused forever.

## Recipe for a new customer quote
1. Acquire a cloud browser lease (config with the saved ticketfactory login),
   open `https://b2b.ticketfactory.sa/booking/flights`, search the customer's
   route + date (one way/round trip, economy). Results are listed cheapest first.
   Direct URL also works:
   `/booking/flights/results?from=RUH&to=CAI&depart=YYYY-MM-DD&trip=SIN&class=ECO&adults=1&children=0&infants=0`
   The "Show Price Calender" button on the results page reveals the 7-day price
   strip around the selected date (cheapest-day checks).
2. Take the top 3 sensible options (prefer direct). Per flight record:
   airline Arabic name, flight number, IATA code (for logo), departure/arrival
   times EXACTLY as shown, duration, stops, checked baggage (hover the "Baggage"
   label for the tooltip, or click "View Fares" for cabin + checked + refund terms),
   and the SAR price shown (Economy Basic / lowest fare).
3. Add +30 SAR to each price (integer). Never show the portal net.
4. Write a JSON file (shape documented in render_quote.py docstring), then:
   `python3 render_quote.py quote.json out.png`
   Requires google-chrome headless and Noto Arabic fonts (both present in the workspace).
5. Inspect the PNG visually before sending (RTL, clipped text, correct prices).

## Sample
`yorida-quote-ruh-cai-dec14.png` — RUH→CAI, Mon Dec 14 2026 (cheapest December day,
SAR 405 net; tied with Fri Dec 18), built Dec 1 2026 from a live portal search.

## Batch mode (WhatsApp quote bot, daily refresh)
`batch_quotes.py OUT_DIR` fetches the live YORIDA-FARE-DATA JSON from
yoridatravel.com itself and renders one PNG per route (`{FROM}-{TO}.png`):
the 32 RUH->capitals fares plus every entry in the JSON's routes[] array
(currently CAI->JED/TUU/ELQ/DMM/MED and JED/TUU/DMM/MED->CAI = 41 total).
It uses the JSON's own price (already net+30) and cheapest-day date, renders up
to 3 flight cards per route from the JSON's flights[] (times/duration/stops/
baggage converted to Arabic), auto-downloads any missing airline logo into
assets/, and marks overnight arrivals with a small +1 next to the arrival time.
Daily flow: refresh the site's JSON first, then run `python3 batch_quotes.py <outdir>`.
Nothing is published to the site by these scripts.
