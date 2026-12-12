import csv
import json
import string
import time
import urllib.parse
import urllib.request

BASE = "https://www.thecocktaildb.com/api/json/v1/1/"


def get(endpoint):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(BASE + endpoint, timeout=30) as r:
                body = r.read().decode("utf-8")
            return json.loads(body) if body.strip() else {}
        except Exception:
            time.sleep(1 + attempt)
    return {}


raw = {}


def add(drinks):
    for d in drinks or []:
        raw[d["idDrink"]] = d


# 1. Full details via search by first letter / digit
for ch in string.ascii_lowercase + string.digits:
    add(get("search.php?f=" + ch).get("drinks"))

# 2. Catch drinks missed by the search through filter lists, then look them up
ids = set()
lists = {"c": "list.php?c=list", "g": "list.php?g=list", "i": "list.php?i=list", "a": "list.php?a=list"}
for key, ep in lists.items():
    values = get(ep).get("drinks") or []
    for v in values:
        val = list(v.values())[0]
        res = get("filter.php?%s=%s" % (key, urllib.parse.quote(val)))
        for d in res.get("drinks") or []:
            ids.add(d["idDrink"])
for i in sorted(ids - set(raw)):
    add(get("lookup.php?i=" + i).get("drinks"))

# 3. Structured output
cocktails = []
for d in sorted(raw.values(), key=lambda x: x["strDrink"].lower()):
    ingredients = []
    for n in range(1, 16):
        ing = (d.get("strIngredient%d" % n) or "").strip()
        if ing:
            ingredients.append({"ingredient": ing, "measure": (d.get("strMeasure%d" % n) or "").strip()})
    entry = {
        "id": d["idDrink"],
        "name": d["strDrink"],
        "alternate_name": d.get("strDrinkAlternate"),
        "tags": [t.strip() for t in (d.get("strTags") or "").split(",") if t.strip()],
        "category": d.get("strCategory"),
        "iba": d.get("strIBA"),
        "alcoholic": d.get("strAlcoholic"),
        "glass": d.get("strGlass"),
        "instructions": {k[len("strInstructions"):] or "EN": v for k, v in d.items() if k.startswith("strInstructions") and v},
        "ingredients": ingredients,
        "image": d.get("strDrinkThumb"),
        "video": d.get("strVideo"),
        "image_source": d.get("strImageSource"),
        "image_attribution": d.get("strImageAttribution"),
        "creative_commons_confirmed": d.get("strCreativeCommonsConfirmed"),
        "date_modified": d.get("dateModified"),
    }
    cocktails.append(entry)

with open("cocktails.json", "w", encoding="utf-8") as f:
    json.dump(cocktails, f, ensure_ascii=False, indent=2)

with open("cocktails.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id", "name", "category", "alcoholic", "glass", "iba", "tags",
                "ingredients", "ingredients_with_measures", "instructions_EN",
                "image", "video", "alternate_name"])
    for c in cocktails:
        w.writerow([
            c["id"], c["name"], c["category"], c["alcoholic"], c["glass"], c["iba"],
            ", ".join(c["tags"]),
            "; ".join(i["ingredient"] for i in c["ingredients"]),
            "; ".join((i["measure"] + " " + i["ingredient"]).strip() for i in c["ingredients"]),
            c["instructions"].get("EN", ""),
            c["image"], c["video"], c["alternate_name"],
        ])

print("Cocktails saved:", len(cocktails))
