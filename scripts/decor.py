"""Icons and flags that decorate the dashboard: which Lucide icon goes with which card, KPI, genre and country."""
import base64
import json
from pathlib import Path

ISO = {
    "Afghanistan": "AF", "Albania": "AL", "Algeria": "DZ", "Angola": "AO", "Argentina": "AR", "Armenia": "AM",
    "Australia": "AU", "Austria": "AT", "Azerbaijan": "AZ", "Bahamas": "BS", "Bangladesh": "BD", "Belarus": "BY",
    "Belgium": "BE", "Bermuda": "BM", "Botswana": "BW", "Brazil": "BR", "Bulgaria": "BG", "Burkina Faso": "BF",
    "Cambodia": "KH", "Cameroon": "CM", "Canada": "CA", "Cayman Islands": "KY", "Chile": "CL", "China": "CN",
    "Colombia": "CO", "Croatia": "HR", "Cuba": "CU", "Cyprus": "CY", "Czech Republic": "CZ", "Denmark": "DK",
    "Dominican Republic": "DO", "Ecuador": "EC", "Egypt": "EG", "Ethiopia": "ET", "Finland": "FI", "France": "FR",
    "Georgia": "GE", "Germany": "DE", "Ghana": "GH", "Greece": "GR", "Guatemala": "GT", "Hong Kong": "HK",
    "Hungary": "HU", "Iceland": "IS", "India": "IN", "Indonesia": "ID", "Iran": "IR", "Iraq": "IQ", "Ireland": "IE",
    "Israel": "IL", "Italy": "IT", "Jamaica": "JM", "Japan": "JP", "Jordan": "JO", "Kazakhstan": "KZ", "Kenya": "KE",
    "Kuwait": "KW", "Latvia": "LV", "Lebanon": "LB", "Liechtenstein": "LI", "Lithuania": "LT", "Luxembourg": "LU",
    "Malawi": "MW", "Malaysia": "MY", "Malta": "MT", "Mauritius": "MU", "Mexico": "MX", "Mongolia": "MN",
    "Montenegro": "ME", "Morocco": "MA", "Mozambique": "MZ", "Namibia": "NA", "Nepal": "NP", "Netherlands": "NL",
    "New Zealand": "NZ", "Nicaragua": "NI", "Nigeria": "NG", "Norway": "NO", "Pakistan": "PK", "Palestine": "PS",
    "Panama": "PA", "Paraguay": "PY", "Peru": "PE", "Philippines": "PH", "Poland": "PL", "Portugal": "PT",
    "Puerto Rico": "PR", "Qatar": "QA", "Romania": "RO", "Russia": "RU", "Samoa": "WS", "Saudi Arabia": "SA",
    "Senegal": "SN", "Serbia": "RS", "Singapore": "SG", "Slovakia": "SK", "Slovenia": "SI", "Somalia": "SO",
    "South Africa": "ZA", "South Korea": "KR", "Spain": "ES", "Sri Lanka": "LK", "Sudan": "SD", "Sweden": "SE",
    "Switzerland": "CH", "Syria": "SY", "Taiwan": "TW", "Thailand": "TH", "Turkey": "TR", "Uganda": "UG",
    "Ukraine": "UA", "United Arab Emirates": "AE", "United Kingdom": "GB", "United States": "US", "Uruguay": "UY",
    "Vatican City": "VA", "Venezuela": "VE", "Vietnam": "VN", "Zimbabwe": "ZW",
}  # East/West Germany and the Soviet Union have no flag emoji

THEME_ICON = {
    "Drama": "drama", "Comedy": "laugh", "Documentary": "video", "Action": "swords", "Romance": "heart",
    "Crime": "siren", "Horror": "ghost", "Kids & Family": "blocks", "Thriller": "eye", "Anime": "sparkles",
    "Sci-Fi & Fantasy": "rocket", "Reality": "tv", "Stand-Up": "mic", "Music": "music", "Independent": "film",
    "Classic & Cult": "star", "Mystery": "search", "Sports": "trophy", "LGBTQ": "rainbow", "Faith": "church",
    "Science & Nature": "leaf", "Teen": "graduation-cap", "Animation": "palette", "History": "landmark",
    "Lifestyle": "coffee",
}
RAW_ICON = {"International Movies": "globe", "International TV Shows": "globe", "Movies": "film", "TV Shows": "tv",
            "British TV Shows": "tv", "Korean TV Shows": "tv", "Spanish-Language TV Shows": "languages"}

NAV_ICON = {"overview": "layout-dashboard", "compare": "scale", "strategy": "trending-up", "freshness": "history", "countries": "globe",
            "timing": "calendar-days", "length": "layers", "people": "users", "words": "text-search"}
KPI_ICON = {
    "compare": ["library"] * 4,
    "strategy": ["tv", "globe", "shield-check", "flag"],
    "freshness": ["flame", "archive", "film", "tv"],
    "countries": ["sparkles", "swords", "swords", "handshake"],
    "timing": ["calendar-check", "popcorn", "calendar-days", "flame"],
    "length": ["tv", "repeat", "timer", "hourglass"],
    "people": ["users", "clapperboard", "user", "repeat"],
}
CARD_ICON = {
    "ขนาดคลัง": "library", "กลุ่มผู้ชมของแต่ละแพลตฟอร์ม": "users-round", "% ของเรื่องในแต่ละแพลตฟอร์มที่อยู่ในแนวนั้น": "drama",
    "แนวที่เด่นกว่าค่าเฉลี่ยของแต่ละแพลตฟอร์ม": "star", "ความยาวมัธยฐานของภาพยนตร์ (นาที)": "timer",
    "% ซีรีส์ที่มีซีซันเดียว": "repeat", "เนื้อหาฉายครั้งแรกยุคไหน": "history", "เรื่องที่เพิ่มเข้าแต่ละปี": "calendar-plus",
    "เรื่องที่มีซ้ำกันสองแพลตฟอร์ม": "handshake", "% ของคลังที่ไม่ซ้ำกับแพลตฟอร์มอื่น": "sparkles",
    "ข้อมูลครบแค่ไหน (% ของเรื่องที่มีค่า)": "shield-check",
    "สัดส่วนซีรีส์ในเรื่องที่เข้าแต่ละปี": "tv", "ผลิตที่ไหน ตามปีที่เข้า": "map-pin",
    "ส่วนแบ่งของแต่ละประเทศในเรื่องที่เข้าใหม่ 2016 → 2021": "globe", "กลุ่มผู้ชม ตามปีที่เข้า": "users-round",
    "อายุเนื้อหาตอนเข้า ตามประเทศ": "globe", "อายุเนื้อหาตอนเข้า ตามแนว": "drama",
    "อายุเนื้อหาตอนเข้า ตามปีที่เข้า": "calendar-clock", "ทศวรรษที่ฉายครั้งแรก": "history",
    "% ของเรื่องจากแต่ละประเทศที่อยู่ในแนวนั้น": "drama", "แนวที่เด่นกว่าค่าเฉลี่ยที่สุดของแต่ละประเทศ": "star",
    "กลุ่มผู้ชม ตามประเทศ": "users-round", "คู่ประเทศที่ร่วมผลิตบ่อยที่สุด": "handshake",
    "จำนวนเรื่องที่ลง ตามปีและเดือน": "calendar-days", "วันในสัปดาห์": "popcorn", "วันที่ของเดือน": "calendar-check",
    "วันที่ลงมากที่สุด": "flame",
    "% ซีรีส์ซีซันเดียว ตามประเทศ": "globe", "% ซีรีส์ซีซันเดียว ตามแนว": "drama", "% ซีรีส์ซีซันเดียว ตามปีที่เข้า": "repeat",
    "ความยาวมัธยฐานของภาพยนตร์ ตามแนว (นาที)": "timer", "ความยาวมัธยฐานของภาพยนตร์ ตามประเทศ (นาที)": "timer",
    "คู่ผู้กำกับ + นักแสดงที่ร่วมงานกันบ่อยที่สุด": "clapperboard", "คู่นักแสดงที่เล่นด้วยกันบ่อยที่สุด": "users",
    "เล่นทั้งภาพยนตร์และซีรีส์มากที่สุด": "repeat", "กำกับและแสดงเองในเรื่องเดียวกัน": "megaphone",
}


# Platform logos: each site's own favicon (saved from Google's favicon service), shown in its real colours
LOGO = {"Netflix": "netflix", "Prime Video": "prime-video", "Hulu": "hulu", "Disney+": "disney-plus"}


def flag(iso):
    return "".join(chr(0x1F1E6 + ord(c) - 65) for c in iso)


def decorate(analysis):
    """Attach an icon name to every KPI and card; a card without its own icon takes its page's icon."""
    def cards(page_id, cs):
        for c in cs:
            c["i"] = CARD_ICON.get(c["t"]) or THEME_ICON.get(c["t"]) or NAV_ICON[page_id]

    every = analysis["pages"] + [p for pages in analysis["scopes"].values() for p in pages]
    for p in every:
        for k, name in zip(p["kpis"], KPI_ICON.get(p["id"], [])):
            k["i"] = name
        cards(p["id"], p["cards"])
    for page_id, cs in analysis["compare"].items():
        cards(page_id, cs)
    return analysis


def bundle(theme_of):
    """Everything the page needs: icon markup, flags per country, icon per genre label."""
    svg = json.loads((Path(__file__).resolve().parent.parent / "dashboard" / "icons" / "icons.json").read_text())
    genre = dict(THEME_ICON, **RAW_ICON)
    genre.update({raw: THEME_ICON[t] for raw, t in theme_of.items() if t})
    used = set(genre.values()) | set(NAV_ICON.values()) | set(CARD_ICON.values()) | {i for v in KPI_ICON.values() for i in v}
    assert used <= set(svg), f"icons not downloaded: {used - set(svg)}"
    logo_dir = Path(__file__).resolve().parent.parent / "dashboard" / "icons" / "logos"
    logo = {p: "data:image/png;base64," + base64.b64encode((logo_dir / f"{f}.png").read_bytes()).decode() for p, f in LOGO.items()}
    return {"logo": logo, "svg": svg, "flag": {c: flag(i) for c, i in ISO.items()}, "genre": genre, "nav": NAV_ICON}
