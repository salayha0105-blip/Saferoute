import json, urllib.request, urllib.parse
q = """[out:json][timeout:60];
(nwr["shop"]["name"](31.5055,74.3385,31.5225,74.3575);
 nwr["amenity"~"cafe|restaurant|fast_food|bank|pharmacy|fuel|marketplace|ice_cream|atm"]["name"](31.5055,74.3385,31.5225,74.3575););
out center tags;"""
import time
d = None
urls = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter",
        "https://maps.mail.ru/osm/tools/overpass/api/interpreter", "https://overpass.kumi.systems/api/interpreter"] * 3
for url in urls:
    time.sleep(5)
    try:
        req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": q}).encode(), headers={"User-Agent": "student-project"})
        d = json.load(urllib.request.urlopen(req, timeout=120)); break
    except Exception as e:
        print(url, e)
out = []
for e in d["elements"]:
    t = e.get("tags", {})
    lat = e.get("lat", e.get("center", {}).get("lat")); lon = e.get("lon", e.get("center", {}).get("lon"))
    out.append({"kind": t.get("shop") and "shop:" + t["shop"] or t.get("amenity"), "name": t["name"], "name_en": t.get("name:en", ""), "lat": lat, "lon": lon})
json.dump(out, open("data/shops.json", "w"), indent=1, ensure_ascii=False)
print(len(out))
