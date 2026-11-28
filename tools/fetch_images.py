"""幫還沒有圖的單字到 ARASAAC 找圖、下載到 img/<slug>.png，並把候選圖記到 img_candidates.json（給換圖檢查頁用）。

用法（在 repo 根目錄）：python3 tools/fetch_images.py
- 單字從 words.js 讀（用 node 解析）；已經有 img/<slug>.png 或標了 noimg 的字會跳過
- ARASAAC 圖片伺服器會擋 Python urllib（403），所以一律用 curl
- 搜尋用英式說法比較找得到，QUERY 裡放替代關鍵字（依序試）
- 挑圖：關鍵字完全相同 > 開頭相同；排除 sex／violence；schematic（線稿）扣分
- 找不到圖的字會列出來，再決定要換關鍵字或標 noimg
"""
import json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUERY = {
    "potato chips": ["crisps", "potato chips"],
    "eggplant": ["aubergine", "eggplant"],
    "green onion": ["spring onion", "leek"],
    "apartment": ["flat", "apartment"],
    "elevator": ["lift", "elevator"],
    "garbage truck": ["dustcart", "rubbish truck", "garbage truck"],
    "sweatpants": ["tracksuit bottoms", "tracksuit"],
    "tank top": ["vest top", "sleeveless shirt", "tank top"],
    "gym class": ["physical education", "PE"],
    "mrt": ["underground", "metro"],
    "high-speed rail": ["high speed train", "train"],
    "line up": ["queue", "line up"],
    "fill out": ["fill in", "fill out"],
    "vacuum": ["hoover", "vacuum"],
    "recycling bin": ["recycling bin", "recycling"],
    "cutting board": ["chopping board", "cutting board"],
    "napkin": ["serviette", "napkin"],
    "stove": ["cooker", "stove"],
    "pan": ["frying pan", "pan"],
    "game console": ["games console", "video game"],
    "comic book": ["comic", "comic book"],
    "jogging": ["jog", "jogging"],
    "cycling": ["cycling", "cycle"],
    "skating": ["ice skating", "skate"],
    "skiing": ["ski", "skiing"],
    "diving": ["scuba diving", "dive"],
    "zookeeper": ["zoo keeper", "zookeeper"],
    "programmer": ["computer programmer", "programmer"],
    "best friend": ["best friend", "friends"],
    "tour guide": ["tour guide", "guide"],
    "teammate": ["team mate", "team"],
    "toy store": ["toy shop", "toy store"],
    "flower shop": ["florist's", "florist", "flower shop"],
    "barbershop": ["barber's", "barber"],
    "harbor": ["harbour", "port"],
    "neighborhood": ["neighbourhood", "neighborhood"],
    "wi-fi": ["wifi", "wi-fi"],
    "valentine's day": ["valentine's day", "valentine"],
    "report card": ["school report", "report card"],
    "leggings": ["leggings", "tights"],
    "air conditioner": ["air conditioning", "air conditioner"],
    "rice ball": ["onigiri", "rice ball"],
    "beef noodles": ["noodle soup", "noodles"],
    "meatball": ["meatballs", "meatball"],
    "nut": ["nuts", "nut"],
    "cream": ["whipped cream", "cream"],
    "mittens": ["mittens", "mitten"],
    "tissue": ["tissue", "tissues"],
    "shaved ice": ["shaved ice", "crushed ice"],
    "milk tea": ["milk tea", "tea with milk"],
    "soy milk": ["soya milk", "soy milk"],
    "plastic bag": ["plastic bag", "bag"],
    "price tag": ["price tag", "label"],
    "lie down": ["lie down", "lying down"],
    "put away": ["put away", "tidy up"],
    "take out": ["take out the rubbish", "take out"],
    "throw away": ["throw away", "throw in the bin"],
    "get on": ["get on the bus", "get on"],
    "get off": ["get off the bus", "get off"],
    "turn down": ["turn down the volume", "turn down"],
    "hand in": ["hand in", "give"],
    "write down": ["write down", "write"],
    "set up": ["set up", "put up a tent"],
    "give back": ["give back", "return"],
    "turn around": ["turn around", "turn"],
    "put down": ["put down", "leave"],
    "slow down": ["slow down", "slow"],
    "calm down": ["calm down", "calm"],
    "show up": ["arrive", "show up"],
    "parking lot": ["car park", "parking"],
    "sidewalk": ["pavement", "sidewalk"],
    "garbage": ["rubbish", "garbage"],
    "laundry": ["washing", "laundry"],
    "cracker": ["cracker", "biscuit"],
    "soda": ["fizzy drink", "soft drink", "soda"],
    "pharmacy": ["chemist's", "pharmacy"],
    "highway": ["motorway", "highway"],
    "hair salon": ["hairdresser's", "hairdresser"],
    "amusement park": ["theme park", "funfair", "amusement park"],
    "hot pot": ["hotpot", "fondue"],
    "lunch box": ["lunchbox", "lunch box"],
    "paper clip": ["paperclip", "clip"],
    "sharpener": ["pencil sharpener", "sharpener"],
    "mail": ["post", "mail", "letter"],
    "chore": ["housework", "chores"],
    "omelet": ["omelette"],
    "color": ["colour", "colours"],
    "gray": ["grey"],
    "colorful": ["colourful", "colours"],
    "turn on": ["switch on", "turn on"],
    "turn off": ["switch off", "turn off"],
    "clean up": ["tidy up", "clean up"],
    "seat belt": ["seatbelt", "seat belt"],
    "kindergarten": ["nursery school", "kindergarten"],
    "photo": ["photograph", "photo"],
    "eyelash": ["eyelashes", "eyelash"],
    "fingernail": ["nail", "fingernail"],
    "vest": ["waistcoat", "vest"],
    "purse": ["handbag", "purse"],
    "embarrassed": ["embarrassed", "shame"],
    "breath": ["breathe", "breath"],
    "neat": ["tidy", "neat"],
    "lollipop": ["lollipop", "lolly"],
    "gum": ["chewing gum", "gum"],
    "bun": ["bun", "bread roll"],
    "ketchup": ["ketchup", "tomato sauce"],
    "pudding": ["flan", "creme caramel", "pudding"],
    "rooster": ["cockerel", "rooster"],
    "hippo": ["hippopotamus", "hippo"],
    "rhino": ["rhinoceros", "rhino"],
    "worm": ["earthworm", "worm"],
    "ladybug": ["ladybird", "ladybug"],
    "hanger": ["coat hanger", "hanger"],
    "hair dryer": ["hairdryer", "hair dryer"],
    "microwave": ["microwave oven", "microwave"],
    "gym": ["gym", "sports hall", "gymnasium"],
    "hallway": ["corridor", "hallway"],
    "principal": ["head teacher", "headmaster", "principal"],
    "pea": ["peas", "pea"],
    "bean": ["beans", "bean"],
    "reporter": ["journalist", "reporter"],
    "guard": ["security guard", "guard"],
    "prize": ["prize", "trophy"],
    "dishes": ["dishes", "washing up"],
    "textbook": ["textbook", "book"],
    "meal": ["meal", "food"],
    "wake up": ["wake up", "get up"],
    "run away": ["run away", "flee"],
    "take off": ["take off", "undress"],
    "put on": ["put on", "dress"],
    "sit down": ["sit down", "sit"],
    "stand up": ["stand up", "stand"],
    "try on": ["try on", "fitting room"],
    "pick up": ["pick up", "collect"],
    "selfie": ["selfie", "photograph"],
    "app": ["app", "application"],
    "charger": ["charger", "mobile charger"],
    "country": ["country", "flags"],
    "bento": ["lunchbox", "packed lunch"],
    "fried chicken": ["fried chicken", "chicken"],
    "soy sauce": ["soy sauce", "sauce"],
    "sweet potato": ["sweet potato"],
    "bubble tea": ["bubble tea", "milkshake"],
    "apron": ["apron"],
    "wooden": ["wood", "wooden"],
    "ancient": ["ancient", "pyramid"],
    "unhappy": ["unhappy", "sad"],
    "quickly": ["fast", "quickly"],
    "slowly": ["slow", "slowly"],
    "quietly": ["silence", "quiet"],
    "loudly": ["loud", "shout"],
    "together": ["together", "group"],
    "fall": ["autumn"], "soccer": ["football", "soccer"], "truck": ["truck", "lorry"], "subway": ["underground", "metro", "subway"],
    "airplane": ["plane", "aeroplane", "airplane"], "motorcycle": ["motorbike", "motorcycle"], "store": ["shop", "store"],
    "chef": ["cook", "chef"], "police officer": ["police officer", "policeman", "police"], "fridge": ["fridge", "refrigerator"],
    "cereal": ["cereal", "cereals"], "hot dog": ["hot dog", "hotdog"], "ice cream": ["ice cream", "ice-cream"],
    "grape": ["grapes", "grape"], "chopsticks": ["chopsticks"], "candy": ["sweet", "candy"], "cookie": ["biscuit", "cookie"],
    "rainy": ["rainy", "rain"], "cloudy": ["cloudy", "cloud"], "windy": ["windy", "wind"], "snowy": ["snowy", "snow"],
    "post office": ["post office"], "firefighter": ["firefighter", "fireman"], "mail carrier": ["postman"],
    "trash can": ["bin", "rubbish bin", "trash can"], "closet": ["wardrobe", "closet"], "donut": ["doughnut", "donut"],
    "light": ["light bulb", "light"], "cafeteria": ["canteen", "dining room"], "fan": ["fan", "electric fan"],
    "muffin": ["muffin", "cupcake"], "dumpling": ["dumpling", "dumplings"], "faucet": ["tap", "faucet"],
    "sneakers": ["trainers", "sneakers", "sports shoes"], "sweater": ["jumper", "sweater"], "hoodie": ["sweatshirt", "hoodie"],
    "flashlight": ["torch", "flashlight"], "line": ["queue"], "vacation": ["holidays", "vacation"], "mall": ["shopping centre", "shopping mall"],
    "gas station": ["petrol station", "gas station"], "ping-pong": ["table tennis", "ping pong"], "soccer": ["football", "soccer"],
    "cell phone": ["mobile phone"], "french fries": ["chips"], "candy": ["sweet", "candy"],
}
CAND_N = 8

def slug(w): return re.sub(r"^-|-$", "", re.sub(r"[^a-z0-9]+", "-", w.lower()))

def curl_json(url):
    r = subprocess.run(["curl", "-s", "--max-time", "20", url], capture_output=True, text=True)
    try: return json.loads(r.stdout)
    except Exception: return []

def search(q):
    d = curl_json("https://api.arasaac.org/api/pictograms/en/search/" + q.replace(" ", "%20"))
    if not isinstance(d, list): return []
    out = []
    for i, p in enumerate(d):
        if p.get("sex") or p.get("violence"): continue
        kws = [str(k.get("keyword", "")).lower() for k in p.get("keywords", [])]
        s = 0
        if q.lower() in kws: s += 100
        elif any(k.startswith(q.lower()) for k in kws): s += 40
        if p.get("schematic"): s -= 30
        s -= i  # 搜尋結果原本的順序
        out.append((s, p["_id"]))
    return [pid for s, pid in sorted(out, reverse=True)]

def main():
    words = json.loads(subprocess.run(["node", "-e", "global.window={};require('./words.js');console.log(JSON.stringify(window.WORD_DATA))"],
                                      cwd=ROOT, capture_output=True, text=True, check=True).stdout)
    cpath = os.path.join(ROOT, "img_candidates.json")
    cands = json.load(open(cpath, encoding="utf-8")) if os.path.exists(cpath) else {}
    missing = []
    for w in words:
        if w.get("noimg"): continue
        sl = slug(w["w"]); dest = os.path.join(ROOT, "img", sl + ".png")
        if os.path.exists(dest): continue
        ids = []
        for q in QUERY.get(w["w"].lower(), [w["w"].lower()]):
            for pid in search(q):
                if pid not in ids: ids.append(pid)
            if len(ids) >= CAND_N: break
        if not ids: missing.append(w["w"]); continue
        cands[w["w"]] = ids[:CAND_N]
        subprocess.run(["curl", "-s", "--max-time", "30", "-o", dest, f"https://static.arasaac.org/pictograms/{ids[0]}/{ids[0]}_500.png"], check=False)
        print("ok", w["w"], ids[0], flush=True)
    json.dump(cands, open(cpath, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("找不到圖：" + ("、".join(missing) if missing else "無"))

if __name__ == "__main__":
    main()
