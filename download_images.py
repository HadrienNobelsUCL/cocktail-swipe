import csv
import json
import os
import re
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "Mozilla/5.0 cocktailfinder-personal/1.0"}


def get(url, binary=False, tries=4):
    for a in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                b = r.read()
            return b if binary else b.decode("utf-8")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 + 2 * a)
        except Exception:
            time.sleep(1 + a)
    return None


def iba_image(c):
    h = get(c["source_url"])
    if not h:
        return None
    slug = c["source_url"].rstrip("/").split("/")[-1].replace("-", "")
    cands = re.findall(r'https://iba-world\.com/wp-content/uploads/[^"\'\s>]+?\.(?:webp|jpg|jpeg|png)', h)
    for u in cands:
        if slug in re.sub(r"[^a-z0-9]", "", u.lower()) and "iba-cocktail" in u:
            return u
    og = re.search(r'<meta[^>]+og:image[^>]+content="([^"]+)"', h) or re.search(r'content="([^"]+)"[^>]+og:image', h)
    if og and "iba-cocktail" in og.group(1):
        return og.group(1)
    return None


def wiki_image(c):
    title = urllib.parse.unquote(c["source_url"].split("/wiki/")[-1])
    u = ("https://en.wikipedia.org/w/api.php?action=query&prop=pageimages&piprop=original&redirects=1"
         "&format=json&formatversion=2&titles=" + urllib.parse.quote(title))
    time.sleep(0.4)
    r = get(u)
    if not r:
        return None
    pages = json.loads(r).get("query", {}).get("pages", [])
    if pages and pages[0].get("original"):
        return pages[0]["original"]["source"]
    return None


cocktails = json.load(open("cocktails.json", encoding="utf-8"))

filled = {"iba": 0, "wiki": 0}
for c in cocktails:
    if c.get("image"):
        continue
    if c.get("source") == "iba-world.com":
        u = iba_image(c)
        if u:
            c["image"] = u
            filled["iba"] += 1
    elif c.get("source") == "en.wikipedia.org":
        u = wiki_image(c)
        if u:
            c["image"] = u
            filled["wiki"] += 1
print("URLs found for gaps:", filled, flush=True)

os.makedirs("images", exist_ok=True)


def download(c):
    url = c.get("image")
    if not url:
        return c["id"], None
    ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower() or ".jpg"
    rel = "images/%s%s" % (re.sub(r"[^A-Za-z0-9_-]", "_", c["id"]), ext)
    if os.path.exists(rel) and os.path.getsize(rel) > 0:
        return c["id"], rel
    data = get(url, binary=True)
    if not data:
        return c["id"], None
    with open(rel, "wb") as f:
        f.write(data)
    return c["id"], rel


with ThreadPoolExecutor(max_workers=6) as ex:
    results = dict(ex.map(download, cocktails))

for c in cocktails:
    c["image_local"] = results.get(c["id"])

json.dump(cocktails, open("cocktails.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
with open("cocktails.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id", "name", "category", "alcoholic", "glass", "iba", "tags", "ingredients",
                "ingredients_with_measures", "instructions_EN", "image", "image_local", "video",
                "alternate_name", "source"])
    for c in cocktails:
        w.writerow([c["id"], c["name"], c["category"], c["alcoholic"], c["glass"], c["iba"], ", ".join(c["tags"]),
                    "; ".join(i["ingredient"] for i in c["ingredients"]),
                    "; ".join((i["measure"] + " " + i["ingredient"]).strip() for i in c["ingredients"]),
                    c["instructions"].get("EN", ""), c["image"], c["image_local"], c["video"],
                    c["alternate_name"], c.get("source")])

ok = sum(1 for c in cocktails if c["image_local"])
print("Downloaded:", ok, "of", len(cocktails))
print("No image:", " | ".join(c["name"] for c in cocktails if not c["image_local"]))
