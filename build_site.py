"""Builds the static site in docs/ (served by GitHub Pages). Re-run after changing cocktails.json."""
import json, os, shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(ROOT, "docs")
os.makedirs(os.path.join(DOCS, "data"), exist_ok=True)

with open(os.path.join(ROOT, "cocktails.json"), encoding="utf-8") as f:
    raw = json.load(f)

out = []
for c in raw:
    instr = c.get("instructions") or {}
    out.append({
        "id": str(c["id"]),
        "name": c["name"],
        "image": c.get("image_local"),
        "ingredients": [{"ingredient": i.get("ingredient"), "measure": i.get("measure") or ""}
                        for i in c.get("ingredients") or []],
        "base_alcohol": c.get("base_alcohol") or "Unknown",
        "difficulty": c.get("difficulty"),
        "glass": c.get("glass"),
        "instructions": (instr.get("EN") or next(iter(instr.values()), "")) if isinstance(instr, dict) else "",
    })
with open(os.path.join(DOCS, "data", "cocktails.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, separators=(",", ":"))

dst = os.path.join(DOCS, "images")
if os.path.isdir(dst):
    shutil.rmtree(dst)
shutil.copytree(os.path.join(ROOT, "images"), dst)
for name in ("icon-192.png", "icon-512.png"):
    shutil.copy(os.path.join(ROOT, "app", name), os.path.join(DOCS, name))
print(f"{len(out)} cocktails, {len(os.listdir(dst))} images -> docs/")
