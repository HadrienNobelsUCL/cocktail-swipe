"""Builds the static site in docs/ (served by GitHub Pages). Re-run after changing cocktails.json.
Output is in French: measures converted to cl, ingredients/labels translated, FR instructions when available."""
import json, os, re, shutil, unicodedata
from fractions import Fraction

ROOT = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(ROOT, "docs")
os.makedirs(os.path.join(DOCS, "data"), exist_ok=True)

BASE_FR = {"Tequila & Mezcal": "Tequila & Mezcal", "Rum": "Rhum", "Multi-spirit": "Multi-alcools", "Whiskey": "Whisky",
           "Vodka": "Vodka", "Gin": "Gin", "Liqueur": "Liqueur", "Brandy": "Brandy / Cognac",
           "Wine & Vermouth": "Vin & Vermouth", "Beer & Cider": "Bière & Cidre", "Other spirit": "Autre alcool",
           "Unknown": "Inconnu"}
DIFF_FR = {"Easy": "Facile", "Medium": "Moyen", "Hard": "Difficile"}

from fr_data import ING, GLASS, MWORDS
from fr_instr import INSTR

UNKNOWN = set()


def tr_ing(name):
    k = unicodedata.normalize("NFC", re.sub(r"\s+", " ", (name or "").strip())).lower()
    if k not in ING:
        UNKNOWN.add(("ingredient", name))
        return name
    return ING[k]


def tr_glass(g):
    k = (g or "none").strip().lower()
    if k not in GLASS:
        UNKNOWN.add(("glass", g))
        return g
    return GLASS[k]


NUM = r"\d+(?:[.,]\d+)?(?:\s+\d+/\d+|/\d+)?"
RE_M = re.compile(rf"^\s*({NUM}(?:\s*-\s*{NUM})?)\s*(.*)$")
UNIT_CL = {"oz": 2.957, "ml": 0.1, "cl": 1.0, "dl": 10.0, "l": 100.0, "shot": 4.5, "shots": 4.5, "jigger": 4.5,
           "jiggers": 4.5, "cup": 24.0, "cups": 24.0, "pint": 47.3, "pints": 47.3, "fifth": 75.7, "qt": 94.6,
           "quart": 94.6, "gal": 378.5}
UNIT_FR = {"tsp": ("c. à café", "c. à café"), "tblsp": ("c. à soupe", "c. à soupe"), "tbsp": ("c. à soupe", "c. à soupe"),
           "tbl": ("c. à soupe", "c. à soupe"), "tablespoons": ("c. à soupe", "c. à soupe"),
           "dash": ("trait", "traits"), "dashes": ("trait", "traits"), "splash": ("giclée", "giclées"),
           "splashes": ("giclée", "giclées"), "slice": ("tranche", "tranches"), "slices": ("tranche", "tranches"),
           "wedge": ("quartier", "quartiers"), "wedges": ("quartier", "quartiers"), "drop": ("goutte", "gouttes"),
           "drops": ("goutte", "gouttes"), "scoop": ("boule", "boules"), "scoops": ("boule", "boules"),
           "bottle": ("bouteille", "bouteilles"), "bottles": ("bouteille", "bouteilles"),
           "can": ("canette", "canettes"), "cans": ("canette", "canettes"), "glass": ("verre", "verres"),
           "pinch": ("pincée", "pincées"), "pinches": ("pincée", "pincées"), "sprig": ("brin", "brins"),
           "sprigs": ("brin", "brins"), "piece": ("morceau", "morceaux"), "pieces": ("morceau", "morceaux"),
           "chunk": ("morceau", "morceaux"), "chunks": ("morceau", "morceaux"), "stick": ("bâton", "bâtons"),
           "sticks": ("bâton", "bâtons"), "package": ("paquet", "paquets"), "packages": ("paquet", "paquets"),
           "part": ("part", "parts"), "parts": ("part", "parts"), "handful": ("poignée", "poignées"),
           "gr": ("g", "g"), "kg": ("kg", "kg"), "measures": ("mesures", "mesures"), "leaves": ("feuille", "feuilles"),
           "bar": ("cuillère à bar", "cuillères à bar"), "inch": ("pouce", "pouces")}
PHR = {
    "": "", "(claret)": "(bordeaux)", "(if needed)": "(si nécessaire)", "add": "Ajouter", "by taste": "Selon le goût",
    "chilled": "Frais", "chopped": "Haché", "coarse": "Gros", "dash": "1 trait", "fill to top": "Remplir à ras bord",
    "fill to top with": "Remplir avec", "fill with": "Remplir de", "float bacardi": "Bacardi en flottant",
    "full glass": "Un verre plein", "garnish": "Garniture", "garnish with": "Garnir de", "ground": "Moulu",
    "juice of 1": "Jus de 1", "juice of 1 wedge": "Jus d'1 quartier", "juice of 1/2": "Jus de 1/2",
    "juice of 1/4": "Jus de 1/4", "over": "Dessus", "pinch": "1 pincée", "rimmed": "Pour givrer le bord",
    "sprig": "1 brin", "squeeze": "1 pression", "strong cold": "Fort et froid", "top": "Compléter",
    "top it up with": "Compléter avec", "top up with": "Compléter avec", "top up": "Compléter", "twist of": "Zeste de",
    "turkish apple": "Pomme turque", "whole": "Entier", "crushed": "Pilé", "cubes": "Glaçons", "for topping": "Pour garnir",
    "frozen": "Surgelé", "large bottle": "Grande bouteille", "lots": "Beaucoup", "mikey bottle": "Petite bouteille",
    "or lime": "ou citron vert", "slice": "1 tranche", "splash": "1 giclée", "to fill": "Pour remplir",
    "to taste": "À votre goût", "very sweet": "Très sucré", "wedge": "1 quartier", "wedges": "Quartiers",
    "a little bit of": "Un peu de", "about 1 bottle": "Environ 1 bouteille", "about 8 drops": "Environ 8 gouttes",
    "add 1/2 cup": "Ajouter 12 cl", "add 10 oz": "Ajouter 30 cl", "add 250 ml": "Ajouter 25 cl",
    "add splash": "Ajouter 1 giclée", "around rim put 1 pinch": "1 pincée sur le bord", "bacardi": "Bacardi",
    "2 or 3": "2 ou 3", "1 twist of": "1 zeste de", "1 long strip": "1 longue lanière", "1 one-inch": "1 morceau de 2,5 cm",
    "2 2 inch strips": "2 lanières de 5 cm", "70ml/2fl oz": "7 cl", "1 bar spoon": "1 cuillère à bar",
    "1 fresh": "1 frais", "1/2 fresh": "1/2 frais", "4 fresh": "4 frais", "2 fresh leaves": "2 feuilles fraîches",
    "1 large sprig": "1 grand brin", "1 cracked": "1 concassé", "3-6 crushed": "3-6 pilés", "1 large": "1 grand",
    "3 large": "3 grands", "1 can sweetened": "1 canette sucrée", "1 jigger": "1 jigger (4,5 cl)",
    "1/2 jigger": "1/2 jigger (2,5 cl)", "2 jiggers": "2 jiggers (9 cl)", "1 piece": "1 morceau",
    "1 package": "1 paquet", "2 tsp dried and chopped": "2 c. à café séchées et hachées",
    "1 long": "1 long", "1 oz green ginger": "3 cl Green Ginger", "2 oz white or": "6 cl blanc ou",
    "1 fifth smirnoff red label": "75 cl Smirnoff Red Label", "1 bottle boone strawberry hill": "1 bouteille Boone Strawberry Hill",
    "1 gal tropical berry": "3,8 L Tropical Berry", "1 small bottle": "1 petite bouteille",
}


def num(s):
    s = s.replace(",", ".").strip()
    if " " in s:
        a, b = s.split(None, 1)
        return float(a) + float(Fraction(b))
    return float(Fraction(s)) if "/" in s else float(s)


def fmt_cl(v):
    if v >= 100:
        return fmt_n(round(v / 10) / 10) + " L"
    r = round(v) if v >= 10 else round(v * 2) / 2   # nearest 0.5 cl below 10 cl, whole cl above
    if r == 0:
        r = 0.5
    return (str(int(r)) if r == int(r) else str(r).replace(".", ",")) + " cl"


def fmt_n(v):
    return str(int(v)) if v == int(v) else str(round(v, 1)).replace(".", ",")


RE_OZ = re.compile(r"(\d+(?:[.,]\d+)?(?:\s+\d/\d)?|\d/\d)\s*(?:oz|ounces?|onces?)\b", re.I)


def conv_oz(text):
    def f(m):
        return fmt_cl(num(m.group(1)) * 2.957)
    return RE_OZ.sub(f, text)


def tr_words(rest):
    out = []
    for w in rest.split():
        k = w.lower().strip(",.")
        if k in MWORDS:
            if MWORDS[k]:
                out.append(MWORDS[k])
        else:
            UNKNOWN.add(("measure-word", w))
            out.append(w)
    return " ".join(out)


def tr_measure(m):
    m = (m or "").strip()
    for u, a in (("½", " 1/2"), ("¼", " 1/4"), ("¾", " 3/4"), ("⅓", " 1/3"), ("⅔", " 2/3")):
        m = m.replace(u, a)
    m = re.sub(r"\s+", " ", m).strip()
    low = m.lower()
    if low in PHR:
        return PHR[low]
    for en, fr in (("juice of ", "Jus de "), ("twist of ", "Zeste de ")):
        if low.startswith(en):
            return fr + m[len(en):]
    g = RE_M.match(m)
    if not g:
        UNKNOWN.add(("measure", m))
        return m
    qty, rest = g.group(1), g.group(2).strip()
    parts = [num(x) for x in re.split(r"\s*-\s*", qty)]
    words = rest.split()
    unit = words[0].lower().strip(".") if words else ""
    if unit == "fl" and len(words) > 1:
        unit, words = words[1].lower(), words[1:]
    if unit in UNIT_CL:
        k = UNIT_CL[unit]
        vals = [p * k for p in parts]
        q = "-".join(fmt_cl(v).replace(" cl", "") for v in vals) + " cl" if all(v < 100 for v in vals) else \
            "-".join(fmt_cl(v) for v in vals)
        return f"{q} {tr_words(' '.join(words[1:]))}".strip()
    if unit in UNIT_FR:
        one, many = UNIT_FR[unit]
        n = "-".join(fmt_n(p) for p in parts)
        label = one if max(parts) <= 1 else many
        if unit == "bar":   # "Bar Spoon"
            words = words[1:]
            return f"{n} {label}{(' ' + tr_words(' '.join(words[1:]))) if len(words) > 1 else ''}".strip()
        return f"{n} {label} {tr_words(' '.join(words[1:]))}".strip()
    return f"{'-'.join(fmt_n(p) for p in parts)} {tr_words(rest)}".strip()


with open(os.path.join(ROOT, "cocktails.json"), encoding="utf-8") as f:
    raw = json.load(f)

out = []
for c in raw:
    instr = c.get("instructions") or {}
    text = conv_oz((instr.get("FR") or INSTR.get(str(c["id"])) or "").strip())
    if not text:
        UNKNOWN.add(("instructions", c["name"]))
    out.append({
        "id": str(c["id"]),
        "name": c["name"],
        "image": c.get("image_local"),
        "ingredients": [{"ingredient": tr_ing(i.get("ingredient")), "measure": tr_measure(i.get("measure"))}
                        for i in c.get("ingredients") or []],
        "base_alcohol": BASE_FR.get(c.get("base_alcohol") or "Unknown", c.get("base_alcohol")),
        "difficulty": DIFF_FR.get(c.get("difficulty")),
        "glass": tr_glass(c.get("glass")),
        "instructions": text,
        "instructions_lang": "fr",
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
print("TO REVIEW:", sorted(UNKNOWN))
print(f"{len(out)} cocktails, {len(os.listdir(dst))} images -> docs/")
