import csv
import json
import re
from collections import Counter

cocktails = json.load(open("cocktails.json", encoding="utf-8"))


def score(c):
    text = (c["instructions"].get("EN") or " ".join(c["instructions"].values())).lower()
    ing_names = " ".join(i["ingredient"].lower() for i in c["ingredients"])
    n = len(c["ingredients"])
    pts, why = 0, []

    if n >= 8:
        pts += 3; why.append("8+ ingredients")
    elif n >= 6:
        pts += 2; why.append("6-7 ingredients")
    elif n >= 4:
        pts += 1; why.append("4-5 ingredients")

    rules = [
        (r"\bignite|\bflam|set (?:it )?(?:on )?fire|set alight|\blight (?:it|the|on)", 3, "flame"),
        (r"\blayer|\bfloat|pousse", 3, "layering"),
        (r"\bboil|simmer|saucepan|\bcook|microwave|\bheat\b|\bwarm\b|infuse|steep|\bfreez|overnight|several hours|\bhours\b|refrigerat|chill(?:ed)? (?:thoroughly|for)", 2, "heating / advance prep"),
        (r"blender|\bblend\b|\bblend ", 1, "blending"),
        (r"muddle|\bcrush|\bsmash", 1, "muddling"),
        (r"\bshake|shaker|\bstir\b|stirred|mixing glass|bar spoon", 1, "shaking / stirring"),
        (r"\brim\b|\brimmed|\brinse|\bcoat the (?:inside|glass)", 1, "glass prep"),
        (r"flame|ignite", 0, ""),
    ]
    for pat, p, label in rules:
        if p and re.search(pat, text):
            pts += p; why.append(label)

    if re.search(r"\begg", ing_names):
        pts += 1; why.append("egg")
    if len(text) > 800:
        pts += 2; why.append("long method")
    elif len(text) > 450:
        pts += 1; why.append("detailed method")
    return pts, why


for c in cocktails:
    pts, why = score(c)
    c["difficulty_score"] = pts
    c["difficulty"] = "Easy" if pts <= 2 else "Medium" if pts <= 4 else "Hard"
    c["difficulty_reasons"] = why

json.dump(cocktails, open("cocktails.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
with open("cocktails.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id", "name", "category", "alcoholic", "difficulty", "difficulty_score", "difficulty_reasons",
                "glass", "iba", "tags", "ingredients", "ingredients_with_measures", "instructions_EN",
                "image", "image_local", "video", "alternate_name", "source"])
    for c in cocktails:
        w.writerow([c["id"], c["name"], c["category"], c["alcoholic"], c["difficulty"], c["difficulty_score"],
                    ", ".join(c["difficulty_reasons"]), c["glass"], c["iba"], ", ".join(c["tags"]),
                    "; ".join(i["ingredient"] for i in c["ingredients"]),
                    "; ".join((i["measure"] + " " + i["ingredient"]).strip() for i in c["ingredients"]),
                    c["instructions"].get("EN", ""), c["image"], c["image_local"], c["video"],
                    c["alternate_name"], c.get("source")])

print(Counter(c["difficulty"] for c in cocktails))
for lvl in ("Easy", "Medium", "Hard"):
    sample = [c for c in cocktails if c["difficulty"] == lvl]
    print(lvl, ":", ", ".join(c["name"] for c in sample[::max(1, len(sample) // 14)][:14]))
famous = ["Margarita", "Mojito", "Old Fashioned", "Negroni", "Daiquiri", "Manhattan", "Cosmopolitan", "Pina Colada",
          "Moscow Mule", "Mai Tai", "Espresso Martini", "Ramos Gin Fizz", "Sazerac", "B-52", "Long Island Iced Tea",
          "Irish Coffee", "Gin And Tonic", "Whiskey Sour", "Zombie", "Mint Julep", "Aviation", "French 75"]
print({c["name"]: "%s(%d)" % (c["difficulty"], c["difficulty_score"]) for c in cocktails if c["name"] in famous})
