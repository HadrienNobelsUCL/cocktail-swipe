import csv
import html
import json
import re
import urllib.request

SLUGS = """brandy-crusta canchanchara cardinale chartreuse-swizzle corpse-reviver-2 dons-special-daiquiri
fernandito garibaldi grand-margarita hanky-panky iba-tiki illegal jungle-bird missionarys-downfall
naked-and-famous paper-plane pisco-punch rabo-de-galo remember-the-maine sex-on-the-beach sherry-cobbler
south-side spicy-fifty suffering-bastard three-dots-and-a-dash tommys-margarita trinidad-sour ve-n-to
vieux-carre""".split()

UNITS = r"(?:ml|cl|oz|dashes|dash|drops|drop|tsp|tbsp|barspoons?|bar spoons?|teaspoons?|tablespoons?|g|slices?|slice|leaves|leaf|sprigs?|pieces?|wedges?|wedge|cubes?|cube|pinch(?:es)?)"
QTY = re.compile(r"^([\d.,/\u00bd\u00bc\u00be\s-]+(?:%s)?)\s+(.*)$" % UNITS, re.I)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def parse(slug):
    h = fetch("https://iba-world.com/iba-cocktail/%s/" % slug)
    t = re.sub(r"(?s)<(script|style).*?</\1>", "", h)
    t = re.sub(r"<[^>]+>", "|", t)
    t = html.unescape(t)
    parts = [p.strip() for p in re.split(r"\|", t) if p.strip()]
    name = html.unescape(re.search(r"<title>(.*?)</title>", h, re.S).group(1)).replace(" \u2013 IBA", "").strip()
    i = parts.index("Ingredients")
    m = parts.index("Method")
    g = parts.index("Garnish")
    end = parts.index("MOST VIEWED COCKTAILS")
    category = parts[parts.index("/") + 1] if "/" in parts else None
    ingredients = []
    for line in parts[i + 1:m]:
        q = QTY.match(line)
        ingredients.append({"ingredient": q.group(2) if q else line, "measure": q.group(1).strip() if q else ""})
    method = " ".join(parts[m + 1:g])
    garnish = " ".join(parts[g + 1:end])
    img = re.search(r'property="og:image"\s+content="([^"]+)"', h)
    return {
        "id": "iba-" + slug,
        "name": name,
        "alternate_name": None,
        "tags": [],
        "category": None,
        "iba": category,
        "alcoholic": "Alcoholic",
        "glass": None,
        "instructions": {"EN": (method + (" Garnish: " + garnish if garnish else "")).strip()},
        "ingredients": ingredients,
        "image": img.group(1) if img else None,
        "video": None,
        "image_source": None,
        "image_attribution": None,
        "creative_commons_confirmed": None,
        "date_modified": None,
        "source": "iba-world.com",
        "source_url": "https://iba-world.com/iba-cocktail/%s/" % slug,
    }


with open("cocktails.json", encoding="utf-8") as f:
    cocktails = json.load(f)
for c in cocktails:
    c.setdefault("source", "thecocktaildb.com")
cocktails = [c for c in cocktails if c["source"] != "iba-world.com"]

for s in SLUGS:
    try:
        cocktails.append(parse(s))
        print("ok", s)
    except Exception as e:
        print("FAILED", s, e)

cocktails.sort(key=lambda x: x["name"].lower())

with open("cocktails.json", "w", encoding="utf-8") as f:
    json.dump(cocktails, f, ensure_ascii=False, indent=2)

with open("cocktails.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id", "name", "category", "alcoholic", "glass", "iba", "tags",
                "ingredients", "ingredients_with_measures", "instructions_EN",
                "image", "video", "alternate_name", "source"])
    for c in cocktails:
        w.writerow([
            c["id"], c["name"], c["category"], c["alcoholic"], c["glass"], c["iba"],
            ", ".join(c["tags"]),
            "; ".join(i["ingredient"] for i in c["ingredients"]),
            "; ".join((i["measure"] + " " + i["ingredient"]).strip() for i in c["ingredients"]),
            c["instructions"].get("EN", ""),
            c["image"], c["video"], c["alternate_name"], c["source"],
        ])
print("Total:", len(cocktails))
