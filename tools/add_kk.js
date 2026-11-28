// 從 CMU 美式發音字典（ARPAbet）自動轉成 KK 音標，寫進 words.js 每個字的 kk 欄位。
// 用法：node tools/add_kk.js <cmudict.dict 路徑>
//   字典下載：https://raw.githubusercontent.com/cmusphinx/cmudict/master/cmudict.dict
// 規則：取字典裡第一個（最常見的）唸法；單音節不標重音；主重音 ˋ、次重音 ˏ 標在該音節開頭；
//       次重音緊接在主重音前一個音節時省略（如 imagine → ɪˋmædʒən）；字尾 -əl 寫成 l̩、t/d 後的 -ən 寫成 n̩；字尾 i 寫成 ɪ。
// 查不到的字會列出來，要手動在 words.js 補 kk。
const fs = require("fs"), path = require("path");
const dictPath = process.argv[2];
if (!dictPath) { console.error("用法：node tools/add_kk.js <cmudict.dict>"); process.exit(1); }
const DICT = {};
for (const line of fs.readFileSync(dictPath, "utf8").split("\n")) {
  const m = line.match(/^(\S+)\s+(.+?)(\s+#.*)?$/); if (!m) continue;
  const w = m[1]; if (w.includes("(")) continue;   // 只用第一個唸法
  if (!DICT[w]) DICT[w] = m[2].trim().split(/\s+/);
}
const V = { AA:"ɑ", AE:"æ", AO:"ɔ", AW:"aʊ", AY:"aɪ", EH:"ɛ", EY:"e", IH:"ɪ", IY:"i", OW:"o", OY:"ɔɪ", UH:"ʊ", UW:"u" };
const C = { B:"b", CH:"tʃ", D:"d", DH:"ð", F:"f", G:"g", HH:"h", JH:"dʒ", K:"k", L:"l", M:"m", N:"n", NG:"ŋ", P:"p", R:"r",
            S:"s", SH:"ʃ", T:"t", TH:"θ", V:"v", W:"w", Y:"j", Z:"z", ZH:"ʒ" };
const ONSETS = new Set(["P R","P L","B R","B L","T R","D R","K R","K L","G R","G L","F R","F L","TH R","SH R","S P","S T","S K","S M","S N","S L","S W",
  "S P R","S T R","S K R","S P L","S K W","T W","D W","K W","G W","P Y","B Y","F Y","M Y","K Y","HH Y","V Y","G Y","N Y","L Y"]);
const legal = cs => cs.length === 0 || (cs.length === 1 && cs[0] !== "NG") || ONSETS.has(cs.join(" "));

function vowel(ph, last, nextR) {
  const base = ph.replace(/\d/, ""), st = ph.match(/\d/)[0];
  if (base === "AH") return st === "0" ? "ə" : "ʌ";
  if (base === "ER") return st === "0" ? "ɚ" : "ɝ";
  if (base === "IY" && st === "0" && last) return "ɪ";
  if ((base === "IY" || base === "IH") && nextR) return "ɪ";   // ear → ɪr（KK 慣例）
  return V[base];
}
function kkWord(phs) {
  const nuclei = phs.map((p, i) => /\d/.test(p) ? i : -1).filter(i => i >= 0);
  // 每個音節的起點：兩個母音之間的子音，盡量多分給後一個音節（只要是合法的字首子音組合）
  const starts = [0];
  for (let k = 1; k < nuclei.length; k++) {
    const a = nuclei[k - 1] + 1, b = nuclei[k];
    let s = b; while (s > a && legal(phs.slice(s - 1, b))) s--;
    starts.push(s);
  }
  const stress = nuclei.map(i => phs[i].match(/\d/)[0]);
  // 只留最後一個主重音（前面的改成次重音，如 engineer、seventeen）；主重音後面的次重音不標（如 tomato、hospital）
  const lastP = stress.lastIndexOf("1");
  for (let k = 0; k < stress.length; k++) {
    if (stress[k] === "1" && k < lastP) stress[k] = "2";
    else if (stress[k] === "2" && k > lastP && lastP >= 0) stress[k] = "0";
  }
  let out = "";
  for (let k = 0; k < nuclei.length; k++) {
    const seg = phs.slice(starts[k], k + 1 < nuclei.length ? starts[k + 1] : phs.length);
    let mark = "";
    if (nuclei.length > 1) {
      if (stress[k] === "1") mark = "ˋ";
      else if (stress[k] === "2" && stress[k + 1] !== "1") mark = "ˏ";
    }
    const isLast = k === nuclei.length - 1;
    let txt = seg.map((p, j) => /^ER0$/.test(p.replace(/\d/, stress[k] || "0")) && /\d/.test(phs[starts[k] + j + 1] || "") ? "ər"   // er 後面接母音：寫成 ər（history、camera）
      : /\d/.test(p) ? vowel(p.replace(/\d/, stress[k]), isLast && j === seg.length - 1, phs[starts[k] + j + 1] === "R") : C[p]).join("");
    // 字尾成音節子音：-əl → l̩；t/d 後的 -ən → n̩
    if (isLast && nuclei.length > 1 && seg.length >= 3 && /əlz?$/.test(txt)) txt = txt.replace(/əl(z?)$/, "l̩$1");
    if (isLast && nuclei.length > 1) txt = txt.replace(/^([td])əd$/, "$1ɪd").replace(/^(s|z|ʃ|tʃ|dʒ)əz$/, "$1ɪz");   // excited、glasses
    if (isLast && nuclei.length > 1 && txt === "tən") txt = "tn̩";
    if (isLast && nuclei.length > 1 && txt === "dən") txt = "dn̩";
    out += mark + txt;
  }
  return out;
}
// 字典第一個唸法不是我們要的、或自動切音節不準的字，直接指定
const OVERRIDE = {
  "read": "rid",            // 字典第一個是過去式 red
  "wind": "wɪnd",           // 字典第一個是動詞「上發條」
  "bathroom": "ˋbæθˏrum",   // 複合字，自動切成 bæ|θrum 不對
  "bedroom": "ˋbɛdˏrum",
  "tomorrow": "təˋmɑro",
  "rabbit": "ˋræbɪt",
  "jacket": "ˋdʒækɪt",
  "library": "ˋlaɪˏbrɛrɪ",
  "restaurant": "ˋrɛstərənt",
  "giraffe": "dʒəˋræf",
  "february": "ˋfɛbrʊˏɛrɪ",
  "january": "ˋdʒænjʊˏɛrɪ",
  "sometimes": "ˋsʌmˏtaɪmz",
  "usually": "ˋjuʒʊəlɪ",
  "kangaroo": "ˏkæŋgəˋru",
  "toothbrush": "ˋtuθˏbrʌʃ",
  "whiteboard": "ˋwaɪtˏbord",
  "bathtub": "ˋbæθˏtʌb",
  "worried": "ˋwɝɪd",
  "toothache": "ˋtuθˏek",
  "stomachache": "ˋstʌməkˏek",
  "hoodie": "ˋhʊdɪ",
  "dodgeball": "ˋdɑdʒˏbɔl",
  "lychee": "ˋlitʃɪ",
  "seahorse": "ˋsiˏhɔrs",
  "sharpener": "ˋʃɑrpənɚ",
  "highlighter": "ˋhaɪˏlaɪtɚ",
  "ladybug": "ˋledɪˏbʌg",
  "jellyfish": "ˋdʒɛlɪˏfɪʃ",
  "lollipop": "ˋlɑlɪˏpɑp",
  "gorilla": "gəˋrɪlə",
  "microwave": "ˋmaɪkrəˏwev",
  "toothpaste": "ˋtuθˏpest",
  "textbook": "ˋtɛkstˏbʊk",
  "hallway": "ˋhɔlˏwe",
  "stapler": "ˋsteplɚ",
  "fingernail": "ˋfɪŋgɚˏnel",
  "wheelchair": "ˋwilˏtʃɛr",
  "exercise": "ˋɛksɚˏsaɪz",
  "costume": "ˋkɑstum",
  "kindergarten": "ˋkɪndɚˏgɑrtn̩",
  "sidewalk": "ˋsaɪdˏwɔk",
  "highway": "ˋhaɪˏwe",
  "celebrate": "ˋsɛləˏbret",
  "correct": "kəˋrɛkt",
  "weekday": "ˋwikˏde",
  "someday": "ˋsʌmˏde",
  "sunshine": "ˋsʌnˏʃaɪn",
  "forever": "fɚˋɛvɚ",
  "princess": "ˋprɪnsɪs",
  "astronaut": "ˋæstrəˏnɔt",
  "fisherman": "ˋfɪʃɚmən",
  "peacock": "ˋpiˏkɑk",
  "starfish": "ˋstɑrˏfɪʃ",
  "cockroach": "ˋkɑkˏrotʃ",
  "apologize": "əˋpɑləˏdʒaɪz",
  "pretend": "prɪˋtɛnd",
  "prepare": "prɪˋpɛr",
  "refuse": "rɪˋfjuz",
  "magazine": "ˏmægəˋzin",
  "newspaper": "ˋnuzˏpepɚ",
  "seafood": "ˋsiˏfud",
  "laptop": "ˋlæpˏtɑp",
  "headphones": "ˋhɛdˏfonz",
  "password": "ˋpæsˏwɝd",
  "online": "ˋɑnˏlaɪn",
  "download": "ˋdaʊnˏlod",
  "everywhere": "ˋɛvrɪˏhwɛr",
  "eyelash": "ˋaɪˏlæʃ",
  "awful": "ˋɔfl̩",
  "unhappy": "ʌnˋhæpɪ",
  "unfair": "ʌnˋfɛr",
  "unkind": "ʌnˋkaɪnd",
  "unusual": "ʌnˋjuʒʊəl",
  "curious": "ˋkjʊrɪəs",
  "aquarium": "əˋkwɛrɪəm",
  "actually": "ˋæktʃʊəlɪ",
  "coconut": "ˋkokəˏnʌt",
  "really": "ˋriəlɪ",
  "ostrich": "ˋɑstrɪtʃ",
  // 第十二～十七批（2026-11-28）
  "dragonfly": "ˋdrægənˏflaɪ",
  "persimmon": "pɚˋsɪmən",
  "mrt": "ˏɛmɑrˋti",
  "zookeeper": "ˋzuˏkipɚ",
  "hedgehog": "ˋhɛdʒˏhɑg",
  "chipmunk": "ˋtʃɪpˏmʌŋk",
  "firefly": "ˋfaɪrˏflaɪ",
  "cupcake": "ˋkʌpˏkek",
  "meatball": "ˋmitˏbɔl",
  "grapefruit": "ˋgrepˏfrut",
  "eggplant": "ˋɛgˏplænt",
  "doorbell": "ˋdɔrˏbɛl",
  "barbershop": "ˋbɑrbɚˏʃɑp",
  "lighthouse": "ˋlaɪtˏhaʊs",
  "garage": "gəˋrɑʒ",
  "essay": "ˋɛse",
  "vocabulary": "vəˋkæbjəˏlɛrɪ",
  "report card": "rɪˋpɔrt kɑrd",
  "x-ray": "ˋɛksˏre",
  "high-speed rail": "ˋhaɪˋspid rel",
  "president": "ˋprɛzədənt",
  "programmer": "ˋproˏgræmɚ",
  "underline": "ˏʌndɚˋlaɪn",
  "review": "rɪˋvju",
  "responsible": "rɪˋspɑnsəbl̩",
  "hardworking": "ˋhɑrdˋwɝkɪŋ",
  "outgoing": "ˋaʊtˏgoɪŋ",
  "sloth": "slɔθ",
  "teammate": "ˋtimˏmet",
  "decade": "ˋdɛked",
  "nowadays": "ˋnaʊəˏdez",
  "sunrise": "ˋsʌnˏraɪz",
  "daytime": "ˋdeˏtaɪm",
  "deadline": "ˋdɛdˏlaɪn",
  "unlock": "ʌnˋlɑk",
  "coupon": "ˋkupɑn",
  "vacuum": "ˋvækjʊəm",
  "crooked": "ˋkrʊkɪd",
  "neighborhood": "ˋnebɚˏhʊd",
  "passport": "ˋpæsˏpɔrt",
  "suitcase": "ˋsutˏkes",
  "karate": "kəˋrɑtɪ",
  "cycling": "ˋsaɪklɪŋ",
  "marathon": "ˋmærəˏθɑn",
  "audience": "ˋɔdɪəns",
  "electricity": "ˏilɛkˋtrɪsətɪ",
  "microscope": "ˋmaɪkrəˏskop",
  "telescope": "ˋtɛləˏskop",
  "wildlife": "ˋwaɪldˏlaɪf",
  "recycling bin": "riˋsaɪklɪŋ bɪn",
  "personal": "ˋpɝsn̩l̩",
  "separate": "ˋsɛpərɪt",
  "raw": "rɔ",
  "turn around": "tɝn əˋraʊnd",
  "especially": "əˋspɛʃəlɪ",
  "anyway": "ˋɛnɪˏwe",
  "someone": "ˋsʌmˏwʌn",
  "anyone": "ˋɛnɪˏwʌn",
  "everyone": "ˋɛvrɪˏwʌn",
  "everything": "ˋɛvrɪˏθɪŋ",
  "anything": "ˋɛnɪˏθɪŋ",
  "nobody": "ˋnoˏbɑdɪ",
  "upload": "ˋʌpˏlod",
  "wi-fi": "ˋwaɪˏfaɪ",
  "woodpecker": "ˋwʊdˏpɛkɚ",
  "hummingbird": "ˋhʌmɪŋˏbɝd",
  "sweatpants": "ˋswɛtˏpænts",
  "sunglasses": "ˋsʌnˏglæsɪz",
  "hairdresser": "ˋhɛrˏdrɛsɚ",
  "homesick": "ˋhomˏsɪk",
  "snowman": "ˋsnoˏmæn",
  "forecast": "ˋfɔrˏkæst",
  "awkward": "ˋɔkwɚd",
  "operation": "ˏɑpəˋreʃən",
  "geography": "dʒɪˋɑgrəfɪ",
  "creative": "krɪˋetɪv",
  "video call": "ˋvɪdɪˏo kɔl",
  "energetic": "ˏɛnɚˋdʒɛtɪk",
};
const file = path.join(__dirname, "..", "words.js");
let src = fs.readFileSync(file, "utf8");
const missing = [];
src = src.replace(/^(\s*\{w:"([^"]+)".*?)(,\s*kk:"[^"]*")?\}(,?)\s*$/gm, (all, head, w, oldkk, comma) => {
  if (OVERRIDE[w.toLowerCase()]) return `${head}, kk:"${OVERRIDE[w.toLowerCase()]}"}${comma}`;
  const parts = w.toLowerCase().split(/\s+/);
  const ph = parts.map(p => DICT[p]);
  if (ph.some(x => !x)) { missing.push(w); return all; }
  return `${head}, kk:"${ph.map(kkWord).join(" ")}"}${comma}`;
});
fs.writeFileSync(file, src);
console.log(missing.length ? "查不到：" + missing.join("、") : "全部查到");
