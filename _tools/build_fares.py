import json,re,sys,urllib.request,os
BASE=os.environ.get("FARES_BASE","https://yoridatravel-creator.github.io/fares")
OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True)
html=urllib.request.urlopen("https://www.yoridatravel.com/",timeout=30).read().decode()
d=json.loads(re.search(r'<script type="application/json" id="yorida-fares-data">(.*?)</script>',html,re.S).group(1))
o=d["origin"]; upd=d.get("updated"); items=[]
for f in d["fares"]:
    items.append((o["code"],o["ar"],f["code"],f["ar"],f["price"],f["date"],f.get("day_prices")))
for r in d.get("routes",[]):
    items.append((r["from"],r["from_ar"],r["code"],r["ar"],r["price"],r["date"],r.get("day_prices")))
if os.environ.get("EXTRA_ROUTES") and os.path.exists(os.environ["EXTRA_ROUTES"]):
    for r in json.load(open(os.environ["EXTRA_ROUTES"])):
        items.append((r["from"],r["from_ar"],r["code"],r["ar"],r["price"],r["date"],r.get("day_prices")))
idx=[]
XTRA=json.load(open(os.environ["DATES_EXTRA"])) if os.environ.get("DATES_EXTRA") and os.path.exists(os.environ["DATES_EXTRA"]) else {}
for fc,fa,tc,ta,p,dt,dp in items:
    e={"from":fc,"to":tc,"from_ar":fa,"to_ar":ta,"price":p,"date":dt,"image":f"{BASE}/img/{fc}-{tc}.png","updated":upd,"fresh":True}
    dm={k:v for k,v in sorted((dp or {}).items()) if v}
    dm.update({k:v for k,v in XTRA.get(f"{fc}-{tc}",{}).items() if v and k not in dm})
    dm=dict(sorted(dm.items()))
    if dm and dt in dm: dm[dt]=p
    full=dict(e)
    if dm: full["dates"]=dm; full["dates_from"]=min(dm); full["dates_to"]=max(dm)
    json.dump(full,open(f"{OUT}/{fc}-{tc}.json","w"),ensure_ascii=False,indent=1); idx.append(e)
json.dump({"updated":upd,"currency":"SAR","count":len(idx),"routes":idx},open(f"{OUT}/index.json","w"),ensure_ascii=False,indent=1)
print(len(idx),upd)
