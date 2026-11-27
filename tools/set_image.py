"""換圖：python3 tools/set_image.py 單字=ARASAAC編號 [單字=編號 ...]
下載該編號的圖到 img/<slug>.png，並把它排到 img_candidates.json 該字候選的第一個（換圖檢查頁會顯示成「目前用的圖」）。
ARASAAC 圖片伺服器會擋 Python urllib，所以用 curl。
"""
import json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def slug(w): return re.sub(r"^-|-$", "", re.sub(r"[^a-z0-9]+", "-", w.lower()))
cpath = os.path.join(ROOT, "img_candidates.json")
cands = json.load(open(cpath, encoding="utf-8"))
for arg in sys.argv[1:]:
    w, pid = arg.rsplit("=", 1); pid = int(pid)
    dest = os.path.join(ROOT, "img", slug(w) + ".png")
    r = subprocess.run(["curl", "-s", "--fail", "--max-time", "30", "-o", dest, f"https://static.arasaac.org/pictograms/{pid}/{pid}_500.png"])
    if r.returncode != 0: print("下載失敗：", w, pid); continue
    lst = [x for x in cands.get(w, []) if x != pid]
    cands[w] = [pid] + lst
    print("ok", w, pid)
json.dump(cands, open(cpath, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
