"""單字資料總檢查（每批加字後跑一次）。用法：python3 tools/check_words.py
檢查：字不重複（含 slug）、欄位齊全、KK 有值、動詞有變化、例句標得到單字、中文沒有簡體字（Big5 以外的字）、圖檔存在。
也可以加參數輸出看圖用的縮圖總表：python3 tools/check_words.py --sheet <輸出資料夾> [起始序號]
"""
import json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def slug(w): return re.sub(r"^-|-$", "", re.sub(r"[^a-z0-9]+", "-", w.lower()))

def load():
    return json.loads(subprocess.run(["node", "-e", "global.window={};require('./words.js');console.log(JSON.stringify(window.WORD_DATA))"],
                                     cwd=ROOT, capture_output=True, text=True, check=True).stdout)

def marked(w):   # 跟 index.html 的 markEx 同一套規則
    base = re.escape(w["w"].lower()).replace("\\ ", r"\s+")
    forms = [f.strip() for f in re.split(r"[；;,]", re.sub(r"（.*?）", "", w.get("forms", ""))) if f.strip()]
    if w.get("hl"): forms += [s.strip() for s in str(w["hl"]).split(",")]
    pat = r"\b(" + "|".join([base + r"(?:s|es|ed|d|ing|er|est|'s)?"] + [re.escape(f) for f in forms]) + r")\b"
    return re.search(pat, w["en"], re.I) is not None

def main():
    W = load(); errs = []
    seen = {}
    for i, w in enumerate(W):
        s = slug(w["w"])
        if s in seen: errs.append(f"重複：{w['w']}（第 {seen[s]+1} 與第 {i+1} 個）")
        seen[s] = i
        for k in ["topic", "pos", "zh", "en", "ct"]:
            if not w.get(k): errs.append(f"{w['w']} 缺 {k}")
        if not w.get("kk"): errs.append(f"{w['w']} 沒有 KK")
        if w.get("pos") == "v." and not w.get("forms"): errs.append(f"{w['w']} 是動詞但沒有變化")
        if not marked(w): errs.append(f"{w['w']} 例句標不到：{w['en']}")
        for ch in w.get("zh", "") + w.get("ct", "") + w.get("topic", ""):
            if "一" <= ch <= "鿿":
                try: ch.encode("cp950")
                except UnicodeEncodeError: errs.append(f"{w['w']} 有 Big5 以外的字：{ch}")
        if not w.get("noimg") and not os.path.exists(os.path.join(ROOT, "img", s + ".png")): errs.append(f"{w['w']} 沒有圖檔")
        n = len(w["en"].split())
        if n > 20: errs.append(f"{w['w']} 例句太長（{n} 字）")
    print(f"共 {len(W)} 個字")
    print("\n".join(errs) if errs else "全部通過")
    if len(sys.argv) > 2 and sys.argv[1] == "--sheet":
        sheet(W, sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 0)
    sys.exit(1 if errs else 0)

def sheet(W, out, start):   # 每張 50 格（10×5），格子下方寫序號＋英文，看圖用
    from PIL import Image, ImageDraw
    os.makedirs(out, exist_ok=True)
    items = [w for w in W[start:] if not w.get("noimg")]
    cell, lab = 150, 22
    for p in range(0, len(items), 50):
        chunk = items[p:p+50]
        im = Image.new("RGB", (cell*10, (cell+lab)*5), "white"); d = ImageDraw.Draw(im)
        for j, w in enumerate(chunk):
            x, y = (j % 10)*cell, (j // 10)*(cell+lab)
            try:
                t = Image.open(os.path.join(ROOT, "img", slug(w["w"]) + ".png")).convert("RGBA"); t.thumbnail((cell-10, cell-10))
                bg = Image.new("RGBA", t.size, "white"); bg.alpha_composite(t); im.paste(bg.convert("RGB"), (x+5, y+5))
            except Exception: d.text((x+10, y+60), "NO IMAGE", fill="red")
            d.text((x+5, y+cell+3), f"{start+W[start:].index(w)+1} {w['w']}", fill="black")
        fn = os.path.join(out, f"sheet_{start}_{p//50+1}_刪除.png"); im.save(fn); print("縮圖表：", fn)

if __name__ == "__main__":
    main()
