"""Builds the static site in docs/ (served by GitHub Pages). Re-run after changing cocktails.json.
Output is in French: measures converted to cl, ingredients/labels translated, FR instructions when available."""
import json, os, re, shutil
from fractions import Fraction

ROOT = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(ROOT, "docs")
os.makedirs(os.path.join(DOCS, "data"), exist_ok=True)

BASE_FR = {"Tequila & Mezcal": "Tequila & Mezcal", "Rum": "Rhum", "Multi-spirit": "Multi-alcools", "Whiskey": "Whisky",
           "Vodka": "Vodka", "Gin": "Gin", "Liqueur": "Liqueur", "Brandy": "Brandy / Cognac",
           "Wine & Vermouth": "Vin & Vermouth", "Beer & Cider": "Bière & Cidre", "Other spirit": "Autre alcool",
           "Unknown": "Inconnu"}
DIFF_FR = {"Easy": "Facile", "Medium": "Moyen", "Hard": "Difficile"}

ING = {
    "gin": "Gin", "vodka": "Vodka", "sugar": "Sucre", "orange juice": "Jus d'orange", "light rum": "Rhum blanc",
    "lemon": "Citron", "ice": "Glace", "lemon juice": "Jus de citron", "amaretto": "Amaretto", "grenadine": "Grenadine",
    "lime": "Citron vert", "triple sec": "Triple sec", "powdered sugar": "Sucre glace", "lemon peel": "Zeste de citron",
    "tequila": "Tequila", "kahlua": "Kahlúa", "brandy": "Brandy", "rum": "Rhum", "water": "Eau",
    "sweet vermouth": "Vermouth rouge", "dry vermouth": "Vermouth sec", "lime juice": "Jus de citron vert",
    "baileys irish cream": "Baileys", "coffee": "Café", "orange": "Orange", "milk": "Lait",
    "cranberry juice": "Jus de cranberry", "cherry": "Cerise", "bitters": "Bitter", "pineapple juice": "Jus d'ananas",
    "bourbon": "Bourbon", "mint": "Menthe", "light cream": "Crème légère", "carbonated water": "Eau gazeuse",
    "151 proof rum": "Rhum 151", "maraschino cherry": "Cerise au marasquin", "angostura bitters": "Angostura bitters",
    "scotch": "Scotch", "dark rum": "Rhum brun", "blue curacao": "Curaçao bleu", "soda water": "Eau gazeuse",
    "sweet and sour": "Sweet & sour", "ginger ale": "Ginger ale", "champagne": "Champagne", "egg white": "Blanc d'œuf",
    "sugar syrup": "Sirop de sucre", "club soda": "Eau gazeuse", "nutmeg": "Noix de muscade", "coca-cola": "Coca-Cola",
    "lemonade": "Limonade", "campari": "Campari", "orange bitters": "Bitter à l'orange",
    "fresh lime juice": "Jus de citron vert frais", "red wine": "Vin rouge", "creme de cacao": "Crème de cacao",
    "peach schnapps": "Schnaps à la pêche", "sambuca": "Sambuca", "sour mix": "Sour mix", "orange peel": "Zeste d'orange",
    "midori melon liqueur": "Midori (liqueur de melon)", "cognac": "Cognac", "apricot brandy": "Brandy à l'abricot",
    "malibu rum": "Malibu", "grand marnier": "Grand Marnier", "southern comfort": "Southern Comfort", "salt": "Sel",
    "cream": "Crème", "blended whiskey": "Whisky blend", "prosecco": "Prosecco", "benedictine": "Bénédictine",
    "galliano": "Galliano", "lemon-lime soda": "Soda citron-citron vert", "egg": "Œuf", "vanilla extract": "Extrait de vanille",
    "cointreau": "Cointreau", "goldschlager": "Goldschläger", "sprite": "Sprite", "absolut citron": "Absolut Citron",
    "creme de cassis": "Crème de cassis", "fresh lemon juice": "Jus de citron frais", "cinnamon": "Cannelle",
    "maraschino liqueur": "Liqueur de marasquin", "chambord raspberry liqueur": "Chambord (liqueur de framboise)",
    "lager": "Bière blonde", "7-up": "7-Up", "strawberries": "Fraises", "food coloring": "Colorant alimentaire",
    "whipped cream": "Chantilly", "cloves": "Clous de girofle", "green chartreuse": "Chartreuse verte",
    "cherry brandy": "Brandy à la cerise", "beer": "Bière", "grapefruit juice": "Jus de pamplemousse",
    "vanilla ice-cream": "Glace à la vanille", "jack daniels": "Jack Daniel's", "white creme de menthe": "Crème de menthe blanche",
    "tonic water": "Eau tonique", "sherry": "Xérès", "cider": "Cidre", "aperol": "Aperol", "wine": "Vin",
    "pineapple": "Ananas", "tabasco sauce": "Tabasco", "cachaca": "Cachaça", "port": "Porto", "olive": "Olive",
    "wild turkey": "Wild Turkey",
}
WORDS = [
    ("juice", "jus"), ("syrup", "sirop"), ("liqueur", "liqueur"), ("rum", "rhum"), ("cream", "crème"), ("water", "eau"),
    ("white", "blanc"), ("dark", "brun"), ("light", "léger"), ("red", "rouge"), ("green", "vert"), ("yellow", "jaune"),
    ("black", "noir"), ("blue", "bleu"), ("orange", "orange"), ("lemon", "citron"), ("lime", "citron vert"),
    ("pineapple", "ananas"), ("apple", "pomme"), ("peach", "pêche"), ("cherry", "cerise"), ("strawberry", "fraise"),
    ("raspberry", "framboise"), ("coconut", "noix de coco"), ("chocolate", "chocolat"), ("coffee", "café"),
    ("milk", "lait"), ("sugar", "sucre"), ("egg", "œuf"), ("peel", "zeste"), ("wine", "vin"), ("beer", "bière"),
    ("whiskey", "whisky"), ("whisky", "whisky"), ("fresh", "frais"), ("sweet", "doux"), ("dry", "sec"),
    ("soda", "soda"), ("ice", "glace"), ("mint", "menthe"), ("pepper", "poivre"), ("honey", "miel"),
    ("vanilla", "vanille"), ("cinnamon", "cannelle"), ("ginger", "gingembre"), ("grape", "raisin"),
    ("cranberry", "cranberry"), ("grapefruit", "pamplemousse"), ("tomato", "tomate"), ("cucumber", "concombre"),
    ("banana", "banane"), ("mango", "mangue"), ("melon", "melon"), ("watermelon", "pastèque"),
]


def tr_ing(name):
    n = (name or "").strip()
    k = n.lower()
    if k in ING:
        return ING[k]
    out = k
    for en, fr in WORDS:
        out = re.sub(r"\b" + en + r"s?\b", fr, out)
    return out[:1].upper() + out[1:]


NUM = r"\d+(?:[.,]\d+)?(?:\s+\d+/\d+|/\d+)?"
RE_M = re.compile(rf"^\s*({NUM}(?:\s*-\s*{NUM})?)\s*([a-zA-Z]+)\.?\b(.*)$")
UNIT_CL = {"oz": 2.957, "ml": 0.1, "cl": 1.0, "shot": 4.5, "shots": 4.5, "cup": 24.0, "cups": 24.0,
           "pint": 47.3, "pints": 47.3, "fifth": 75.7, "l": 100.0}
UNIT_FR = {"tsp": "c. à café", "tblsp": "c. à soupe", "tbsp": "c. à soupe", "dash": "trait", "dashes": "traits",
           "part": "part", "parts": "parts", "splash": "giclée", "splashes": "giclées", "slice": "tranche",
           "slices": "tranches", "wedge": "quartier", "wedges": "quartiers", "drops": "gouttes", "drop": "goutte",
           "scoop": "boule", "scoops": "boules", "bottle": "bouteille", "glass": "verre", "can": "canette",
           "whole": "entier", "fresh": "frais", "piece": "morceau", "pieces": "morceaux", "pinch": "pincée",
           "sprig": "brin", "twist": "zeste", "cube": "glaçon", "cubes": "glaçons", "leaves": "feuilles", "leaf": "feuille"}
PHRASES = [("juice of", "jus de"), ("twist of", "zeste de"), ("top up with", "compléter avec"), ("garnish with", "garnir de"),
           ("fill with", "remplir de"), ("top", "compléter"), ("cubes", "glaçons"), ("dash", "1 trait"), ("splash", "1 giclée"),
           ("to taste", "à votre goût"), ("1 shot", "4,5 cl")]


def num(s):
    s = s.replace(",", ".").strip()
    if " " in s:
        a, b = s.split(None, 1)
        return float(a) + float(Fraction(b))
    return float(Fraction(s)) if "/" in s else float(s)


def fmt_cl(v):
    r = round(v) if v >= 10 else round(v * 2) / 2   # nearest 0.5 cl below 10 cl, whole cl above
    if r == 0:
        r = 0.5
    return str(int(r)) if r == int(r) else str(r).replace(".", ",")


def fmt_n(v):
    return str(int(v)) if v == int(v) else str(round(v, 1)).replace(".", ",")


def tr_measure(m):
    m = (m or "").strip()
    for u, a in (("½", " 1/2"), ("¼", " 1/4"), ("¾", " 3/4"), ("⅓", " 1/3"), ("⅔", " 2/3")):
        m = m.replace(u, a)
    m = re.sub(r"\s+", " ", m).strip()
    if not m:
        return ""
    g = RE_M.match(m)
    if g:
        qty, unit, rest = g.group(1), g.group(2).lower(), g.group(3).rstrip()
        parts = [num(x) for x in re.split(r"\s*-\s*", qty)]
        if unit in UNIT_CL:
            k = UNIT_CL[unit]
            q = "-".join(fmt_cl(p * k) for p in parts)
            return f"{q} cl{rest}".strip()
        if unit in UNIT_FR:
            return f"{'-'.join(fmt_n(p) for p in parts)} {UNIT_FR[unit]}{rest}".strip()
        return m
    low = m.lower()
    for en, fr in PHRASES:
        if low.startswith(en):
            return (fr + m[len(en):]).strip()
    return m


with open(os.path.join(ROOT, "cocktails.json"), encoding="utf-8") as f:
    raw = json.load(f)

out = []
for c in raw:
    instr = c.get("instructions") or {}
    text = (instr.get("FR") or instr.get("EN") or next(iter(instr.values()), "")) if isinstance(instr, dict) else ""
    out.append({
        "id": str(c["id"]),
        "name": c["name"],
        "image": c.get("image_local"),
        "ingredients": [{"ingredient": tr_ing(i.get("ingredient")), "measure": tr_measure(i.get("measure"))}
                        for i in c.get("ingredients") or []],
        "base_alcohol": BASE_FR.get(c.get("base_alcohol") or "Unknown", c.get("base_alcohol")),
        "difficulty": DIFF_FR.get(c.get("difficulty")),
        "glass": c.get("glass"),
        "instructions": text,
        "instructions_lang": "fr" if instr.get("FR") else "en",
    })
with open(os.path.join(DOCS, "data", "cocktails.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, separators=(",", ":"))

dst = os.path.join(DOCS, "images")
if not os.path.isdir(dst):
    shutil.copytree(os.path.join(ROOT, "images"), dst)
else:
    for fn in os.listdir(os.path.join(ROOT, "images")):
        s, t = os.path.join(ROOT, "images", fn), os.path.join(dst, fn)
        if not os.path.exists(t):
            shutil.copy(s, t)
for name in ("icon-192.png", "icon-512.png"):
    shutil.copy(os.path.join(ROOT, "app", name), os.path.join(DOCS, name))
print(f"{len(out)} cocktails, {len(os.listdir(dst))} images -> docs/")
