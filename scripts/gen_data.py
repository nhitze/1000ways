#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build /data/methods.json from the archive index + editorial rules.

Source of truth for German titles and source URLs: data/source-list.json,
which is a scrape of the public sidebar index at https://stuff.twoday.net/.
Everything else (English working title, aliases, risk tier, risk reason,
setting, difficulty, one-line bilingual summary) is derived here so the rules
are auditable. Tiers: low = Machbar/Doable, caution = Fummelig/Fiddly,
danger = Nur fürs Archiv/Archive-only.

No source prose is copied; summaries are short editorial paraphrases and the
original archive entry stays the canonical destination.
"""
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from titles_en import EN  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ATTRIBUTION = "1000 Arten ein Bier zu öffnen"


# ---------------------------------------------------------------- text helpers
def fold(s: str) -> str:
    """Lowercase + strip German diacritics for matching."""
    s = s.lower()
    for a, b in (("ä", "a"), ("ö", "o"), ("ü", "u"), ("ß", "ss")):
        s = s.replace(a, b)
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c))


def slugify(s: str) -> str:
    s = fold(s)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "methode"


# ---------------------------------------------------------------- risk rules
# Three tiers (labels live in build_site.py / app.js):
#   low     -> Machbar / Doable
#   caution -> Fummelig / Fiddly
#   danger  -> Nur fürs Archiv / Archive-only
#
# Only genuinely hazardous categories are "danger". Sharp-but-handled tools,
# ladders, electricity, alcohol and awkward leverage are "caution". The reason
# keys power the small "Warum? / Why?" tooltip on badges and method pages.
REASONS = {
    "flame": ("Flamme & Hitze — Verbrennungsgefahr am Flaschenhals",
              "Flame & heat — burn risk at the bottle neck"),
    "heat": ("Heißes Gerät — Verbrennungsgefahr", "Hot appliance — burn risk"),
    "glass": ("Glas & Splitter — Schnittgefahr", "Glass & shards — cut risk"),
    "blade": ("Scharfe Kante — Schnittgefahr an den Fingern",
              "Sharp edge — cut risk to the fingers"),
    "needle": ("Spitze oder Nadel — Stichgefahr", "Point or needle — puncture risk"),
    "weapon": ("Lange Klinge — nur im Archiv ansehen", "Long blade — best left in the archive"),
    "heavy": ("Schwere Technik — Quetsch- und Stoßgefahr",
              "Heavy machinery — crush and jolt risk"),
    "force": ("Viel Kraft am kurzen Hebel — Quetschgefahr",
              "A lot of force on a short lever — pinch risk"),
    "electric": ("Strom & Spannung — Kurzschlussgefahr", "Electricity — short-circuit risk"),
    "height": ("Höhe & Stand — Sturzgefahr", "Height & footing — fall risk"),
    "pressure": ("Druck & Feder — Rückschlaggefahr", "Pressure & spring — kickback risk"),
    "vehicle": ("Gerät in Bewegung — standfest bleiben", "Moving equipment — keep your footing"),
    "animal": ("Tier & Hygiene — lieber nur zuschauen", "Animal & hygiene — better to watch only"),
    "body": ("Körperkontakt — Zähne, Haut oder Gelenke", "Body contact — teeth, skin or joints"),
    "alcohol": ("Alkohol — mit Bedacht", "Alcohol — use care"),
    "generic": ("Fummelig & rutschig — ruhig arbeiten", "Fiddly & slippery — work calmly"),
    "lever": ("Hebelkante am Flaschenhals — das Feuerzeug kann abrutschen",
              "Lever edge on the bottle neck — the lighter can slip"),
}

# Hard rules: genuinely hazardous. Short words are matched as whole words so
# "kuh" ignores "Kühlschrank" and "affe" ignores "Kaffeekanne".
HARD_RULES = [
    ("flame", ["feuer", "feuerzeugbenzin", "flamme", "lotlampe",
               "lotkolben", "zundholz", "streichholz", "zigarett", "zigar",
               "zigarillo", "grill", "griller", "plattengrill",
               "minigriller", "fischrost", "grillrost", "gaskocher",
               "gaskartusche", "gashahn", "benzin", "kocher", "kerze",
               "kerzenhalter", "teelicht", "raucherstabchen", "weihrauch",
               "backrohr", "mikrowelle", "heizluf", "bugeleisen", "bugelbrett",
               "toaster", "wasserkocher", "schwedenfeuer", "feuerkorb",
               "feuerloscher", "lampenol", "blowtorch", "heizkorper",
               "platteisen", "flat iron", "waffeleisen", "soldering",
               "ofenkachel", "ofen", "reiskocher", "fondue", "brenner"]),
    ("heat", ["fon", "heizluf", "heizkorper", "bugeleisen", "bugelbrett",
              "platteisen", "wasserkocher", "toaster", "mikrowelle", "ofen",
              "backrohr", "gaskocher", "kocher", "reiskocher", "fondue",
              "griller", "plattengrill", "minigriller", "fischrost", "brenner"]),
    ("glass", ["scherbe", "spiegel", "einmachglas", "vorratsglas", "martiniglas",
               "bierkrug", "brillenglas", "glasscheibe", "glas"]),
    ("needle", ["rasierklinge", "scalpell", "spritze", "syringe",
                "knochenschraube", "bone screw"]),
    ("weapon", ["schwert", "sabel", "hattori", "dolch", "kettensage"]),
    ("heavy", ["bagger", "bohrhammer", "stemmeisen", "meissel", "brechstange",
               "hydraulik", "kompressor", "wagenheber", "sense", "schraubstock"]),
    ("animal", ["schildkrote", "schwan", "kakadu", "rabe", "delphin", "katze",
                "katzen", "hunde", "hundeleine", "hupfmaus", "mausefalle",
                "pferd", "fisch", "biene", "vogel", "affe", "krokodil",
                "schlange", "huhn", "bello", "koralle", "muschel", "schwein",
                "ziege", "spinne", "hirsch", "kuh", "turtle", "swan", "raven",
                "dolphin", "cockatoo", "butterfly"]),
    ("body", ["zahne", "zahn", "mund", "zunge", "oberschenkel", "korper",
              "haut", "nase", "knie", "finger", "daumen", "ellenbogen",
              "lippe", "handschelle", "cuff", "hand"]),
]

# Caution rules: awkward, sharp-but-handled, electrical, high or pressurised.
SOFT_RULES = [
    ("blade", ["messer", "klinge", "schere", "schneid", "sage", "axt", "beil",
               "sichel", "puukko", "puukot", "opinel", "schweizermesser",
               "hirschfanger", "raspel", "feile", "schleifstein", "stanley",
               "seitenschneider", "beisszange", "zange", "grillspiess",
               "sensenwetzstein"]),
    ("force", ["hammer", "quetsch", "nussknacker", "moerser", "mortar",
               "stoessel", "vorschlag", "spannschloss", "gripzange",
               "rohrzange", "zwinge", "hantel", "kupplung"]),
    ("electric", ["kabel", "kabelmodem", "kabelkanal", "kabeltrommel",
                  "kabelrolle", "kabelbinder", "datenkabel", "strom",
                  "steckdose", "mehrfachsteckdose", "sicherung", "batterie",
                  "akkupack", "powerpack", "ladegerat", "netzteil",
                  "lichtmaschine"]),
    ("height", ["leiter", "baugerust", "tritt", "trittstange", "steg",
                "stegleiter", "brucke", "hangematte"]),
    ("pressure", ["pumpe", "ballpumpe", "bootspumpe", "teichpumpe",
                  "wasserpumpe", "druck", "spray", "silikonpresse"]),
    ("vehicle", ["fahrrad", "motorrad", "bagger", "lkw", "laster",
                 "pritschenwagen", "rollschuh", "skateboard", "snowboard",
                 "kickboard", "ferrari", "bulli", "bus", "reifen",
                 "heckklappe", "anhangerkupplung", "starterkabel", "moped",
                 "traktor", "trecker", "stutzrad", "sackrodel", "auto",
                 "fahre"]),
    ("alcohol", ["sekt", "prosecco", "wein", "gin", "whiskey", "tequila",
                 "schnaps"]),
]

# Manual corrections for compound words and context a keyword cannot read.
# Values are (risk, reason key); reason None means "no tooltip".
RISK_OVERRIDE = {
    33: ("caution", "lever"),       # Feuerzeug: archive uses it as a lever, no flame
    41: ("caution", "flame"),       # Teelichthalter
    42: ("low", None),              # Maus (computer)
    43: ("caution", "flame"),       # Kerzenhalter
    56: ("low", None),              # Fähre
    99: ("low", None),              # Spiegel
    151: ("low", None),             # Wandspiegel
    155: ("low", None),             # Sparschwein
    192: ("low", None),             # Wurstzange
    193: ("low", None),             # Autoschlüssel
    212: ("caution", "flame"),      # Zigarillo
    213: ("low", None),             # Bus Hinweis
    229: ("caution", "glass"),      # Martiniglas
    250: ("low", None),             # Kühlergrill
    253: ("caution", "animal"),     # Hundeleine
    257: ("low", None),             # Anhängerkupplung
    278: ("low", None),             # Ersatzreifen
    292: ("low", None),             # Fahrradschloss
    293: ("low", None),             # Gepäckspinne
    301: ("low", None),             # Fahrradpumpe
    318: ("low", None),             # Motorradhelm
    323: ("low", None),             # Heizkörper
    368: ("caution", "blade"),      # Hirschfänger (a knife, not an animal)
    372: ("low", None),             # Fahrradlampe
    393: ("low", None),             # Hüpfmaus (toy)
    373: ("low", None),             # Fahrradrücklicht
    408: ("low", None),             # Zigarettenetui
    476: ("low", None),             # Heckklappe
    483: ("caution", "animal"),     # Katzenkloschaufel
    490: ("low", None),             # Spiegelfliese
    532: ("caution", "animal"),     # Katzenbürste
    540: ("low", None),             # Bügelbrett
    541: ("low", None),             # Heizkörperregler
    552: ("caution", "animal"),     # Katzenbaum
    586: ("low", None),             # Spiegellicht
    611: ("low", None),             # Duschwand
    618: ("low", None),             # Fahrradpedal
    630: ("low", None),             # Grillmotor
    646: ("low", None),             # Bello-Automat
    648: ("low", None),             # Fahrradklingel
    649: ("low", None),             # Fahrradständer
    667: ("low", None),             # Baggerfelge
    668: ("low", None),             # Baggerlicht
    681: ("caution", "generic"),    # See-Umkleidekabine
    686: ("low", None),             # Baggerdach
    689: ("low", None),             # Feuerlöscher
    699: ("caution", "heavy"),      # Baggerstandfuss
    714: ("low", None),             # Baggernummernschild
    724: ("low", None),             # Spielzeuglaster
    725: ("low", None),             # Fahrradträger
    730: ("caution", "heavy"),      # Baggerschaufel
    735: ("caution", "heavy"),      # Baggerarm
    761: ("low", None),             # Blutdruckmesser
    782: ("caution", "vehicle"),    # Sackrodel
    783: ("low", None),             # Bussitz
    797: ("low", None),             # Rückspiegel
    832: ("low", None),             # Busschild
    882: ("low", None),             # Fahrradtacho
    891: ("caution", "force"),      # Ast
    947: ("low", None),             # Kindersitz
    948: ("low", None),             # Autotür
    949: ("caution", "glass"),      # Bierkrug
    956: ("low", None),             # Stützrad
    960: ("low", None),             # Fahrradschlauch
    961: ("low", None),             # Autoradio
    962: ("caution", "force"),      # Tip-Kick
    979: ("low", None),             # Busplan
    952: ("low", None),             # Wäschespinne
}


def contains(hay, kw):
    """Substring match, but whole-word for short, ambiguous keywords."""
    if len(kw) <= 5:
        return re.search(r"(?<!\w)" + re.escape(kw) + r"(?!\w)", hay) is not None
    return kw in hay


def risk_for(num, title_de, title_en):
    if num in RISK_OVERRIDE:
        return RISK_OVERRIDE[num]
    hay_de = fold(title_de)
    hay_all = fold(title_de + " " + title_en)
    for category, keywords in HARD_RULES:
        # "Hand broom" / "Jumping mouse" are harmless; only the German tool
        # name decides body/animal hazards. Other categories use both titles.
        hay = hay_de if category in ("body", "animal") else hay_all
        if any(contains(hay, kw) for kw in keywords):
            return "danger", category
    for category, keywords in SOFT_RULES:
        if any(contains(hay_all, kw) for kw in keywords):
            return "caution", category
    return "low", None


def reason_for(risk, category):
    if risk == "low" or not category:
        return "", ""
    return REASONS.get(category, REASONS["generic"])


# ---------------------------------------------------------------- settings
BAR_KW = [
    "bier", "zapfhahn", "sekt", "prosecco", "wein", "martini", "cocktail",
    "longdrink", "schnaps", "whiskey", "gin", "tequila", "metaxa", "rumbank",
    "krug", "becher", "glas", "aschenbecher", "tabasco", "red bull", "cola",
    "spielkarten", "uno", "poker", "dart", "jenga", "mastermind",
    "carcassonne", "cranium", "bar",
]
WORKSHOP_KW = [
    "hammer", "zange", "schraubenzieher", "schraubendreher", "bohrer",
    "bohrhammer", "sage", "feile", "zwinge", "schraubstock", "inbus",
    "gabelschlussel", "steckschlussel", "schraubenschlussel", "rohrzange",
    "bitsatz", "akkuschrauber", "stemmeisen", "winkel", "wasserwaage",
    "zollstock", "lineal", "schleifstein", "hobel", "scharnier", "nagel",
    "schraube", "stecknuss", "multimeter", "spannungsprüfer", "spannungspruefer",
    "relais", "lotkolben", "lotlampe", "gewindeschneider", "crimpzange",
    "gripzange", "fliesenschneider", "mauernutfrase", "kabelbinder",
    "kabeltrommel", "kabelrolle", "silikonpresse", "farbrolle", "pinsel",
    "malpinsel", "farbgitter", "farbruehrstab", "montageleiste",
    "spannschloss", "zurrgurt", "stanley", "werkzeug", "dubel", "duebel",
    "schleif", "säge",
]
OUTDOOR_KW = [
    "bagger", "zaun", "hydrant", "strassenlaterne", "parkbank", "baustelle",
    "brunnen", "schaukel", "rasen", "garten", "spaten", "hacke", "erdgabel",
    "erdbohrer", "teichpumpe", "dachrinne", "maschendraht", "camping",
    "hering", "leitpfosten", "strassenschild", "parktor", "grill",
    "feuerkorb", "schwedenfeuer", "schneeschaufel", "schneekehrer",
    "eiszapfen", "snowboard", "ski", "kickboard", "frisbee", "boomerang",
    "bogensage", "sense", "ast", "baum", "mulltonne", "strassenabfalleimer",
    "kieselstein", "pflasterstein", "palette", "leiter", "scheibtruhe",
    "rasenmaher", "rasensprenger", "mauerstein", "ziegelstein", "beton",
    "zelt", "brücke", "bruecke", "fluss", "wald", "wander", "see",
    "hängematte", "hangematte", "steg", "park",
]


def settings_for(title_de, title_en):
    hay = fold(title_de + " " + title_en)
    out = []
    if any(k in hay for k in BAR_KW):
        out.append("bar")
    if any(k in hay for k in WORKSHOP_KW):
        out.append("workshop")
    if any(k in hay for k in OUTDOOR_KW):
        out.append("outdoors")
    if not out:
        out.append("home")
    # Most bar/workshop tools also live at home; keep the ordering stable.
    if out != ["home"] and "home" not in out and "bar" in out:
        out.insert(0, "home")
    return out


# ---------------------------------------------------------------- difficulty
EXPERT_KW = [
    "bagger", "kettensage", "bohrhammer", "kompressor", "waschmaschine",
    "kuhlschrank", "kuhltruhe", "baugerust", "wagenheber", "hydraulik",
    "ferrari", "motorrad", "schneekanone", "fleischwolf", "reisswolf",
    "wasserpumpe", "maschine", "kessel", "pumpe", "traktor", "trecker",
    "leitpfosten", "zapfhahn", "schweis", "dampf", "auto",
]
EASY_KW = [
    "loffel", "gabel", "karte", "munze", "schlussel", "ring", "stift",
    "kugelschreiber", "briefoffner", "flaschenoffner", "handy", "telefon",
    "buch", "zeitung", "cd", "dvd", "schachtel", "dose", "becher", "glas",
    "kante", "brett", "lineal", "holz", "kork", "deckel", "teller",
    "gurtel", "schnalle", "kieselstein", "blatt", "papier", "magnet",
]


def difficulty_for(num, title_de, title_en, risk):
    # Risk no longer forces "expert": scissors can be fiddly without being hard.
    hay = fold(title_de + " " + title_en)
    if any(k in hay for k in EXPERT_KW):
        return "expert"
    if any(k in hay for k in EASY_KW):
        return "easy"
    return "medium"


# ---------------------------------------------------------------- summaries
# Agreement-safe on purpose: the title is never the subject of a finite verb,
# so plural and irregular names work as well as singular ones.
# Every template starts with "Mit {de} ..." or an impersonal construction.
# Never put a bare title in the subject slot: "Zähne kann ..." was bad German.
LOW = [
    ("Mit {de} flach unter den Kronkorken fassen und den Deckel mit leichtem Druck abheben.",
     "Slide the {en} flat under the crown cap and lift the lid off with light pressure."),
    ("Mit {de} am Flaschenhals ansetzen und den Kronkorken aushebeln.",
     "Seat the {en} at the bottle neck and pry the crown cap off."),
    ("Mit {de} den Kronkorken vorsichtig nach oben drücken.",
     "Use the {en} to press the crown cap upward carefully."),
    ("Mit {de} verkanten und den Deckel mit einem kurzen, kontrollierten Ruck lösen.",
     "Wedge the {en} and release the cap with a short, controlled tug."),
    ("Mit {de} gleichmäßig ansetzen und den Kronkorken behutsam anheben.",
     "Apply the {en} evenly and lift the crown cap gently."),
    ("Mit {de} den Deckel abrollen.",
     "Roll the crown cap off with the {en}."),
    ("Mit {de} unter den Kronkorken greifen und über den Flaschenrand hebeln.",
     "Hook the {en} under the crown cap and lever it over the bottle rim."),
    ("Mit {de} am Flaschenhals abstützen und den Deckel nach oben wegdrücken.",
     "Brace the {en} against the bottle neck and push the cap off upward."),
]
CAUTION = [
    ("Mit {de} hebeln — mit ruhiger Hand und festem Griff.",
     "Use the {en} as a lever — steady hand, firm grip."),
    ("Mit {de} lässt sich der Kronkorken lösen, die Methode braucht aber Geduld.",
     "With the {en}, the crown cap can be released, but the method takes patience."),
    ("Mit {de} an der Deckelkante ansetzen und den Kronkorken langsam abheben.",
     "Seat the {en} on the cap edge and lift the crown cap slowly."),
    ("Mit {de} den Deckel lösen — auf sicheren Stand und guten Halt achten.",
     "Loosen the cap with the {en} — keep your footing and a good grip."),
    ("Mit {de} so ansetzen, dass nichts abrutscht, und den Kronkorken behutsam anheben.",
     "Seat the {en} so it cannot slip, then raise the crown cap gently."),
]
ARCHIVE = [
    ("Mit {de} lässt sich der Kronkorken lösen — als Kuriosität im Archiv, nicht als Empfehlung.",
     "With the {en}, the crown cap can be released — an archive curiosity, not a recommendation."),
    ("Diese Methode mit {de} ist eher etwas fürs Archiv als für die Hand.",
     "This method with the {en} belongs in the archive rather than in your hand."),
    ("Mit {de} im Archiv bestaunen: Die Originale zeigen, warum wir es nicht nachmachen.",
     "Admire the {en} in the archive: the originals show why we leave it there."),
    ("Mit {de} lässt sich der Deckel lösen — wir zeigen es als Kuriosität und verweisen auf das Original.",
     "With the {en}, the cap can be lifted — we show it as a curiosity and point to the original."),
]


def summaries_for(num, title_de, title_en, risk):
    pool = {"low": LOW, "caution": CAUTION, "danger": ARCHIVE}[risk]
    de, en = pool[num % len(pool)]
    return de.format(de=title_de), en.format(en=title_en)


# ---------------------------------------------------------------- aliases
ALIAS_RULES = [
    (r"feuerzeug", ["Bic", "lighter", "Zippo"]),
    (r"loffel|loeffel", ["Löffel", "spoon", "Göffel"]),
    (r"schraubenzieher|schraubendreher|kreuzschlitz", ["Schraubenzieher", "screwdriver", "Schraubendreher"]),
    (r"messer", ["Messer", "knife", "Klinge"]),
    (r"zange", ["Zange", "pliers", "tongs"]),
    (r"hammer", ["Hammer", "mallet"]),
    (r"schere", ["Schere", "scissors", "shears"]),
    (r"flasche", ["Flasche", "bottle"]),
    (r"dose", ["Dose", "can", "tin"]),
    (r"glas", ["Glas", "glass"]),
    (r"munze", ["Münze", "coin"]),
    (r"gurtel", ["Gürtel", "belt"]),
    (r"stift", ["Stift", "pen"]),
    (r"brett", ["Brett", "board"]),
    (r"rohr", ["Rohr", "pipe", "tube"]),
    (r"kabel", ["Kabel", "cable", "wire"]),
    (r"stein", ["Stein", "stone"]),
    (r"buch|zeitung|magazin", ["Buch", "book", "paper"]),
    (r"stuhl|sessel|hocker", ["Stuhl", "chair", "seat"]),
    (r"leiter", ["Leiter", "ladder"]),
    (r"schuh", ["Schuh", "shoe"]),
    (r"handy|telefon|ipod", ["Handy", "phone", "mobile"]),
    (r"kerze|teelicht", ["Kerze", "candle"]),
    (r"schlussel|schluessel", ["Schlüssel", "key"]),
    (r"deckel", ["Deckel", "lid", "cap"]),
    (r"burste|buerste", ["Bürste", "brush"]),
    (r"pinsel", ["Pinsel", "brush"]),
    (r"schraube", ["Schraube", "screw"]),
    (r"nagel", ["Nagel", "nail"]),
    (r"korken", ["Korken", "cork"]),
    (r"bohrer", ["Bohrer", "drill"]),
    (r"schneid", ["schneiden", "cutting"]),
    (r"seil|schnur|band", ["Seil", "rope", "strap"]),
    (r"becher|krug", ["Becher", "cup", "mug"]),
    (r"pfanne|topf", ["Pfanne", "pot", "pan"]),
]
ALIAS_OVERRIDE = {
    33: ["Bic", "lighter", "Feuerzeug", "Zippo"],
    36: ["bottle opener", "Flaschenöffner", "opener"],
    100: ["Kronkorken", "crown cap", "cap"],
    205: ["beer can", "Bierdose", "can"],
    661: ["Swiss Army knife", "Schweizermesser", "Taschenmesser", "Victorinox"],
    230: ["corkscrew", "Korkenzieher"],
}


def aliases_for(num, title_de, title_en):
    hay = fold(title_de + " " + title_en)
    out = []
    for pat, al in ALIAS_RULES:
        if re.search(pat, hay):
            out.extend(al)
    out.extend(ALIAS_OVERRIDE.get(num, []))
    seen, uniq = set(), []
    for a in out:
        key = a.lower()
        if key not in seen and key != title_de.lower() and key != title_en.lower():
            seen.add(key)
            uniq.append(a)
    return uniq


# ---------------------------------------------------------------- assemble
def main():
    src = json.load(open(os.path.join(ROOT, "data", "source-list.json"), encoding="utf-8"))
    if len(src) != 1001:
        raise SystemExit(f"expected 1001 source rows, got {len(src)}")

    methods = []
    used_slugs = {}
    for row in src:
        num = int(row["number"])
        title_de = row["titleDe"]
        title_en = EN.get(num)
        if not title_en:
            raise SystemExit(f"missing English title for #{num} ({title_de})")
        risk, category = risk_for(num, title_de, title_en)
        reason_de, reason_en = reason_for(risk, category)
        setting = settings_for(title_de, title_en)
        difficulty = difficulty_for(num, title_de, title_en, risk)
        sum_de, sum_en = summaries_for(num, title_de, title_en, risk)
        slug = slugify(title_de)
        if slug in used_slugs:
            slug = f"{slug}-{num:03d}"
        used_slugs[slug] = num
        methods.append({
            "id": num,
            "number": f"{num:03d}",
            "slug": slug,
            "titleDe": title_de,
            "titleEn": title_en,
            "aliases": aliases_for(num, title_de, title_en),
            "sourceUrl": row["sourceUrl"],
            "summaryDe": sum_de,
            "summaryEn": sum_en,
            "risk": risk,
            "riskReasonDe": reason_de,
            "riskReasonEn": reason_en,
            "setting": setting,
            "difficulty": difficulty,
            "attribution": ATTRIBUTION,
        })

    out = {
        "generatedFrom": "https://stuff.twoday.net/",
        "attribution": ATTRIBUTION,
        "count": len(methods),
        "license": "Editorial paraphrases; full text and photos remain at the original archive.",
        "methods": methods,
    }
    path = os.path.join(ROOT, "data", "methods.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"wrote {path} with {len(methods)} methods")

    from collections import Counter
    print("risk   ", Counter(m["risk"] for m in methods))
    print("reasons", Counter(m["riskReasonDe"] for m in methods if m["risk"] != "low"))
    print("diff   ", Counter(m["difficulty"] for m in methods))
    sc = Counter()
    for m in methods:
        for s in m["setting"]:
            sc[s] += 1
    print("setting", sc)
    safe = [m for m in methods if m["risk"] != "danger"]
    print("safe-only pool:", len(safe))


if __name__ == "__main__":
    main()
