import csv
import json
import re
import unicodedata
from collections import Counter

cocktails = json.load(open("cocktails.json", encoding="utf-8"))

# Order matters: more specific patterns first.
FAMILIES = [
    ("Liqueur", r"sloe gin|apricot brandy|cherry brandy|blackberry brandy|peach brandy|coffee brandy|ginger brandy|"
                r"liqueur|schnapps|amaretto|kahlua|baileys|bailey|triple sec|cointreau|curacao|grand marnier|chartreuse|"
                r"campari|aperol|benedictine|galliano|midori|creme de|cr[eè]me de|sambuca|absinthe|pernod|ricard|drambuie|"
                r"frangelico|chambord|disaronno|st\.? ?germain|maraschino|fernet|jagermeister|j[aä]germeister|cassis|"
                r"limoncello|ouzo|southern comfort|tia maria|malibu|goldschlager|campari|amaro|cynar|angelica|"
                r"irish cream|advocaat|kirsch|passoa|pimm|yukon jack|dubonnet rouge|licor|likor|lik[oö]r|pastis|kummel|"
                r"chocolate liqueur|hpnotiq|blue curacao|heering|hot damn|maui"),
    ("Tequila & Mezcal", r"tequila|mezcal"),
    ("Vodka", r"vodka|absolut|smirnoff|stoli|stolichnaya|everclear|grain alcohol"),
    ("Gin", r"(?<!sloe )\bgin\b|\bgin$|bombay|beefeater|tanqueray|plymouth"),
    ("Rum", r"\brum\b|rhum|cacha[cç]a|aguardiente|bacardi|captain morgan|havana club|myers|barcelo|demerara|rum$"),
    ("Whiskey", r"whisk(?:e)?y|bourbon|\brye\b|scotch|jack daniel|jim beam|canadian club|johnnie walker|jameson|"
                r"tennessee|maker'?s mark|wild turkey|glenfiddich|drambuie scotch"),
    ("Brandy", r"\bbrandy\b|cognac|armagnac|calvados|pisco|applejack|grappa|metaxa|hennessy|courvoisier|eau de vie"),
    ("Wine & Vermouth", r"champagne|prosecco|sparkling wine|\bwine\b|vermouth|\bport\b|sherry|madeira|\bcava\b|lillet|"
                        r"\bsake\b|marsala|claret|sangria|cr[eé]mant|kina|cocchi|\brose\b"),
    ("Beer & Cider", r"\bbeer\b|\blager\b|\bstout\b|guinness|pilsner|(?<!ginger )\bale\b|hard cider|\bcider\b"),
    ("Other spirit", r"aquavit|akvavit"),
]
SPIRITS = ["Gin", "Vodka", "Rum", "Tequila & Mezcal", "Whiskey", "Brandy"]

UNIT_ML = {"ml": 1, "cl": 10, "dl": 100, "l": 1000, "oz": 30, "ounce": 30, "ounces": 30, "shot": 45, "shots": 45,
           "jigger": 45, "part": 30, "parts": 30, "tsp": 5, "teaspoon": 5, "tblsp": 15, "tbsp": 15, "tablespoon": 15,
           "cup": 240, "cups": 240, "qt": 946, "dash": 1, "dashes": 1, "splash": 5, "drops": 0.5, "drop": 0.5,
           "gr": 1, "g": 1, "pint": 473, "fifth": 750, "bottle": 750, "pt": 473}
FRAC = {"\u00bd": 0.5, "\u00bc": 0.25, "\u00be": 0.75, "\u2153": 1 / 3, "\u2154": 2 / 3}


def to_ml(measure):
    m = (measure or "").lower().replace("\u2013", "-")
    for k, v in FRAC.items():
        m = m.replace(k, " %s " % v)
    m = re.sub(r"\(.*?\)", "", m)
    nums = re.findall(r"\d+(?:[.,]\d+)?(?:\s*/\s*\d+)?", m)
    qty = 0.0
    vals = []
    for n in nums:
        n = n.replace(",", ".").replace(" ", "")
        vals.append(eval(n) if "/" in n else float(n))
    if vals:
        qty = vals[0] + (vals[1] if len(vals) > 1 and vals[1] < 1 else 0)
        if "-" in m and len(vals) > 1 and vals[1] >= 1:
            qty = (vals[0] + vals[1]) / 2
    else:
        qty = 1.0
    unit = 1.0 if vals and re.search(r"\bml\b", m) else None
    if unit is None:
        found = [UNIT_ML[w] for w in re.findall(r"[a-z]+", m) if w in UNIT_ML]
        unit = found[0] if found else 30
    return qty * unit


def family(ing):
    s = unicodedata.normalize("NFKD", ing).encode("ascii", "ignore").decode().lower()
    for name, pat in FAMILIES:
        if re.search(pat, s):
            return name
    return None


for c in cocktails:
    vol = Counter()
    for i in c["ingredients"]:
        fam = family(i["ingredient"])
        if fam:
            vol[fam] += max(to_ml(i["measure"]), 1)
    present = [f for f in SPIRITS if vol[f]]
    c["spirits"] = present
    spirit_total = sum(vol[f] for f in present)
    if present:
        top = max(present, key=lambda f: vol[f])
        if len(present) >= 3 or (len(present) == 2 and vol[top] / spirit_total < 0.6):
            base = "Multi-spirit"
        else:
            base = top
    elif vol:
        base = max(vol, key=vol.get)
    else:
        base = "Unknown"
    c["base_alcohol"] = base

json.dump(cocktails, open("cocktails.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
with open("cocktails.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id", "name", "base_alcohol", "spirits", "category", "alcoholic", "difficulty", "difficulty_score",
                "difficulty_reasons", "glass", "iba", "tags", "ingredients", "ingredients_with_measures",
                "instructions_EN", "image", "image_local", "video", "alternate_name", "source"])
    for c in cocktails:
        w.writerow([c["id"], c["name"], c["base_alcohol"], ", ".join(c["spirits"]), c["category"], c["alcoholic"],
                    c["difficulty"], c["difficulty_score"], ", ".join(c["difficulty_reasons"]), c["glass"], c["iba"],
                    ", ".join(c["tags"]), "; ".join(i["ingredient"] for i in c["ingredients"]),
                    "; ".join((i["measure"] + " " + i["ingredient"]).strip() for i in c["ingredients"]),
                    c["instructions"].get("EN", ""), c["image"], c["image_local"], c["video"],
                    c["alternate_name"], c.get("source")])

print(Counter(c["base_alcohol"] for c in cocktails).most_common())
unk = [c for c in cocktails if c["base_alcohol"] == "Unknown"]
print("UNKNOWN:", " | ".join("%s [%s]" % (c["name"], ", ".join(i["ingredient"] for i in c["ingredients"])) for c in unk))
famous = ["Margarita", "Mojito", "Old Fashioned", "Negroni", "Daiquiri", "Manhattan", "Cosmopolitan", "Pina Colada",
          "Moscow Mule", "Mai Tai", "Espresso Martini", "Sazerac", "B-52", "Long Island Iced Tea", "Irish Coffee",
          "Gin And Tonic", "Whiskey Sour", "Zombie", "Mint Julep", "Aviation", "French 75", "Americano", "Bellini",
          "Aperol Spritz", "Black Russian", "White Russian", "Sidecar", "Singapore Sling", "Mimosa", "Caipirinha",
          "Paloma", "Tequila Sunrise", "Sex on the Beach", "Godfather", "Amaretto Sour", "Boulevardier", "Vesper"]
print({c["name"]: c["base_alcohol"] for c in cocktails if c["name"] in famous})
