import re
from typing import List, Dict
from knowledge_loader import load_keywords, load_recommendations, load_learning_styles

try:
    from rapidfuzz import fuzz, process
    def fuzzy_ratio(a, b): return fuzz.ratio(a, b)
except Exception:
    import difflib
    def fuzzy_ratio(a, b):
        return int(difflib.SequenceMatcher(None, a, b).ratio() * 100)

# === LOAD KNOWLEDGE ===
KEYWORDS = load_keywords()           
RECOMMENDATIONS = load_recommendations()
LEARNING_STYLE_TEXT = load_learning_styles()

STYLE_LABELS = {
    "visual": "Visual",
    "auditory": "Auditory",
    "readwrite": "Read/Write",
    "kinesthetic": "Kinesthetic"
}

# --------- TEXT NORMALIZATION (ID + EN LIGHT STEMMER) ----------
ID_PREFIXES = ("meng", "meny", "men", "mem", "me", "ber", "bel", "be", "per", "pel", "pe", "ter", "di", "ke", "se")
ID_SUFFIXES = ("kan", "an", "i", "nya", "lah","in")
EN_SUFFIXES = ("ing", "ed", "es", "s")

def basic_stem_token(tok: str) -> str:
    """Sederhana tapi efektif untuk deteksi kasar ID/EN."""
    t = tok
    t = re.sub(r"[^a-z0-9]+", "", t)
    if not t: return t
    for p in ID_PREFIXES:
        if t.startswith(p) and len(t) - len(p) >= 3:
            t = t[len(p):]
            break
    for s in ID_SUFFIXES:
        if t.endswith(s) and len(t) - len(s) >= 3:
            t = t[: -len(s)]
            break
    for s in EN_SUFFIXES:
        if t.endswith(s) and len(t) - len(s) >= 3:
            t = t[: -len(s)]
            break
    t = t.replace("dengar", "dengar").replace("jelas", "jelas").replace("praktik", "praktik")
    return t

def preprocess_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    text = re.sub(r"\s+", " ", text).strip()
    return text

def tokenize(text: str) -> List[str]:
    text = preprocess_text(text)
    toks = [basic_stem_token(t) for t in text.split() if t]
    return [t for t in toks if t]

# Build normalized keyword store (tokens + phrases)
def normalize_keywords(raw: Dict[str, List[str]]) -> Dict[str, Dict[str, List[str]]]:
    """
    return: {style: {"phrases":[...normalized phrases...], "tokens":[...stemmed tokens...]}}
    """
    out = {}
    for style, items in raw.items():
        phrases = []
        tokens = []
        for it in items:
            s = preprocess_text(it)
            if " " in s:  # phrase
                phrases.append(" ".join(basic_stem_token(t) for t in s.split()))
            else:
                tokens.append(basic_stem_token(s))
        phrases = list(dict.fromkeys([p for p in phrases if p]))
        tokens  = list(dict.fromkeys([t for t in tokens if t]))
        out[style] = {"phrases": phrases, "tokens": tokens}
    return out

NK = normalize_keywords(KEYWORDS)  # precomputed

# --------- LANGUAGE DETECTION (robust) ----------
def detect_language(text: str) -> str:
    t = preprocess_text(text)
    # markers
    id_markers = [
        "saya","aku","kamu","anda","yang","dan","atau","tidak","dengan","kalau","karena","agar",
        "belajar","menulis","membaca","rangkuman","catatan","teks","mendengar","penjelasan",
        "melihat","warna","diagram","mind map","praktik","mencoba","eksperimen","langsung","materi","mengerti","mudah"
    ]
    en_markers = [
        "i","you","we","they","the","and","or","not","with","when","because","more",
        "study","learn","write","rewrite","read","summary","notes","text","listen","explain",
        "see","color","diagram","mind map","practice","try","experiment","direct","material","understand","easier"
    ]
    id_count = sum(w in t for w in id_markers)
    en_count = sum(w in t for w in en_markers)
    if id_count > en_count: return "id"
    if en_count > id_count: return "en"
    # fallback: awalan kata kerja khas Indonesia
    if re.search(r"\b(me|ber|di|ke|se|ter|pe)[a-z]{3,}", t): return "id"
    return "en"

# --------- FUZZY MATCHING SCORE ----------
def count_phrase_occurrences(norm_text_tokens: List[str], phrase: str) -> int:
    """Cari frasa pada teks yang sudah dinormalisasi (token-wise)."""
    p = phrase.split()
    if not p: return 0
    cnt = 0
    for i in range(0, len(norm_text_tokens) - len(p) + 1):
        window = norm_text_tokens[i:i+len(p)]
        # exact tokens
        if window == p:
            cnt += 1
        else:
            # allow fuzzy at phrase level
            joined_w = " ".join(window)
            joined_p = " ".join(p)
            if fuzzy_ratio(joined_w, joined_p) >= 90:
                cnt += 1
    return cnt

def score_vark(text: str) -> dict:
    """
    Hybrid scoring:
      1) phrase match (exact or fuzzy)
      2) token fuzzy match (>=88 default)
    """
    tokens = tokenize(text)
    joined = " ".join(tokens)
    scores = {s: 0 for s in ["visual", "auditory", "readwrite", "kinesthetic"]}

    for style, store in NK.items():
        # phrase scoring
        for ph in store["phrases"]:
            scores[style] += count_phrase_occurrences(tokens, ph)

        # token fuzzy scoring
        for kw in store["tokens"]:
            # exact token
            if kw in tokens:
                scores[style] += 1
                continue
            # fuzzy to each token (use max similarity within window)
            # quick filter: only compare to tokens with same first letter to speed up
            cands = [t for t in tokens if t and t[0] == kw[0]]
            if not cands: 
                # loosen filter a bit if none
                cands = tokens
            best = max((fuzzy_ratio(kw, t) for t in cands), default=0)
            if (len(kw) >= 5 and best >= 85) or (len(kw) < 5 and best >= 92):
                scores[style] += 1

    return scores

# --------- STYLE & RECOMMENDATIONS ----------
def determine_dominant_style(scores: dict,
                             combo_ratio: float = 0.6,
                             combo_min: int = 2,
                             max_styles: int = 2) -> dict:
    total = sum(scores.values())
    if total == 0:
        return {"type": "unknown", "label": "Unknown", "styles": []}
    max_score = max(scores.values())
    top_styles = [s for s, v in scores.items() if v == max_score]
    if len(top_styles) == 1:
        s = top_styles[0]
        return {"type": "single", "label": STYLE_LABELS[s], "styles": [s]}
    else:
        return {"type": "combined",
                "label": " / ".join(STYLE_LABELS[s] for s in top_styles),
                "styles": top_styles}

def select_recommendations(style_info: dict, max_per_style: int = 5, language: str = "en") -> list:
    if style_info["type"] == "unknown":
        return ([
            "Sistem tidak dapat mendeteksi gaya belajar dari deskripsi yang diberikan.",
            "Coba jelaskan lebih detail bagaimana Anda belajar, media apa yang digunakan, atau cara Anda memahami materi."
        ] if language == "id" else [
            "The system cannot detect your learning style from the description provided.",
            "Please describe your study habits in more detail, for example: how you usually study, what media you prefer, or what helps you understand faster."
        ])
    selected = []
    suffix = "indonesian" if language == "id" else "english"
    for s in style_info["styles"]:
        key = f"{s} - {suffix}".lower()
        selected.extend(RECOMMENDATIONS.get(key, [])[:max_per_style])
    # deduplicate
    seen, out = set(), []
    for r in selected:
        if r not in seen:
            seen.add(r); out.append(r)
    return out

def build_explanation(style_info: dict, scores: dict, language: str = "en") -> str:
    if style_info["type"] == "unknown":
        return "Sistem tidak dapat menentukan gaya belajar berdasarkan deskripsi." if language == "id" \
               else "The system could not determine your learning style from the given description."
    v,a,r,k = (scores.get(x,0) for x in ["visual","auditory","readwrite","kinesthetic"])
    return (f"Berdasarkan deskripsi Anda, gaya belajar dominan Anda adalah {style_info['label']}. "
            f"Detail skor → Visual: {v}, Auditory: {a}, Read/Write: {r}, Kinesthetic: {k}.") if language=="id" else \
           (f"Based on your description, your dominant learning style is {style_info['label']}. "
            f"Score details → Visual: {v}, Auditory: {a}, Read/Write: {r}, Kinesthetic: {k}.")

# --------- MAIN ANALYSIS API ----------
def analyze_text(raw_text: str) -> dict:
    lang = detect_language(raw_text)
    scores = score_vark(raw_text)
    style_info = determine_dominant_style(scores)
    recs = select_recommendations(style_info, language=lang)
    msg = build_explanation(style_info, scores, language=lang)
    return {
        "language": "Bahasa Indonesia" if lang == "id" else "English",
        "learning_style": style_info["label"],
        "scores": {
            "V": scores["visual"], "A": scores["auditory"],
            "R": scores["readwrite"], "K": scores["kinesthetic"]
        },
        "recommendations": recs,
        "message": msg
    }

# --------- LOCAL TEST ---------
if __name__ == "__main__":
    tests = [
        "saya suka dijelaskan guru dan ikut diskusi",              # Auditory (ID)
        "saya suka membaca teks dan menulis catatan rangkuman",    # Read/Write (ID)
        "aku paham kalau liat diagram warna + mind map",           # Visual (ID informal)
        "lebih ngerti kalau praktik langsung, coba dan eksperimen",# Kinesthetic (ID)
        "I understand better when I listen to explanations",       # Auditory (EN)
        "I learn by doing small projects and hands-on exercises",  # Kinesthetic (EN)
    ]
    for t in tests:
        print("\n>", t)
        print(analyze_text(t))
