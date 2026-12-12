import csv
import html
import json
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

UA = {"User-Agent": "cocktailfinder-personal/1.0"}

WIKI_KNOWN = """Bronx|Gibson|Blood and Sand|Rob Roy|Ward 8|Barbary Coast|Boston|Queens|Pimm's Cup|20th Century|Hurricane|Painkiller|Blue Hawaii|El Presidente|Hot Buttered Rum|Fish House Punch|Rum Swizzle|Ti' Punch|Airmail|Bay Breeze|Cape Codder|Caesar|Bull Shot|Red Russian|Chi-Chi|Vodka Gimlet|Woo Woo|Lynchburg Lemonade|Missouri Mule|Churchill|Toronto|Whiskey and Coke|Mezcal Negroni|Oaxaca Old Fashioned|Matador|Batanga|Hugo|Rossini|Kir Royal|Tinto de Verano|Calimocho|Claret Cup|Brandy Old Fashioned|Brandy Manhattan|Black and Tan|Black Velvet|Tom and Jerry|Midori Sour|Appletini|Fuzzy Navel|Piscola|Jagerbomb|Sake Bomb|Irish Car Bomb|Boilermaker|Shandy|Snakebite|Michelada|Death in the Afternoon|Jack Rose|Sangrita|Mexican Martini|Mojito Blanco|Cantarito|Rebujito|Cheeky Vimto|Prince of Wales|Adonis|Chocolate Martini|Melon Ball|Japanese Slipper|Fernet con Coca|Rum and Coke|Bushwacker|Grog|Cojito""".split("|")

OWN_POPULAR = """Margarita|Mojito|Old Fashioned|Negroni|Daiquiri|Manhattan|Cosmopolitan|Pina Colada|Moscow Mule|Mai Tai|Whiskey Sour|Tom Collins|Gin and Tonic|Bloody Mary|Tequila Sunrise|Long Island Iced Tea|Mimosa|Bellini|Aperol Spritz|Espresso Martini|Dry Martini|Vesper|Sazerac|Sidecar|Singapore Sling|Zombie|Blue Lagoon|Screwdriver|White Russian|Black Russian|Harvey Wallbanger|Sea Breeze|Greyhound|Salty Dog|Paloma|Caipirinha|Dark and Stormy|Cuba Libre|Gimlet|Rusty Nail|Godfather|Mint Julep|Irish Coffee|B-52|Kamikaze|Lemon Drop|Amaretto Sour|Pisco Sour|Penicillin|Paper Plane|Last Word|Aviation|French 75|Americano|Garibaldi|Bramble|Clover Club|White Lady|Hemingway Daiquiri|Bee's Knees|Corpse Reviver|Jungle Bird|Bahama Mama|Planter's Punch|Scorpion|Fog Cutter|Grasshopper|Brandy Alexander|Stinger|Tuxedo|Sangria|Boulevardier|Vieux Carre|Ramos Gin Fizz|Gin Fizz|Alexander|Hot Toddy|Eggnog|Mudslide|Sex on the Beach|Mexican Mule|Kentucky Mule|Rum Punch|Strawberry Daiquiri|Frozen Daiquiri|Porn Star Martini|French Martini|Dirty Martini|Gin Basil Smash|Naked and Famous|Southside|Whiskey Smash|Sherry Cobbler|Trinidad Sour|Monkey Gland|Champagne Cocktail|Algonquin|Brooklyn|Red Hook|Bijou|Martinez|Tipperary|Old Pal|Remember the Maine|Cable Car|Sloe Gin Fizz|Tequila Slammer|Radler|John Collins|Gin Rickey|Gin Buck|Horse's Neck|Presbyterian|Buck's Fizz|Spanish Coffee|Mulled Wine|Gluhwein|Caipiroska|Tequila Sour|Vodka Martini|Gin Martini|Tom and Jerry|Mojito|Bacardi Cocktail|Between the Sheets|Cherry Bomb|Cranberry Vodka|Cuba Libre|Dark 'n' Stormy|Daisy|Flip|Hanky Panky|Illegal|Lemonade|Rum Old Fashioned|Orgasm|Slippery Nipple|Blow Job|Baby Guinness|Mind Eraser|Rusty Nail|Sazerac|Singapore Sling|Spritz|Tequila Mockingbird|Zombie""".split("|")

TARGETS = []
for t in WIKI_KNOWN + OWN_POPULAR:
    if t not in TARGETS:
        TARGETS.append(t)

UNITS = r"(?:ml|cl|oz|dashes|dash|drops|drop|tsp|tbsp|barspoons?|bar spoons?|teaspoons?|tablespoons?|g|slices?|leaves|leaf|sprigs?|pieces?|wedges?|cubes?|pinch(?:es)?|parts?|shots?)"
QTY = re.compile(r"^([\d.,/\u00bd\u00bc\u00be\u2153\u2154\s\u2013-]+(?:%s)?)\s+(.*)$" % UNITS, re.I)


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace("&", "and")
    s = re.sub(r"\(.*?\)", "", s)
    s = re.sub(r"^(the|a)\s+", "", s)
    s = re.sub(r"\s*cocktail$", "", s.strip())
    s = s.replace("dark n stormy", "dark and stormy").replace("dark 'n' stormy", "dark and stormy")
    return re.sub(r"[^a-z0-9]", "", s)


def jget(url):
    req = urllib.request.Request(url, headers=UA)
    for attempt in range(4):
        try:
            time.sleep(0.4)
            with urllib.request.urlopen(req, timeout=30) as r:
                b = r.read().decode("utf-8")
            return json.loads(b) if b.strip() else {}
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {}
            time.sleep(2 + 2 * attempt)
        except Exception:
            time.sleep(1 + attempt)
    return {}


def from_cocktaildb(name):
    res = jget("https://www.thecocktaildb.com/api/json/v1/1/search.php?s=" + urllib.parse.quote(name))
    for d in res.get("drinks") or []:
        if norm(d["strDrink"]) == norm(name):
            return d
    return None


def convert_cdb(d):
    ings = []
    for n in range(1, 16):
        i = (d.get("strIngredient%d" % n) or "").strip()
        if i:
            ings.append({"ingredient": i, "measure": (d.get("strMeasure%d" % n) or "").strip()})
    return {
        "id": d["idDrink"], "name": d["strDrink"], "alternate_name": d.get("strDrinkAlternate"),
        "tags": [t.strip() for t in (d.get("strTags") or "").split(",") if t.strip()],
        "category": d.get("strCategory"), "iba": d.get("strIBA"), "alcoholic": d.get("strAlcoholic"),
        "glass": d.get("strGlass"),
        "instructions": {(k[len("strInstructions"):] or "EN"): v for k, v in d.items() if k.startswith("strInstructions") and v},
        "ingredients": ings, "image": d.get("strDrinkThumb"), "video": d.get("strVideo"),
        "image_source": d.get("strImageSource"), "image_attribution": d.get("strImageAttribution"),
        "creative_commons_confirmed": d.get("strCreativeCommonsConfirmed"), "date_modified": d.get("dateModified"),
        "source": "thecocktaildb.com",
    }


def txt(s):
    s = re.sub(r"<sup.*?</sup>", "", s, flags=re.S)
    s = re.sub(r"<[^>]+>", "", s)
    return html.unescape(s).replace("\xa0", " ").strip()


def from_wikipedia(name):
    for title in (name + " (cocktail)", name + " (drink)", name):
        res = jget("https://en.wikipedia.org/w/api.php?action=parse&redirects=1&prop=text&format=json&formatversion=2&page=" + urllib.parse.quote(title))
        page = (res.get("parse") or {}).get("text")
        if not page:
            continue
        m = re.search(r'(?s)<table class="infobox[^"]*".*?</table>', page)
        if not m or "Ingredients" not in m.group(0):
            continue
        box = m.group(0)
        rows = {}
        for th, td in re.findall(r"(?s)<tr[^>]*>\s*<th[^>]*>(.*?)</th>\s*<td[^>]*>(.*?)</td>", box):
            rows[txt(th)] = td
        if "Ingredients" not in rows:
            continue
        td = re.sub(r"(?s)<style.*?</style>", "", rows["Ingredients"])
        parts = re.split(r"(?s)<li[^>]*>|<br\s*/?>", td)
        ings = []
        pending = ""
        measure_only = re.compile(r"^[\d.,/\s\u00bd\u00bc\u00be\u2013-]+(?:%s)?$" % UNITS, re.I)
        for p in parts:
            line = txt(p)
            line = re.sub(r"\((?:[\d.,/\s]+(?:ounces?|oz|parts?|ml|cl)\b)[^)]*\)", "", line).replace("  ", " ").strip()
            if not line:
                continue
            if measure_only.match(line):
                pending = line
                continue
            q = QTY.match(line)
            if q:
                ings.append({"ingredient": q.group(2), "measure": q.group(1).strip()})
            else:
                ings.append({"ingredient": line, "measure": pending})
            pending = ""
        if not ings:
            continue
        real = re.search(r'<title>|"title":"([^"]+)"', "")
        glass = txt(rows.get("Standard drinkware", "")) or None
        garnish = txt(rows.get("Standard garnish", ""))
        prep = txt(rows.get("Preparation", ""))
        instr = (prep + (" Garnish: " + garnish if garnish else "")).strip()
        base = txt(rows.get("Base spirit", ""))
        slug = urllib.parse.quote(res["parse"]["title"].replace(" ", "_"))
        return {
            "id": "wiki-" + re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-"),
            "name": name, "alternate_name": None, "tags": [], "category": None,
            "iba": "IBA Official" if "IBA" in txt(rows.get("Type", "")) else None,
            "alcoholic": "Alcoholic", "glass": glass,
            "instructions": {"EN": instr} if instr else {},
            "ingredients": ings, "image": None, "video": None, "image_source": None,
            "image_attribution": None, "creative_commons_confirmed": None, "date_modified": None,
            "source": "en.wikipedia.org", "source_url": "https://en.wikipedia.org/wiki/" + slug,
        }
    return None


cocktails = json.load(open("cocktails.json", encoding="utf-8"))
cocktails = [c for c in cocktails if c.get("source") != "en.wikipedia.org"]
have = {norm(c["name"]) for c in cocktails}
for c in cocktails:
    if c.get("alternate_name"):
        have.add(norm(c["alternate_name"]))

added, not_found = [], []
for name in TARGETS:
    k = norm(name)
    if k in have:
        continue
    entry = None
    d = from_cocktaildb(name)
    if d:
        entry = convert_cdb(d)
    else:
        entry = from_wikipedia(name)
    if entry:
        cocktails.append(entry)
        have.add(k)
        have.add(norm(entry["name"]))
        added.append("%s (%s)" % (name, entry["source"]))
    else:
        not_found.append(name)

cocktails.sort(key=lambda x: x["name"].lower())
json.dump(cocktails, open("cocktails.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
with open("cocktails.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id", "name", "category", "alcoholic", "glass", "iba", "tags", "ingredients",
                "ingredients_with_measures", "instructions_EN", "image", "video", "alternate_name", "source"])
    for c in cocktails:
        w.writerow([c["id"], c["name"], c["category"], c["alcoholic"], c["glass"], c["iba"], ", ".join(c["tags"]),
                    "; ".join(i["ingredient"] for i in c["ingredients"]),
                    "; ".join((i["measure"] + " " + i["ingredient"]).strip() for i in c["ingredients"]),
                    c["instructions"].get("EN", ""), c["image"], c["video"], c["alternate_name"], c.get("source")])
print("ADDED (%d): %s" % (len(added), " | ".join(added)))
print("NOT FOUND (%d): %s" % (len(not_found), " | ".join(not_found)))
print("TOTAL", len(cocktails))
