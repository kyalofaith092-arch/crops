#!/usr/bin/env python3
"""
CropDoc - a simple chatbot for diagnosing common crop problems.

How it works:
  1. You describe the problem in plain English (e.g. "my maize leaves have holes
     and sawdust-like droppings").
  2. The bot detects the crop (if mentioned) and scores every problem in its
     knowledge base by how many symptom keywords match.
  3. It replies with the most likely causes, treatment and prevention tips.

No external libraries needed. Run:  python crops.py
Extend it by adding entries to KNOWLEDGE_BASE below.
"""

import re

# ----------------------------------------------------------------------------
# KNOWLEDGE BASE  (add your own problems here)
# crops: list of crops it affects, or ["any"] for general problems
# symptoms: keywords/phrases; the more that match, the higher the score
# ----------------------------------------------------------------------------
KNOWLEDGE_BASE = [
    {
        "name": "Fall armyworm",
        "type": "Pest",
        "crops": ["maize", "sorghum", "rice", "millet"],
        "symptoms": ["holes", "ragged", "sawdust", "frass", "droppings", "whorl",
                     "caterpillar", "worm", "chewed", "window", "larvae"],
        "solution": [
            "Scout early: check 20 plants in a W-pattern and look inside the whorl.",
            "Hand-pick and crush larvae on small farms; apply dry sand or ash into the whorl.",
            "Use biopesticides (Bt, neem extract) or a registered insecticide targeted at the whorl, early morning or evening.",
        ],
        "prevention": "Plant early and at the same time as neighbours, rotate with legumes, and intercrop with desmodium or beans.",
    },
    {
        "name": "Maize streak virus",
        "type": "Disease",
        "crops": ["maize"],
        "symptoms": ["streak", "streaks", "yellow", "stripes", "stunted", "leafhopper", "broken lines"],
        "solution": [
            "There is no cure; uproot and destroy badly infected plants.",
            "Control leafhoppers (the vector) early in the season.",
        ],
        "prevention": "Use streak-resistant or tolerant varieties and plant early.",
    },
    {
        "name": "Maize lethal necrosis (MLN)",
        "type": "Disease",
        "crops": ["maize"],
        "symptoms": ["mottling", "dry", "drying", "dead heart", "yellowing from edges", "necrosis", "dying", "chlorotic"],
        "solution": [
            "Uproot and destroy infected plants; do not feed them to livestock.",
            "Report to your local agricultural extension officer.",
        ],
        "prevention": "Use certified, MLN-tolerant seed, rotate with non-cereal crops and control insect vectors.",
    },
    {
        "name": "Gray leaf spot / Northern leaf blight",
        "type": "Fungal disease",
        "crops": ["maize"],
        "symptoms": ["spots", "lesions", "rectangular", "cigar", "gray", "grey", "tan", "brown patches", "blight"],
        "solution": [
            "Apply a registered fungicide at first signs if the disease is spreading up the plant.",
            "Remove and bury heavily infected residue after harvest.",
        ],
        "prevention": "Rotate crops, use resistant hybrids, and avoid planting maize after maize in the same field.",
    },
    {
        "name": "Late blight",
        "type": "Fungal-like disease",
        "crops": ["tomato", "potato"],
        "symptoms": ["dark", "water-soaked", "blotches", "white mold", "rot", "blight", "black patches", "spreading fast", "wet"],
        "solution": [
            "Remove and destroy infected plants/leaves; do not compost them.",
            "Spray protective/systemic fungicides (e.g. mancozeb, copper-based) following the label and rotate active ingredients.",
        ],
        "prevention": "Use certified seed, avoid overhead irrigation, space plants for airflow, and hill potatoes well.",
    },
    {
        "name": "Early blight",
        "type": "Fungal disease",
        "crops": ["tomato", "potato"],
        "symptoms": ["concentric", "rings", "target", "bullseye", "lower leaves", "yellow halo", "spots"],
        "solution": [
            "Remove affected lower leaves and mulch to stop soil splash.",
            "Apply a fungicide such as chlorothalonil or copper at first signs.",
        ],
        "prevention": "Rotate for 2-3 years away from tomato/potato, water at the base, and stake plants.",
    },
    {
        "name": "Bacterial wilt",
        "type": "Bacterial disease",
        "crops": ["tomato", "potato", "pepper", "eggplant"],
        "symptoms": ["wilt", "wilting", "sudden", "collapse", "green leaves", "slime", "ooze", "stem cut", "milky"],
        "solution": [
            "Uproot and destroy wilted plants including roots; avoid moving soil from the infected area.",
            "Do not replant solanaceous crops (tomato, potato, pepper) there.",
        ],
        "prevention": "Rotate with cereals or brassicas for 3+ years, use grafted/resistant varieties, and improve drainage.",
    },
    {
        "name": "Tomato leaf curl / whitefly-borne virus",
        "type": "Virus / Pest",
        "crops": ["tomato", "pepper"],
        "symptoms": ["curl", "curling", "crinkled", "upward", "whitefly", "white flies", "stunted", "sticky", "honeydew"],
        "solution": [
            "Control whiteflies with yellow sticky traps, neem oil or insecticidal soap.",
            "Remove and destroy infected plants early.",
        ],
        "prevention": "Use insect nets in nurseries, resistant varieties, and keep weeds down around the field.",
    },
    {
        "name": "Blossom end rot (calcium problem)",
        "type": "Nutrient / water disorder",
        "crops": ["tomato", "pepper"],
        "symptoms": ["bottom", "blossom end", "black bottom", "sunken", "leathery", "fruit rot", "dark spot on fruit"],
        "solution": [
            "Water consistently; irregular watering blocks calcium uptake.",
            "Mulch to keep soil moisture even and add calcium (lime/gypsum) if soil is deficient.",
        ],
        "prevention": "Avoid excess nitrogen, keep soil pH around 6.0-6.8 and water evenly.",
    },
    {
        "name": "Aphids",
        "type": "Pest",
        "crops": ["any"],
        "symptoms": ["aphid", "aphids", "tiny insects", "clusters", "sticky", "honeydew", "curled leaves", "ants", "sooty"],
        "solution": [
            "Spray with a strong jet of water, then use soapy water or neem oil.",
            "Encourage ladybirds and lacewings; use a registered insecticide only for heavy infestations.",
        ],
        "prevention": "Avoid over-fertilizing with nitrogen and inspect new growth weekly.",
    },
    {
        "name": "Spider mites",
        "type": "Pest",
        "crops": ["any"],
        "symptoms": ["webbing", "web", "fine webs", "stippling", "tiny dots", "bronze", "dusty", "hot dry"],
        "solution": [
            "Spray the underside of leaves with water, neem oil or insecticidal soap.",
            "Use a miticide for severe cases, rotating products.",
        ],
        "prevention": "Keep plants well watered during hot spells and avoid dusty conditions.",
    },
    {
        "name": "Bean rust / angular leaf spot",
        "type": "Fungal disease",
        "crops": ["beans", "bean"],
        "symptoms": ["rust", "orange", "reddish", "pustules", "powder", "angular", "spots", "brown spots"],
        "solution": [
            "Spray a registered fungicide at early signs.",
            "Avoid working in the field when leaves are wet to prevent spread.",
        ],
        "prevention": "Use resistant varieties, rotate with cereals, and remove crop residue.",
    },
    {
        "name": "Bean stem maggot / root rot",
        "type": "Pest / Disease",
        "crops": ["beans", "bean"],
        "symptoms": ["seedlings", "wilting seedlings", "swollen stem", "stem base", "root rot", "rotten roots", "damping", "dying young"],
        "solution": [
            "Earth up stems to encourage new roots.",
            "Remove badly affected plants and improve drainage.",
        ],
        "prevention": "Use treated seed, plant in well-drained soil and rotate crops.",
    },
    {
        "name": "Diamondback moth / cabbage worms",
        "type": "Pest",
        "crops": ["cabbage", "kale", "sukuma", "sukuma wiki", "brassica"],
        "symptoms": ["holes", "worms", "green worms", "caterpillar", "chewed", "lace", "window", "droppings"],
        "solution": [
            "Hand-pick larvae and use Bt (Bacillus thuringiensis) or neem sprays.",
            "Rotate insecticide types to prevent resistance.",
        ],
        "prevention": "Intercrop with onions/coriander, use insect nets and avoid continuous brassica planting.",
    },
    {
        "name": "Nitrogen deficiency",
        "type": "Nutrient deficiency",
        "crops": ["any"],
        "symptoms": ["pale", "yellowing", "yellow", "older leaves", "lower leaves", "slow growth", "stunted", "light green"],
        "solution": [
            "Top-dress with CAN, urea or well-decomposed manure and water in.",
            "Foliar feeds give a quick temporary boost.",
        ],
        "prevention": "Do a soil test, add organic matter, and rotate with legumes.",
    },
    {
        "name": "Phosphorus deficiency",
        "type": "Nutrient deficiency",
        "crops": ["any"],
        "symptoms": ["purple", "purplish", "reddish", "dark green", "stunted", "poor roots", "delayed maturity"],
        "solution": [
            "Apply DAP/TSP or compost at planting; place it near the roots.",
            "Check soil pH, as acidic soils lock up phosphorus (liming may help).",
        ],
        "prevention": "Apply phosphorus at planting and do regular soil tests.",
    },
    {
        "name": "Potassium deficiency",
        "type": "Nutrient deficiency",
        "crops": ["any"],
        "symptoms": ["scorched", "burnt edges", "edges brown", "margins", "yellow edges", "leaf edges", "curled edges"],
        "solution": [
            "Apply muriate of potash (MOP) or sulphate of potash, or wood ash in small amounts.",
        ],
        "prevention": "Add compost, return crop residues and test soil every season.",
    },
    {
        "name": "Powdery mildew",
        "type": "Fungal disease",
        "crops": ["any"],
        "symptoms": ["white powder", "powdery", "white coating", "flour", "white patches", "dusty white"],
        "solution": [
            "Spray with sulphur-based fungicide, potassium bicarbonate, or diluted milk solution (1:9) for mild cases.",
            "Remove badly infected leaves.",
        ],
        "prevention": "Improve air circulation, avoid crowding, and water in the morning.",
    },
    {
        "name": "Drought / water stress",
        "type": "Environmental",
        "crops": ["any"],
        "symptoms": ["drought", "dry soil", "wilting midday", "no rain", "cracked", "droop", "drooping", "dry spell"],
        "solution": [
            "Irrigate deeply, less often; water early morning or evening.",
            "Mulch heavily to hold moisture.",
        ],
        "prevention": "Use drought-tolerant varieties, conserve water with pits/terraces, and add organic matter.",
    },
    {
        "name": "Waterlogging / poor drainage",
        "type": "Environmental",
        "crops": ["any"],
        "symptoms": ["waterlogged", "flooded", "standing water", "heavy rain", "yellow after rain", "swampy", "poor drainage"],
        "solution": [
            "Dig drainage channels and use raised beds.",
            "Avoid walking on wet soil and watch for secondary root rots.",
        ],
        "prevention": "Plant on ridges or raised beds and improve soil structure with organic matter.",
    },
    {
        "name": "Weed competition",
        "type": "Weeds",
        "crops": ["any"],
        "symptoms": ["weeds", "weed", "striga", "witchweed", "grass", "overgrown", "choking"],
        "solution": [
            "Weed early (first 4-6 weeks are critical) by hand, hoe or approved herbicide.",
            "For striga, uproot before seeding and use tolerant varieties.",
        ],
        "prevention": "Mulch, use correct plant spacing, rotate crops and use clean seed.",
    },
    {
        "name": "Soil acidity",
        "type": "Soil problem",
        "crops": ["any"],
        "symptoms": ["acid", "acidic", "low ph", "poor yield despite fertilizer", "sour soil", "aluminium"],
        "solution": [
            "Test soil pH, then apply agricultural lime in the recommended amount.",
        ],
        "prevention": "Use lime regularly on acidic soils and avoid over-using acidifying fertilizers.",
    },
]

KNOWN_CROPS = sorted({
    c for p in KNOWLEDGE_BASE for c in p["crops"] if c != "any"
})

STOPWORDS = {"the", "a", "an", "is", "are", "my", "on", "in", "of", "and", "has",
             "have", "with", "to", "it", "its", "i", "me", "very", "some", "from"}

GREETINGS = {"hi", "hello", "hey", "habari", "jambo", "good morning", "good evening"}


def normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9\s\-]", " ", text.lower())


def detect_crop(text: str):
    t = " " + normalize(text) + " "
    for crop in sorted(KNOWN_CROPS, key=len, reverse=True):
        if f" {crop} " in t or f" {crop}s " in t:
            return crop
    return None


def score_problem(problem: dict, text: str, crop):
    t = " " + normalize(text) + " "
    hits = [kw for kw in problem["symptoms"] if kw in t]
    if not hits:
        return 0.0, []
    score = float(len(hits))
    if crop:
        if crop in problem["crops"]:
            score += 1.5                      # specific to this crop
        elif "any" not in problem["crops"]:
            score *= 0.2                      # crop-specific but wrong crop
    return score, hits


def diagnose(text: str, crop=None, top_n: int = 2):
    results = []
    for p in KNOWLEDGE_BASE:
        s, hits = score_problem(p, text, crop)
        if s > 0:
            results.append((s, p, hits))
    results.sort(key=lambda x: x[0], reverse=True)
    return results[:top_n]


def format_answer(results, crop) -> str:
    best_score = results[0][0]
    lines = []
    for i, (score, p, hits) in enumerate(results):
        if i > 0 and score < best_score * 0.6:
            continue                          # skip weak runner-ups
        label = "Most likely" if i == 0 else "Also possible"
        lines.append(f"\n{label}: {p['name']} ({p['type']})")
        lines.append(f"  Matched symptoms: {', '.join(hits)}")
        lines.append("  What to do:")
        for step in p["solution"]:
            lines.append(f"   - {step}")
        lines.append(f"  Prevention: {p['prevention']}")
    lines.append(
        "\nNote: follow pesticide/fungicide label instructions and safety periods. "
        "For confirmation, take a photo or sample to your local agricultural extension officer."
    )
    return "\n".join(lines)


def help_text() -> str:
    return (
        "Describe your crop problem, e.g.:\n"
        "  'My tomato leaves have dark water-soaked patches and white mold'\n"
        "  'Maize leaves have holes and sawdust-like droppings'\n"
        "Commands: crops (list supported crops) | reset (forget current crop) | help | quit"
    )


def chat():
    print("=" * 60)
    print(" CropDoc - Crop Problem Assistant")
    print("=" * 60)
    print(help_text())

    current_crop = None
    while True:
        try:
            user = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nCropDoc: Goodbye and happy farming!")
            break

        low = user.lower()
        if not user:
            continue
        if low in {"quit", "exit", "bye"}:
            print("CropDoc: Goodbye and happy farming!")
            break
        if low in GREETINGS:
            print("CropDoc: Hello! Which crop are you having trouble with, and what do you see?")
            continue
        if low == "help":
            print("CropDoc:", help_text())
            continue
        if low == "crops":
            print("CropDoc: I know about:", ", ".join(KNOWN_CROPS))
            continue
        if low == "reset":
            current_crop = None
            print("CropDoc: Okay, starting fresh. Which crop now?")
            continue

        found = detect_crop(user)
        if found:
            current_crop = found

        results = diagnose(user, current_crop)

        if not results:
            if current_crop:
                print(f"CropDoc: I couldn't match that for {current_crop}. Tell me more: "
                      "which part is affected (leaves, stem, roots, fruit), what colour/shape "
                      "the damage is, and whether you see insects.")
            else:
                print("CropDoc: I couldn't match that. Which crop is it, and what do you see "
                      "on the leaves, stem, roots or fruit?")
            continue

        header = f"CropDoc: (Crop: {current_crop})" if current_crop else \
                 "CropDoc: (No crop mentioned - tell me the crop for a better diagnosis.)"
        print(header + format_answer(results, current_crop))


if __name__ == "__main__":
    chat()