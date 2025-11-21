import os

BASE_PATH = os.path.join(os.path.dirname(__file__), "..", "knowledge_base")


def load_keywords():
    """
    Membaca file vark_keywords.txt dan mengubahnya menjadi dictionary:
    {
      "visual": ["look", "diagram", ...],
      "auditory": ["listen", "hear", ...],
      ...
    }
    """
    filepath = os.path.join(BASE_PATH, "vark_keywords.txt")

    keywords = {
        "visual": [],
        "auditory": [],
        "readwrite": [],
        "kinesthetic": []
    }

    with open(filepath, "r", encoding="utf-8") as f:
        current_category = None
        
        for line in f:
            line = line.strip()
            if not line:
                continue

            # deteksi header kategori
            if line.lower().startswith("visual"):
                current_category = "visual"
                continue
            elif line.lower().startswith("auditory"):
                current_category = "auditory"
                continue
            elif line.lower().startswith("read/write") or line.lower().startswith("read") or "read" in line.lower():
                current_category = "readwrite"
                continue
            elif line.lower().startswith("kinesthetic"):
                current_category = "kinesthetic"
                continue
            
            # jika baris bukan header → masukkan ke kategori
            if current_category:
                keywords[current_category].append(line.lower())

    return keywords


def load_recommendations():
    """
    Membaca file recommendation_library.txt dan mengubahnya menjadi dictionary:
    {
      "visual": ["Use diagrams...", ...],
      "auditory": [...],
      ...
    }
    """
    filepath = os.path.join(BASE_PATH, "recommendation_library.txt")

    recommendations = {
        "visual": [],
        "auditory": [],
        "readwrite": [],
        "kinesthetic": []
    }

    with open(filepath, "r", encoding="utf-8") as f:
        current_category = None
        
        for line in f:
            line = line.strip()
            if not line:
                continue

            # deteksi header kategori
            if line.lower().startswith("visual"):
                current_category = "visual"
                continue
            elif line.lower().startswith("auditory"):
                current_category = "auditory"
                continue
            elif line.lower().startswith("read/write") or "read" in line.lower():
                current_category = "readwrite"
                continue
            elif line.lower().startswith("kinesthetic"):
                current_category = "kinesthetic"
                continue
            
            # masukkan isi rekomendasi
            if current_category:
                recommendations[current_category].append(line)

    return recommendations


def load_learning_styles():
    """
    Membaca definisi gaya belajar (opsional).
    """
    filepath = os.path.join(BASE_PATH, "learning_styles_reference.txt")

    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
    return content


# -----------------------------
# TEST LOADER
# -----------------------------
if __name__ == "__main__":
    print("=== LOAD KEYWORDS ===")
    print(load_keywords())
    print("\n=== LOAD RECOMMENDATIONS ===")
    print(load_recommendations())
    print("\n=== LEARNING STYLE DEFINITIONS ===")
    print(load_learning_styles())
