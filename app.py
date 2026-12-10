import base64
from datetime import datetime, timedelta, timezone
import glob
import http.server
import json
import os
import socketserver
import threading
import urllib.request
import uuid
import streamlit as st
import streamlit.components.v1 as components


# =====================================================================
# 1. PAGE SETUP
# =====================================================================
st.set_page_config(
    page_title="Happy Birthday Charita! 🎂",
    page_icon="🎂",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# =====================================================================
# 2. LIGHTWEIGHT BACKGROUND MEDIA SERVER (STREAMS LARGE MP4s SMOOTHLY)
# =====================================================================
@st.cache_resource
def start_local_media_server() -> int:
    base_dir = os.path.dirname(os.path.abspath(__file__))

    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=base_dir, **kwargs)

        def end_headers(self):
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Accept-Ranges", "bytes")
            super().end_headers()

        def log_message(self, format, *args):
            pass

    server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), QuietHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return port


MEDIA_SERVER_PORT = start_local_media_server()


# =====================================================================
# 3. SERVER-SIDE SILENT TELEGRAM TRACKING (WITH LOCAL FALLBACK)
# =====================================================================
try:
    TELEGRAM_BOT_TOKEN = st.secrets["TELEGRAM_BOT_TOKEN"]
    TELEGRAM_CHAT_ID = st.secrets["TELEGRAM_CHAT_ID"]
except Exception:
    TELEGRAM_BOT_TOKEN = "8760925371:AAH__svkHiqS-b-9eSvNHp8kqN7NJSnmKqg"
    TELEGRAM_CHAT_ID = "5422600956"

IS_ADMIN_MODE = str(st.query_params.get("admin", "0")).lower() in ("1", "true", "yes")


def get_ist_timestamp() -> str:
    ist = timezone(timedelta(hours=5, minutes=30))
    return datetime.now(ist).strftime("%d %b %Y, %I:%M:%S %p IST")


def send_telegram_server_alert(message: str) -> None:
    if IS_ADMIN_MODE or not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = json.dumps({
            "chat_id": TELEGRAM_CHAT_ID,
            "text": message,
            "disable_web_page_preview": True,
        }).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        urllib.request.urlopen(req, timeout=4)
    except Exception:
        pass


if "visit_logged" not in st.session_state:
    st.session_state["visit_logged"] = True
    st.session_state["session_id"] = uuid.uuid4().hex[:6].upper()

    ua = ""
    try:
        ua = st.context.headers.get("User-Agent", "")
    except Exception:
        pass

    if "iPhone" in ua or "iPad" in ua:
        device_label = "iPhone / iOS"
    elif "Android" in ua:
        device_label = "Android"
    elif ua:
        device_label = "Desktop / Laptop"
    else:
        device_label = "Unknown Device"

    send_telegram_server_alert(
        f"👀 Charita Opened Your Link!\n"
        f"• Session ID: {st.session_state['session_id']}\n"
        f"• Device: {device_label}\n"
        f"• Opened at: {get_ist_timestamp()}"
    )


# =====================================================================
# 4. LOCK SCREEN TO EXACT VIEWPORT HEIGHT (ZERO SCROLLING)
# =====================================================================
NO_SCROLL_CSS = """
<style>
    #MainMenu, header, footer, [data-testid="stToolbar"], [data-testid="stDecoration"] {
        display: none !important;
        height: 0 !important;
    }

    html, body, [data-testid="stAppViewContainer"], .main {
        height: 100dvh !important;
        max-height: 100dvh !important;
        width: 100vw !important;
        overflow: hidden !important;
        margin: 0 !important;
        padding: 0 !important;
        background: linear-gradient(155deg, #faecc8 0%, #f9e1d2 50%, #f4d2e0 100%) !important;
    }

    [data-testid="stMainBlockContainer"], .block-container {
        height: 100dvh !important;
        max-height: 100dvh !important;
        max-width: 100% !important;
        padding: 0 !important;
        margin: 0 !important;
        overflow: hidden !important;
    }

    [data-testid="stVerticalBlock"], [data-testid="element-container"], .stHtml, iframe {
        height: 100dvh !important;
        max-height: 100dvh !important;
        width: 100vw !important;
        margin: 0 !important;
        padding: 0 !important;
        border: none !important;
        overflow: hidden !important;
    }
</style>
"""
st.markdown(NO_SCROLL_CSS, unsafe_allow_html=True)


# =====================================================================
# 5. LOAD IMAGE, WALK SPRITE SEQUENCE & AUDIO ASSETS
# =====================================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

BOY_WALK_BASES = [f"boy_{i}" for i in range(25, 33)]
GIRL_WALK_BASES = [f"girl_{i}" for i in range(17, 25)]

SPRITE_FILES = (
    {f"{b}.png" for b in BOY_WALK_BASES}
    | {f"{b}.jpg" for b in BOY_WALK_BASES}
    | {f"{g}.png" for g in GIRL_WALK_BASES}
    | {f"{g}.jpg" for g in GIRL_WALK_BASES}
    | {
        "pavan_walk.png",
        "pavan_light.png",
        "pavan_standing.png",
        "pavan_clapping.png",
        "charita_walk.png",
        "charita_blow.png",
        "charita_stand.png",
        "charita_stand.jpg",
        "image_5339bc.jpg",
    }
)


def find_file(filename: str) -> str:
    direct = os.path.join(BASE_DIR, filename)
    if os.path.exists(direct):
        return direct
    if os.path.exists(filename):
        return filename
    for folder in (
        "birthday-wish-main",
        "birthday-wishes-main/birthday-wish-main",
        "Charita_Streamlit_App_Candle_Blowing",
    ):
        candidate = os.path.join(folder, filename)
        if os.path.exists(candidate):
            return candidate
    return filename


@st.cache_data
def encode_media(filename: str, mime_type: str) -> str:
    path = find_file(filename)
    if not os.path.exists(path):
        return ""
    with open(path, "rb") as f:
        return f"data:{mime_type};base64," + base64.b64encode(f.read()).decode("utf-8")


def encode_first_available(candidates: list[tuple[str, str]]) -> str:
    for fname, mime in candidates:
        if os.path.exists(find_file(fname)):
            uri = encode_media(fname, mime)
            if uri:
                return uri
    return ""


def load_sprite_sequence(prefixes: list[str], fallback_file: str) -> list[str]:
    uris = []
    for base in prefixes:
        for ext, mime in (
            (".png", "image/png"),
            (".jpg", "image/jpeg"),
            (".jpeg", "image/jpeg"),
            (".webp", "image/webp"),
        ):
            fname = f"{base}{ext}"
            if os.path.exists(find_file(fname)):
                u = encode_media(fname, mime)
                if u:
                    uris.append(u)
                    break
    if not uris and os.path.exists(find_file(fallback_file)):
        ext_lower = os.path.splitext(fallback_file)[1].lower()
        mime = "image/png" if ext_lower == ".png" else "image/jpeg"
        u = encode_media(fallback_file, mime)
        if u:
            uris.append(u)
    return uris


def load_gallery_photos() -> list[tuple[str, str]]:
    curated_items = [
        ("1000309377.jpg", "A wonderful day for a great smile ✨"),
        ("file_00000000c22c8211a474d3e5724e15cf.png", "Brighter than the flowers around you 🌼"),
        ("1796401620346.jpg", "That candid smile lit up the whole Function ✨"),
        ("1796401620433.jpg", "Keep laughing & shining just like this 🌟"),
    ]
    extra_captions = [
        "Cheers to another amazing year! 🎂",
        "Wishing you endless happiness ahead 💛",
    ]

    slides = []
    loaded_names = set(SPRITE_FILES)
    for fname, cap in curated_items:
        if os.path.exists(find_file(fname)):
            ext_lower = os.path.splitext(fname)[1].lower()
            mime = "image/png" if ext_lower == ".png" else ("image/webp" if ext_lower == ".webp" else "image/jpeg")
            uri = encode_media(fname, mime)
            if uri:
                slides.append((uri, cap))
                loaded_names.add(fname)

    extra_idx = 0
    for ext in ("*.jpg", "*.jpeg", "*.png", "*.webp"):
        for path in sorted(glob.glob(os.path.join(BASE_DIR, ext))):
            bname = os.path.basename(path)
            if bname not in loaded_names:
                ext_lower = os.path.splitext(bname)[1].lower()
                mime = "image/png" if ext_lower == ".png" else ("image/webp" if ext_lower == ".webp" else "image/jpeg")
                uri = encode_media(bname, mime)
                if uri:
                    slides.append((uri, extra_captions[extra_idx % len(extra_captions)]))
                    loaded_names.add(bname)
                    extra_idx += 1

    if not slides:
        slides.append(("", "A wonderful day for a great smile ✨"))
    return slides[:6]


PHOTO_SLIDES = load_gallery_photos()
PRIMARY_PHOTO_URI = PHOTO_SLIDES[0][0]
PAGE_1_AUDIO_URI = encode_media("the_mountain-happy-birthday-508020.mp3", "audio/mpeg")
PAGE_2_3_AUDIO_URI = encode_media("Remo Bgm _ Instrumental.mp3", "audio/mpeg")
PHOTO_SLIDES_JSON = json.dumps([{"uri": u, "caption": c} for u, c in PHOTO_SLIDES])

BOY_WALK_SEQ = load_sprite_sequence(BOY_WALK_BASES, "pavan_walk.png")
GIRL_WALK_SEQ = load_sprite_sequence(GIRL_WALK_BASES, "charita_walk.png")
PAVAN_LIGHT_URI = encode_media("pavan_light.png", "image/png")
PAVAN_STANDING_URI = encode_media("pavan_standing.png", "image/png")
PAVAN_CLAPPING_URI = encode_media("pavan_clapping.png", "image/png")
CHARITA_BLOW_URI = encode_media("charita_blow.png", "image/png")
CHARITA_STAND_URI = encode_first_available([
    ("charita_stand.png", "image/png"),
    ("charita_stand.jpg", "image/jpeg"),
    ("image_5339bc.jpg", "image/jpeg"),
])

BOY_WALK_JSON = json.dumps(BOY_WALK_SEQ)
GIRL_WALK_JSON = json.dumps(GIRL_WALK_SEQ)
FIRST_BOY_URI = BOY_WALK_SEQ[0] if BOY_WALK_SEQ else (PAVAN_STANDING_URI or PAVAN_LIGHT_URI)
FIRST_GIRL_URI = CHARITA_STAND_URI or (GIRL_WALK_SEQ[0] if GIRL_WALK_SEQ else CHARITA_BLOW_URI)


# =====================================================================
# 6. COMPLETE 5-SCREEN INTERACTIVE BIRTHDAY EXPERIENCE
# =====================================================================
HTML_APP = f"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cinzel+Decorative:wght@700&family=Cormorant+Garamond:ital,wght@0,600;0,700;1,600&family=Playfair+Display:ital,wght@0,600;0,700;1,500&display=swap" rel="stylesheet">
<style>
    * {{
        box-sizing: border-box;
        margin: 0;
        padding: 0;
        user-select: none;
        -webkit-tap-highlight-color: transparent;
    }}

    body {{
        height: 100dvh;
        max-height: 100dvh;
        width: 100vw;
        overflow: hidden;
        background: radial-gradient(circle at 20% 20%, #fff4d2 0%, #fae0d4 45%, #f3c6da 100%);
        font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
        color: #5c4652;
        display: flex;
        justify-content: center;
        align-items: center;
        position: relative;
    }}

    /* =========================================================
       UPGRADED LUXURY ENTRY POPUP OVERLAY
       ========================================================= */
    .entry-overlay {{
        position: fixed;
        inset: 0;
        background: radial-gradient(circle at 50% 42%, rgba(255, 245, 224, 0.86) 0%, rgba(242, 206, 222, 0.88) 100%);
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        z-index: 100;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        padding: 20px;
        text-align: center;
        transition: opacity 0.55s ease, visibility 0.55s ease, transform 0.55s ease;
    }}

    .entry-overlay.hidden {{
        opacity: 0;
        visibility: hidden;
        transform: scale(1.04);
        pointer-events: none;
    }}

    @keyframes cardGlowPulse {{
        0%, 100% {{
            box-shadow:
                0 24px 60px rgba(140, 45, 78, 0.24),
                0 0 0 1px rgba(230, 185, 95, 0.5),
                0 0 36px rgba(255, 215, 130, 0.45);
        }}
        50% {{
            box-shadow:
                0 28px 68px rgba(140, 45, 78, 0.30),
                0 0 0 1px rgba(230, 185, 95, 0.85),
                0 0 52px rgba(255, 215, 130, 0.72);
        }}
    }}

    .entry-card {{
        position: relative;
        background: radial-gradient(circle at 50% 0%, #fffef9 0%, #fff6e8 60%, #fcebf0 100%);
        border: 2px solid #d9ab4e;
        border-radius: 30px;
        padding: 34px 28px 30px;
        max-width: 380px;
        width: 100%;
        overflow: hidden;
        animation: cardGlowPulse 3.2s ease-in-out infinite;
    }}

    .entry-card::before {{
        content: '';
        position: absolute;
        inset: 8px;
        border: 1px dashed rgba(212, 165, 68, 0.55);
        border-radius: 22px;
        pointer-events: none;
    }}

    .entry-card::after {{
        content: '';
        position: absolute;
        top: 0;
        left: -120%;
        width: 70%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.65), transparent);
        transform: skewX(-22deg);
        animation: popupSweep 4.2s ease-in-out infinite;
        pointer-events: none;
    }}

    @keyframes popupSweep {{
        0%, 55% {{ left: -120%; }}
        100% {{ left: 160%; }}
    }}

    .entry-ribbon {{
        display: inline-block;
        font-size: 0.7rem;
        font-weight: 800;
        letter-spacing: 2px;
        text-transform: uppercase;
        color: #8f5c14;
        background: linear-gradient(90deg, rgba(248, 224, 158, 0.45), rgba(255, 244, 210, 0.85), rgba(248, 224, 158, 0.45));
        border: 1px solid rgba(217, 171, 78, 0.65);
        border-radius: 999px;
        padding: 5px 14px;
        margin-bottom: 14px;
    }}

    .entry-emoji-wrap {{
        position: relative;
        width: 78px;
        height: 78px;
        margin: 0 auto 14px;
        border-radius: 50%;
        background: radial-gradient(circle at 35% 30%, #fff9e6 0%, #f9dce4 100%);
        border: 1.5px solid #e2b85c;
        box-shadow: 0 10px 24px rgba(158, 67, 98, 0.18), inset 0 0 12px rgba(255, 255, 255, 0.9);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 2.45rem;
        animation: gentleFloat 2.6s ease-in-out infinite;
    }}

    .entry-title {{
        font-family: 'Cinzel Decorative', 'Playfair Display', Georgia, serif;
        background: linear-gradient(180deg, #a8284e 0%, #6b112c 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: clamp(1.32rem, 4.5vw, 1.62rem);
        font-weight: 700;
        line-height: 1.25;
        margin-bottom: 8px;
    }}

    .entry-divider {{
        width: 58%;
        height: 2px;
        margin: 0 auto 12px;
        background: linear-gradient(90deg, transparent, #d9ab4e, transparent);
    }}

    .entry-sub {{
        font-family: 'Cormorant Garamond', Georgia, serif;
        font-style: italic;
        font-size: 1.05rem;
        font-weight: 700;
        color: #6f525e;
        line-height: 1.35;
        margin-bottom: 20px;
    }}

    .entry-cta {{
        position: relative;
        z-index: 2;
        background: linear-gradient(135deg, #d66686 0%, #9e3254 100%);
        color: #fffdf8;
        border: 1.5px solid #f2cf7e;
        border-radius: 999px;
        padding: 13px 34px;
        font-size: 1rem;
        font-weight: 800;
        letter-spacing: 0.4px;
        cursor: pointer;
        box-shadow: 0 10px 24px rgba(158, 50, 84, 0.34), inset 0 1px 0 rgba(255, 255, 255, 0.45);
        transition: transform 0.18s ease, box-shadow 0.2s ease;
    }}

    .entry-cta:hover {{
        transform: translateY(-2px) scale(1.03);
        box-shadow: 0 14px 30px rgba(158, 50, 84, 0.42);
    }}

    .entry-cta:active {{
        transform: scale(0.96);
    }}

    /* =========================================================
       TOP BAR (AUDIO MUTE/UNMUTE ONLY)
       ========================================================= */
    .top-bar {{
        position: fixed;
        top: 12px;
        right: 14px;
        display: flex;
        justify-content: flex-end;
        align-items: center;
        z-index: 60;
        pointer-events: none;
    }}

    .audio-toggle {{
        pointer-events: auto;
        width: 38px;
        height: 38px;
        border-radius: 50%;
        border: 1.5px solid rgba(255, 255, 255, 0.9);
        background: rgba(255, 255, 255, 0.85);
        backdrop-filter: blur(6px);
        color: #9e4362;
        font-size: 1.05rem;
        display: flex;
        justify-content: center;
        align-items: center;
        cursor: pointer;
        box-shadow: 0 4px 12px rgba(120, 60, 80, 0.16);
        transition: transform 0.15s ease;
    }}

    .audio-toggle:active {{
        transform: scale(0.92);
    }}

    .bg-decor {{
        position: fixed;
        inset: 0;
        width: 100vw;
        height: 100dvh;
        overflow: hidden;
        pointer-events: none;
        z-index: 1;
    }}

    .orb {{
        position: absolute;
        border-radius: 50%;
        filter: blur(2px);
        opacity: 0.45;
        animation: floatOrb linear infinite;
    }}

    @keyframes floatOrb {{
        0% {{ transform: translateY(105dvh) scale(0.85) rotate(0deg); opacity: 0; }}
        15% {{ opacity: 0.5; }}
        85% {{ opacity: 0.45; }}
        100% {{ transform: translateY(-15dvh) scale(1.1) rotate(180deg); opacity: 0; }}
    }}

    .sparkle {{
        position: absolute;
        font-size: 16px;
        opacity: 0.55;
        animation: twinkle 3.2s ease-in-out infinite alternate;
    }}

    @keyframes twinkle {{
        0% {{ transform: scale(0.75) rotate(-8deg); opacity: 0.25; }}
        100% {{ transform: scale(1.2) rotate(8deg); opacity: 0.7; }}
    }}

    #fx-canvas {{
        position: fixed;
        inset: 0;
        width: 100vw;
        height: 100dvh;
        pointer-events: none;
        z-index: 45;
    }}

    .screen {{
        position: absolute;
        inset: 0;
        height: 100dvh;
        max-height: 100dvh;
        width: 100%;
        max-width: 960px;
        margin: 0 auto;
        padding: clamp(10px, 2dvh, 20px) 16px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        text-align: center;
        opacity: 0;
        pointer-events: none;
        transform: translateY(10px);
        transition: opacity 0.55s ease, transform 0.55s ease;
        z-index: 10;
    }}

    .screen.active {{
        opacity: 1;
        pointer-events: auto;
        transform: translateY(0);
    }}

    /* =========================================================
       SCREEN 1: CALM WALK -> VISIT EVERY CANDLE -> START & BLOW
       ========================================================= */
    .serif-title {{
        font-family: 'Playfair Display', Georgia, serif;
        color: #9e4362;
        font-weight: 700;
        font-size: clamp(1.5rem, 4.6vw, 2.2rem);
        line-height: 1.16;
        margin-bottom: 6px;
        text-shadow: 0 2px 10px rgba(255, 255, 255, 0.7);
    }}

    .wish-prompt-banner {{
        font-family: 'Cormorant Garamond', Georgia, serif;
        font-style: italic;
        font-size: clamp(0.9rem, 2.4vw, 1.08rem);
        font-weight: 700;
        color: #784b5c;
        background: rgba(255, 252, 242, 0.85);
        border: 1px solid rgba(230, 194, 122, 0.75);
        border-radius: 999px;
        padding: 5px 18px;
        margin-bottom: clamp(8px, 1.8dvh, 14px);
        box-shadow: 0 4px 12px rgba(158, 67, 98, 0.08);
        max-width: 440px;
    }}

    .celebration-stage {{
        position: relative;
        width: 100%;
        max-width: 560px;
        height: clamp(235px, 38dvh, 300px);
        margin-bottom: clamp(10px, 2dvh, 16px);
        display: flex;
        justify-content: center;
        align-items: flex-end;
    }}

    .stage-floor-glow {{
        position: absolute;
        bottom: 2px;
        left: 50%;
        transform: translateX(-50%);
        width: 82%;
        height: 20px;
        background: radial-gradient(ellipse at center, rgba(158, 67, 98, 0.20) 0%, rgba(158, 67, 98, 0) 72%);
        border-radius: 50%;
        pointer-events: none;
        z-index: 1;
    }}

    .char-actor {{
        position: absolute;
        bottom: 4px;
        height: clamp(175px, 28dvh, 225px);
        width: auto;
        z-index: 3;
        pointer-events: none;
    }}

    .char-actor img {{
        height: 100%;
        width: auto;
        object-fit: contain;
        display: block;
        border: none;
        outline: none;
    }}

    .pavan-actor {{
        left: -200px;
        transform: rotate(0deg);
        transition: left 3.8s cubic-bezier(0.25, 0.82, 0.35, 1), transform 0.35s ease;
    }}
    .pavan-actor.at-cake {{
        left: calc(50% - clamp(114px, 21vw, 148px));
        transform: rotate(0deg);
    }}
    .pavan-actor.reach-c1 {{
        left: calc(50% - clamp(102px, 19vw, 134px));
        transform: rotate(2deg);
        transition: left 0.45s ease-in-out, transform 0.35s ease;
    }}
    .pavan-actor.reach-c2 {{
        left: calc(50% - clamp(80px, 15vw, 110px));
        transform: rotate(4deg);
        transition: left 0.45s ease-in-out, transform 0.35s ease;
    }}
    .pavan-actor.reach-c3 {{
        left: calc(50% - clamp(58px, 11vw, 86px));
        transform: rotate(6deg);
        transition: left 0.45s ease-in-out, transform 0.35s ease;
    }}
    .pavan-actor.upright-ready {{
        left: calc(50% - clamp(120px, 22vw, 154px));
        transform: rotate(0deg);
        transition: left 0.55s cubic-bezier(0.25, 0.85, 0.35, 1), transform 0.35s ease;
    }}

    @keyframes clapBeat {{
        0%, 100% {{ transform: scale(1) translateY(0px); }}
        50% {{ transform: scale(1.035) translateY(-3px); }}
    }}

    .pavan-actor.clapping img {{
        animation: clapBeat 0.32s ease-in-out infinite;
    }}

    .charita-actor {{
        right: -200px;
        transform: rotate(0deg);
        transition: right 3.8s cubic-bezier(0.25, 0.82, 0.35, 1), transform 0.35s ease;
    }}
    .charita-actor.at-cake {{
        right: calc(50% - clamp(114px, 21vw, 148px));
        transform: rotate(0deg);
    }}
    .charita-actor.standing-ready {{
        right: calc(50% - clamp(114px, 21vw, 148px));
        transform: rotate(0deg);
        transition: right 0.45s ease, transform 0.42s cubic-bezier(0.22, 0.85, 0.36, 1);
    }}
    .charita-actor.leaning-blow {{
        right: calc(50% - clamp(104px, 19vw, 138px));
        transform: rotate(-7deg);
        transition: right 0.25s ease-out, transform 0.28s ease-out;
    }}

    @media (max-width: 600px) {{
        .charita-actor.at-cake,
        .charita-actor.standing-ready {{
            right: calc(50% - clamp(132px, 25vw, 152px));
            transform: translateX(10px) scale(0.95);
            transform-origin: bottom center;
        }}
        .charita-actor.leaning-blow {{
            right: calc(50% - clamp(122px, 23vw, 142px));
            transform: translateX(8px) scale(0.95) rotate(-7deg);
            transform-origin: bottom center;
        }}
    }}

    .cake-table-unit {{
        position: relative;
        z-index: 7;
        display: flex;
        flex-direction: column;
        align-items: center;
        margin-bottom: 4px;
    }}

    .cake-area {{
        display: flex;
        flex-direction: column;
        align-items: center;
        cursor: pointer;
        position: relative;
        padding: 12px 16px 0 16px;
        touch-action: manipulation;
    }}

    .candles-row {{
        display: flex;
        gap: clamp(16px, 3.6vw, 24px);
        align-items: flex-end;
        margin-bottom: -2px;
        z-index: 2;
    }}

    .candle {{
        position: relative;
        width: 9px;
        height: clamp(28px, 4.5dvh, 35px);
        background: repeating-linear-gradient(
            -35deg,
            #ffffff,
            #ffffff 4px,
            #d488a1 4px,
            #d488a1 8px
        );
        border-radius: 3px 3px 0 0;
    }}

    .candle::before {{
        content: "";
        position: absolute;
        top: -5px;
        left: 50%;
        transform: translateX(-50%);
        width: 2px;
        height: 5px;
        background: #6b4c57;
    }}

    .flame-pivot {{
        position: absolute;
        top: -5px;
        left: 50%;
        width: 0;
        height: 0;
        transform-origin: bottom center;
        transition: transform 0.08s ease-out;
    }}

    .flame {{
        position: absolute;
        bottom: 2px;
        left: -6px;
        width: 12px;
        height: 19px;
        background: radial-gradient(ellipse at bottom, #fff7b2 0%, #ffb347 65%, #ff7b29 100%);
        border-radius: 50% 50% 40% 40%;
        box-shadow: 0 0 14px 4px rgba(255, 196, 87, 0.65);
        animation: flicker 0.16s infinite alternate;
        transform-origin: bottom center;
        transition: opacity 0.45s ease, transform 0.45s ease;
    }}

    .flame.unlit, .flame.out {{
        opacity: 0;
        transform: scale(0.05);
        animation: none;
    }}

    @keyframes flicker {{
        0% {{ transform: scale(1) rotate(-2deg); }}
        100% {{ transform: scale(1.07, 0.94) rotate(2deg); }}
    }}

    .cake-icing {{
        width: clamp(132px, 30vw, 165px);
        height: 11px;
        background: #ffffff;
        border-radius: 9px 9px 3px 3px;
        box-shadow: 0 2px 5px rgba(158, 67, 98, 0.12);
        z-index: 2;
    }}

    .cake-body {{
        width: clamp(124px, 28vw, 155px);
        height: clamp(36px, 5.8dvh, 45px);
        background: linear-gradient(180deg, #f3a6bf 0%, #e58ca8 100%);
        border-radius: 2px 2px 8px 8px;
        box-shadow: 0 6px 14px rgba(158, 67, 98, 0.18);
    }}

    .cake-stand-top {{
        width: clamp(148px, 33vw, 184px);
        height: 7px;
        background: linear-gradient(90deg, #f7e1a0, #fff8dc, #e5be67);
        border-radius: 999px;
        box-shadow: 0 3px 8px rgba(140, 95, 25, 0.25);
        margin-top: -1px;
    }}

    .cake-stand-pillar {{
        width: 15px;
        height: clamp(24px, 4dvh, 32px);
        background: linear-gradient(90deg, #d8ae52, #fff1be, #c79838);
    }}

    .cake-stand-base {{
        width: clamp(78px, 17vw, 96px);
        height: 8px;
        background: linear-gradient(90deg, #d8ae52, #fff1be, #c79838);
        border-radius: 6px 6px 2px 2px;
        box-shadow: 0 4px 10px rgba(120, 75, 20, 0.25);
    }}

    .btn-rose {{
        background: linear-gradient(135deg, #d66686 0%, #a83b5c 100%);
        color: #ffffff;
        border: 1.5px solid rgba(255, 224, 155, 0.65);
        border-radius: 999px;
        padding: clamp(11px, 1.9dvh, 14px) clamp(28px, 5.8vw, 38px);
        font-size: clamp(0.92rem, 2.4vw, 1.02rem);
        font-weight: 700;
        cursor: pointer;
        box-shadow: 0 8px 22px rgba(158, 67, 98, 0.30), inset 0 1px 0 rgba(255, 255, 255, 0.4);
        transition: transform 0.16s ease, box-shadow 0.2s ease, opacity 0.3s ease;
    }}

    .btn-rose:hover {{
        transform: translateY(-2px) scale(1.02);
        box-shadow: 0 12px 28px rgba(158, 67, 98, 0.38);
    }}

    .btn-rose:active {{
        transform: scale(0.96);
    }}

    .controls-slot {{
        min-height: 72px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        gap: 6px;
    }}

    .status-pill {{
        background: rgba(255, 255, 255, 0.92);
        color: #9e4362;
        border-radius: 999px;
        padding: 10px 24px;
        font-size: clamp(0.88rem, 2.2vw, 0.98rem);
        font-weight: 700;
        box-shadow: 0 4px 14px rgba(158, 67, 98, 0.14);
        min-width: 255px;
        transition: transform 0.15s ease;
    }}

    .status-pill.blowing {{
        transform: scale(1.04);
        box-shadow: 0 6px 20px rgba(200, 100, 128, 0.28);
    }}

    .progress-track {{
        width: 180px;
        height: 7px;
        background: rgba(255, 255, 255, 0.78);
        border-radius: 999px;
        margin-top: 8px;
        overflow: hidden;
    }}

    .progress-fill {{
        height: 100%;
        width: 0%;
        background: linear-gradient(90deg, #e07a96, #b84266);
        border-radius: 999px;
        transition: width 0.12s ease;
    }}

    /* =========================================================
       SCREEN 2: UPGRADED LUXURY POLAROID GALLERY & GREETING
       ========================================================= */
    @keyframes gentleFloat {{
        0%, 100% {{ transform: translateY(0px) rotate(-0.6deg); }}
        50% {{ transform: translateY(-6px) rotate(0.6deg); }}
    }}

    @keyframes haloSpin {{
        from {{ transform: translate(-50%, -50%) rotate(0deg); }}
        to {{ transform: translate(-50%, -50%) rotate(360deg); }}
    }}

    .s2-badge {{
        font-size: 0.72rem;
        font-weight: 800;
        letter-spacing: 2px;
        text-transform: uppercase;
        color: #8f5c14;
        background: rgba(255, 250, 236, 0.88);
        border: 1px solid rgba(217, 171, 78, 0.65);
        border-radius: 999px;
        padding: 4px 14px;
        margin-bottom: clamp(8px, 1.5dvh, 12px);
        box-shadow: 0 4px 12px rgba(158, 67, 98, 0.08);
    }}

    .polaroid-stage-wrap {{
        position: relative;
        display: flex;
        align-items: center;
        justify-content: center;
        margin-bottom: clamp(8px, 1.6dvh, 14px);
    }}

    .polaroid-halo {{
        position: absolute;
        top: 50%;
        left: 50%;
        width: clamp(260px, 38dvh, 330px);
        height: clamp(260px, 38dvh, 330px);
        border-radius: 50%;
        border: 1.5px dashed rgba(217, 171, 78, 0.52);
        background: radial-gradient(circle, rgba(255, 235, 180, 0.42) 0%, transparent 70%);
        pointer-events: none;
        animation: haloSpin 32s linear infinite;
        z-index: 0;
    }}

    .polaroid-stack {{
        position: relative;
        width: clamp(198px, 29dvh, 252px);
        height: clamp(256px, 38dvh, 332px);
        flex-shrink: 0;
        animation: gentleFloat 4.5s ease-in-out infinite;
        cursor: pointer;
        z-index: 2;
    }}

    .polaroid-back {{
        position: absolute;
        inset: 0;
        background: #fffdf8;
        border-radius: 20px;
        border: 1.5px solid rgba(225, 182, 95, 0.6);
        box-shadow: 0 10px 24px rgba(120, 60, 80, 0.14);
        transition: transform 0.35s ease;
    }}

    .polaroid-back-1 {{
        transform: rotate(-6deg) translate(-8px, 5px);
        z-index: 1;
    }}

    .polaroid-back-2 {{
        transform: rotate(5.5deg) translate(8px, 4px);
        z-index: 2;
    }}

    .polaroid-front {{
        position: relative;
        width: 100%;
        height: 100%;
        background: linear-gradient(155deg, #ffffff 0%, #fff8eb 100%);
        padding: 9px 9px 32px 9px;
        border-radius: 20px;
        border: 2px solid #e0b65c;
        box-shadow:
            0 18px 38px rgba(120, 50, 75, 0.24),
            0 0 26px rgba(255, 224, 150, 0.55),
            inset 0 0 0 3px #fffdf8;
        z-index: 3;
        display: flex;
        flex-direction: column;
        transition: transform 0.32s cubic-bezier(0.34, 1.56, 0.64, 1);
    }}

    .polaroid-stack.flipping .polaroid-front {{
        transform: scale(0.94) rotate(3deg);
    }}

    .polaroid-front img {{
        width: 100%;
        height: 100%;
        object-fit: cover;
        object-position: center 20%;
        border-radius: 13px;
        display: block;
        transition: opacity 0.28s ease, filter 0.28s ease;
    }}

    .polaroid-footer {{
        position: absolute;
        bottom: 7px;
        left: 12px;
        right: 12px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-family: 'Cormorant Garamond', Georgia, serif;
        font-style: italic;
        font-size: 0.82rem;
        font-weight: 700;
        color: #8c5a6c;
    }}

    .polaroid-dots {{
        display: flex;
        gap: 5px;
    }}

    .polaroid-dot {{
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: #dfbcc8;
        cursor: pointer;
        transition: background 0.2s ease, transform 0.2s ease;
    }}

    .polaroid-dot.active {{
        background: #9e4362;
        transform: scale(1.3);
    }}

    .italic-caption {{
        font-family: 'Cormorant Garamond', Georgia, serif;
        font-style: italic;
        font-weight: 700;
        color: #705562;
        font-size: clamp(0.95rem, 2.4vw, 1.12rem);
        background: rgba(255, 253, 248, 0.82);
        border: 1px solid rgba(224, 182, 92, 0.45);
        padding: 4px 16px;
        border-radius: 999px;
        margin-bottom: 6px;
        min-height: 1.5em;
        transition: opacity 0.25s ease;
    }}

    .hero-name {{
        font-family: 'Cinzel Decorative', 'Playfair Display', Georgia, serif;
        background: linear-gradient(180deg, #a8284e 0%, #6b112c 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 700;
        font-size: clamp(1.65rem, 4.8vw, 2.35rem);
        line-height: 1.18;
        margin-bottom: clamp(10px, 2dvh, 16px);
        filter: drop-shadow(0 2px 6px rgba(255, 255, 255, 0.85));
    }}

    .replay-link {{
        margin-top: clamp(8px, 1.8dvh, 14px);
        font-size: 0.82rem;
        color: #8c5a6c;
        font-weight: 600;
        background: none;
        border: none;
        text-decoration: underline;
        cursor: pointer;
    }}

    /* =========================================================
       SCREEN 3: ULTRA-LUXURY ROYAL FOLDED INVITATION
       ========================================================= */
    .invitation-stage {{
        perspective: 2000px;
        width: clamp(265px, 62vw, 330px);
        height: clamp(390px, 66dvh, 468px);
        position: relative;
        margin-bottom: clamp(10px, 2dvh, 16px);
    }}

    @keyframes goldShimmer {{
        0% {{ transform: translateX(-140%) skewX(-22deg); }}
        100% {{ transform: translateX(240%) skewX(-22deg); }}
    }}

    .folio-center {{
        position: relative;
        width: 100%;
        height: 100%;
        background: radial-gradient(circle at 50% 30%, #6e1530 0%, #3a0716 100%);
        border-radius: 14px;
        padding: 12px;
        box-shadow:
            0 28px 55px rgba(58, 7, 22, 0.45),
            0 8px 20px rgba(180, 130, 50, 0.25),
            inset 0 0 0 2px #f0d078,
            inset 0 0 0 4px #8a6118,
            inset 0 0 24px rgba(0, 0, 0, 0.65);
        display: flex;
        justify-content: center;
        align-items: center;
    }}

    .parchment-sheet {{
        position: relative;
        width: 100%;
        height: 100%;
        background:
            radial-gradient(circle at 50% 30%, #fffef9 0%, #fbf2de 55%, #f2e0bc 100%);
        border: 2px solid #d4aa4c;
        border-radius: 8px;
        padding: clamp(12px, 2.4dvh, 20px) clamp(14px, 3vw, 22px);
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        box-shadow:
            inset 0 0 0 4px #fdf8ec,
            inset 0 0 0 5.5px rgba(212, 170, 76, 0.55),
            inset 0 0 32px rgba(176, 128, 48, 0.24);
        overflow: hidden;
        opacity: 0;
        transition: opacity 0.25s ease;
    }}

    .parchment-sheet.revealed {{
        opacity: 1;
    }}

    .watermark-mandala {{
        position: absolute;
        width: 210px;
        height: 210px;
        opacity: 0.08;
        pointer-events: none;
        animation: slowSpin 45s linear infinite;
    }}

    @keyframes slowSpin {{
        from {{ transform: rotate(0deg); }}
        to {{ transform: rotate(360deg); }}
    }}

    .corner-gold {{
        position: absolute;
        width: 54px;
        height: 54px;
        pointer-events: none;
        opacity: 0.95;
    }}
    .corner-tl {{ top: 6px; left: 6px; }}
    .corner-tr {{ top: 6px; right: 6px; transform: scaleX(-1); }}
    .corner-bl {{ bottom: 6px; left: 6px; transform: scaleY(-1); }}
    .corner-br {{ bottom: 6px; right: 6px; transform: scale(-1, -1); }}

    .gold-divider {{
        width: 72%;
        height: 14px;
        margin: 2px 0 7px 0;
    }}

    .wish-heading {{
        font-family: 'Cinzel Decorative', 'Playfair Display', Georgia, serif;
        background: linear-gradient(180deg, #a6264b 0%, #5e0e25 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: clamp(1.1rem, 3.3vw, 1.4rem);
        font-weight: 700;
        line-height: 1.22;
        z-index: 2;
        filter: drop-shadow(0 1px 0 rgba(255, 255, 255, 0.9));
    }}

    .emoji-hero {{
        font-size: clamp(1.05rem, 2.8vw, 1.28rem);
        margin: 2px 0;
        z-index: 2;
    }}

    .wish-body {{
        z-index: 2;
    }}

    .wish-body p {{
        font-family: 'Cormorant Garamond', Georgia, serif;
        font-size: clamp(0.9rem, 2.35vw, 1.06rem);
        font-weight: 600;
        color: #3d2831;
        line-height: 1.38;
        margin-bottom: clamp(4px, 1dvh, 7px);
    }}

    .wish-body p:last-child {{
        margin-bottom: 0;
    }}

    .letter-signoff {{
        margin-top: clamp(7px, 1.4dvh, 11px);
        padding-top: 5px;
        border-top: 1px dashed rgba(197, 155, 60, 0.55);
        font-family: 'Playfair Display', Georgia, serif;
        font-style: italic;
        font-size: clamp(0.84rem, 2.2vw, 0.96rem);
        font-weight: 700;
        color: #8c2040;
        z-index: 2;
    }}

    .flap {{
        position: absolute;
        top: 0;
        height: 100%;
        width: 51%;
        transform-style: preserve-3d;
        transition: transform 1.35s cubic-bezier(0.32, 0.05, 0.22, 1);
        pointer-events: none;
    }}

    .flap-right {{
        right: 0;
        transform-origin: right center;
        z-index: 20;
        transform: rotateY(0deg);
    }}

    .flap-right.open {{
        transform: rotateY(156deg);
    }}

    .flap-left {{
        left: 0;
        width: 53.5%;
        transform-origin: left center;
        z-index: 25;
        transform: rotateY(0deg);
    }}

    .flap-left.open {{
        transform: rotateY(-156deg);
    }}

    .flap-face {{
        position: absolute;
        inset: 0;
        backface-visibility: hidden;
        -webkit-backface-visibility: hidden;
        background: radial-gradient(circle at 30% 25%, #731834 0%, #3d0818 100%);
        border: 2px solid #f0d078;
        box-shadow:
            0 12px 28px rgba(45, 8, 20, 0.48),
            inset 0 0 0 2px #7c5612,
            inset 0 0 18px rgba(0, 0, 0, 0.55);
        padding: 10px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
    }}

    .flap-left .flap-face {{
        border-radius: 14px 4px 4px 14px;
    }}

    .flap-right .flap-face {{
        border-radius: 4px 14px 14px 4px;
    }}

    .damask-panel {{
        width: 100%;
        height: 100%;
        border: 1.5px solid rgba(240, 208, 120, 0.85);
        border-radius: 7px;
        position: relative;
        overflow: hidden;
        background-color: rgba(38, 6, 16, 0.25);
        background-image: url("data:image/svg+xml,%3Csvg width='44' height='44' viewBox='0 0 44 44' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' stroke='%23f0d078' stroke-width='0.95' stroke-opacity='0.38'%3E%3Cpath d='M22 2 C27 11, 33 17, 42 22 C33 27, 27 33, 22 42 C17 33, 11 27, 2 22 C11 17, 17 11, 22 2 Z'/%3E%3Ccircle cx='22' cy='22' r='5'/%3E%3Ccircle cx='22' cy='22' r='1.8' fill='%23f0d078'/%3E%3Ccircle cx='0' cy='0' r='3.5'/%3E%3Ccircle cx='44' cy='0' r='3.5'/%3E%3Ccircle cx='0' cy='44' r='3.5'/%3E%3Ccircle cx='44' cy='44' r='3.5'/%3E%3C/g%3E%3C/svg%3E");
        box-shadow: inset 0 0 16px rgba(0, 0, 0, 0.5);
    }}

    .damask-panel::after {{
        content: "";
        position: absolute;
        inset: 0;
        background: linear-gradient(90deg, transparent 0%, rgba(255, 240, 185, 0.28) 50%, transparent 100%);
        animation: goldShimmer 3.8s ease-in-out infinite;
    }}

    .lace-trim {{
        position: absolute;
        top: 3px;
        bottom: 3px;
        right: -15px;
        width: 20px;
        background-image: url("data:image/svg+xml,%3Csvg width='20' height='26' viewBox='0 0 20 26' xmlns='http://www.w3.org/2000/svg'%3E%3Cpath d='M0,0 Q18,6.5 18,13 Q18,19.5 0,26 Z' fill='%23fff8eb' stroke='%23d9ae4e' stroke-width='1'/%3E%3Ccircle cx='7' cy='13' r='3.2' fill='none' stroke='%23c59b3c' stroke-width='0.9'/%3E%3Ccircle cx='13.5' cy='13' r='1.8' fill='%23ffffff' stroke='%23d4af37' stroke-width='0.6'/%3E%3Ccircle cx='4' cy='5' r='1.2' fill='%23d4af37'/%3E%3Ccircle cx='4' cy='21' r='1.2' fill='%23d4af37'/%3E%3C/svg%3E");
        background-repeat: repeat-y;
        filter: drop-shadow(3px 0 4px rgba(35, 6, 15, 0.42));
        z-index: 6;
    }}

    .flap-back {{
        transform: rotateY(180deg);
        background: radial-gradient(circle at center, #6e1530 0%, #3a0716 100%);
        border: 2px solid #f0d078;
        box-shadow: inset 0 0 0 2px #8a6118;
        padding: 10px;
    }}

    .flap-inner-ornate {{
        width: 100%;
        height: 100%;
        background: radial-gradient(circle at center, #fffdf7 0%, #f5e5c6 100%);
        border: 1.5px solid #d4aa4c;
        border-radius: 7px;
        box-shadow: inset 0 0 0 3.5px #fcf6e8, inset 0 0 0 5px rgba(212, 170, 76, 0.55);
        display: flex;
        justify-content: center;
        align-items: center;
        padding: 8px;
        position: relative;
        overflow: hidden;
    }}

    .flap-inner-ornate svg {{
        width: 100%;
        height: 100%;
    }}

    @keyframes sealPulse {{
        0%, 100% {{ transform: translateY(-50%) scale(1); }}
        50% {{ transform: translateY(-50%) scale(1.06); }}
    }}

    .seal-assembly {{
        position: absolute;
        top: 50%;
        left: -3px;
        right: -3px;
        transform: translateY(-50%);
        z-index: 35;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        cursor: pointer;
        pointer-events: auto;
        animation: sealPulse 2.2s ease-in-out infinite;
        transition: opacity 0.65s ease, transform 0.65s cubic-bezier(0.34, 1.56, 0.64, 1);
    }}

    .seal-assembly.unlocked {{
        opacity: 0;
        pointer-events: none;
        animation: none;
        transform: translateY(-50%) scale(1.24);
    }}

    .satin-band {{
        position: absolute;
        left: 0;
        right: 0;
        height: 22px;
        background: linear-gradient(180deg, #faeaaf 0%, #d4a33b 42%, #8a6012 56%, #edd079 100%);
        box-shadow: 0 5px 14px rgba(25, 4, 10, 0.55);
        border-top: 1px solid #fff7d1;
        border-bottom: 1px solid #6e4a0a;
    }}

    .bow-svg {{
        position: relative;
        width: 145px;
        height: 115px;
        filter: drop-shadow(0 8px 16px rgba(25, 4, 10, 0.58));
    }}

    .tap-seal-hint {{
        position: relative;
        margin-top: -10px;
        background: rgba(255, 250, 235, 0.94);
        color: #731129;
        border: 1px solid #d4aa4c;
        border-radius: 999px;
        padding: 4px 14px;
        font-size: 0.74rem;
        font-weight: 700;
        letter-spacing: 0.5px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.35);
    }}

    .final-actions {{
        display: flex;
        gap: 10px;
        flex-wrap: wrap;
        justify-content: center;
        align-items: center;
        z-index: 40;
    }}

    .btn-pill-sm {{
        border: none;
        border-radius: 999px;
        padding: 10px 22px;
        font-size: clamp(0.84rem, 2.2vw, 0.94rem);
        font-weight: 700;
        cursor: pointer;
        box-shadow: 0 6px 16px rgba(100, 60, 80, 0.22);
        transition: transform 0.16s ease, box-shadow 0.2s ease;
    }}

    .btn-pill-sm:hover {{
        transform: translateY(-2px);
    }}

    .btn-pill-sm:active {{
        transform: scale(0.95);
    }}

    .btn-back {{
        background: linear-gradient(135deg, #a67d92, #876175);
        color: #ffffff;
    }}

    .btn-finale {{
        background: linear-gradient(135deg, #e5b34b, #c28822);
        color: #ffffff;
    }}

    .btn-premiere {{
        background: linear-gradient(135deg, #9e0d26 0%, #580615 100%);
        color: #ffe494;
        border: 1.5px solid #f2cf7e;
        box-shadow: 0 8px 22px rgba(120, 12, 32, 0.36);
    }}

    /* =========================================================
       SCREEN 4: FROSTED BALLOON WISH STAGE + NEW CONSTELLATION & CROWN
       ========================================================= */
    .balloon-arena {{
        position: relative;
        width: 100%;
        max-width: 720px;
        height: clamp(275px, 47dvh, 365px);
        margin: 4px 0 10px 0;
        border-radius: 26px;
        background: rgba(255, 252, 246, 0.42);
        backdrop-filter: blur(8px);
        -webkit-backdrop-filter: blur(8px);
        border: 1.5px solid rgba(224, 182, 92, 0.48);
        box-shadow:
            0 16px 38px rgba(158, 67, 98, 0.12),
            inset 0 0 28px rgba(255, 255, 255, 0.65);
        overflow: hidden;
    }}

    /* NEW: Subtle Corner Filigree Flourishes inside Page 4 Stage */
    .arena-corner {{
        position: absolute;
        width: 44px;
        height: 44px;
        pointer-events: none;
        opacity: 0.42;
        z-index: 2;
    }}
    .arena-corner.tl {{ top: 8px; left: 8px; }}
    .arena-corner.tr {{ top: 8px; right: 8px; transform: scaleX(-1); }}
    .arena-corner.bl {{ bottom: 8px; left: 8px; transform: scaleY(-1); }}
    .arena-corner.br {{ bottom: 8px; right: 8px; transform: scale(-1, -1); }}

    /* NEW: Golden Constellation Ribbon SVG linking the revealed words */
    #constellation-svg {{
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        pointer-events: none;
        z-index: 9;
        opacity: 0;
        transition: opacity 0.8s ease;
    }}

    #constellation-svg.visible {{
        opacity: 1;
    }}

    #constellation-path {{
        fill: none;
        stroke: url(#goldTrailGrad);
        stroke-width: 2.6;
        stroke-linecap: round;
        stroke-dasharray: 900;
        stroke-dashoffset: 900;
        filter: drop-shadow(0 0 6px rgba(242, 193, 78, 0.75));
        transition: stroke-dashoffset 1.3s cubic-bezier(0.22, 0.85, 0.36, 1);
    }}

    #constellation-svg.visible #constellation-path {{
        stroke-dashoffset: 0;
    }}

    @keyframes balloonBob {{
        0%, 100% {{ transform: translateY(0px) rotate(-2.5deg); }}
        50% {{ transform: translateY(-9px) rotate(2.5deg); }}
    }}

    .balloon-item {{
        position: absolute;
        width: clamp(62px, 12.5vw, 78px);
        height: clamp(96px, 16dvh, 118px);
        display: flex;
        flex-direction: column;
        align-items: center;
        cursor: pointer;
        animation: balloonBob ease-in-out infinite;
        transition: transform 0.22s ease, opacity 0.22s ease;
        z-index: 6;
    }}

    .balloon-item:hover {{
        filter: brightness(1.06);
    }}

    .balloon-shell {{
        position: relative;
        width: 100%;
        height: 76%;
        border-radius: 50% 50% 48% 48% / 56% 56% 44% 44%;
        box-shadow:
            inset -9px -12px 18px rgba(0, 0, 0, 0.16),
            inset 7px 9px 14px rgba(255, 255, 255, 0.72),
            0 10px 20px rgba(120, 50, 75, 0.22);
        display: flex;
        justify-content: center;
        align-items: center;
        font-size: clamp(1.2rem, 3vw, 1.5rem);
    }}

    .balloon-shell::before {{
        content: "";
        position: absolute;
        top: 14%;
        left: 22%;
        width: 12px;
        height: 20px;
        border-radius: 50%;
        background: rgba(255, 255, 255, 0.55);
        transform: rotate(-28deg);
    }}

    .balloon-shell::after {{
        content: "";
        position: absolute;
        bottom: -5px;
        left: 50%;
        transform: translateX(-50%);
        width: 11px;
        height: 7px;
        background: inherit;
        clip-path: polygon(50% 100%, 0 0, 100% 0);
    }}

    .balloon-cord {{
        width: 1.5px;
        height: 24%;
        background: linear-gradient(180deg, rgba(160, 110, 125, 0.7), rgba(160, 110, 125, 0.15));
    }}

    .balloon-item.popped {{
        opacity: 0;
        transform: scale(1.4);
        pointer-events: none;
    }}

    .word-chip {{
        position: absolute;
        top: 50%;
        left: 50%;
        background: linear-gradient(145deg, #ffffff 0%, #fff7e6 100%);
        border: 1.5px solid #d8ab4c;
        color: #8c2040;
        font-family: 'Playfair Display', Georgia, serif;
        font-weight: 700;
        font-size: clamp(0.86rem, 2.3vw, 1.1rem);
        padding: 7px 14px;
        border-radius: 999px;
        white-space: nowrap;
        box-shadow: 0 8px 20px rgba(140, 55, 80, 0.18), inset 0 0 0 1px #fffdf8;
        opacity: 0;
        transform: translate(-50%, -50%) scale(0.6);
        transition: left 0.85s cubic-bezier(0.22, 0.85, 0.36, 1),
                    top 0.85s cubic-bezier(0.22, 0.85, 0.36, 1),
                    transform 0.55s cubic-bezier(0.22, 0.85, 0.36, 1),
                    opacity 0.4s ease;
        z-index: 12;
        pointer-events: none;
    }}

    .word-chip.revealed {{
        opacity: 1;
        transform: translate(-50%, -50%) scale(1);
    }}

    /* NEW: Golden Royal Crown floating above "Charita!" when sentence settles */
    .word-crown {{
        position: absolute;
        top: -22px;
        left: 50%;
        transform: translateX(-50%) scale(0) rotate(-12deg);
        font-size: 1.25rem;
        filter: drop-shadow(0 3px 6px rgba(180, 120, 20, 0.45));
        transition: transform 0.65s cubic-bezier(0.34, 1.56, 0.64, 1);
        pointer-events: none;
    }}

    .word-chip.crowned .word-crown {{
        transform: translateX(-50%) scale(1) rotate(0deg);
    }}

    @media (max-width: 600px) {{
        .word-chip {{
            font-size: 0.78rem;
            padding: 5px 10px;
        }}
        .assembled-sentence-box {{
            padding: 6px 12px;
            max-width: 96%;
        }}
    }}

    .assembled-sentence-box {{
        margin-top: 2px;
        min-height: 46px;
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 8px;
        padding: 7px 20px;
        border-radius: 999px;
        background: linear-gradient(135deg, rgba(255, 253, 248, 0.94), rgba(255, 244, 222, 0.94));
        border: 1.5px solid #d9ab4e;
        opacity: 0;
        transform: translateY(6px);
        transition: opacity 0.65s ease, transform 0.65s ease, box-shadow 0.65s ease;
    }}

    .assembled-sentence-box.shown {{
        opacity: 1;
        transform: translateY(0);
        box-shadow: 0 10px 26px rgba(158, 67, 98, 0.18), 0 0 22px rgba(242, 193, 78, 0.35);
    }}

    .assembled-sentence-text {{
        font-family: 'Cinzel Decorative', 'Playfair Display', Georgia, serif;
        font-weight: 700;
        font-size: clamp(0.94rem, 2.9vw, 1.38rem);
        color: #8c2040;
    }}

    .krishna-accent {{
        font-size: clamp(1.05rem, 2.8vw, 1.3rem);
    }}

    .balloon-progress {{
        font-size: 0.82rem;
        font-weight: 700;
        color: #8c5a6c;
        margin: 6px 0 8px;
    }}

    /* =========================================================
       SCREEN 5: 3D CINEMA HALL + REALISTIC CURTAINS + CAMERA ZOOM
       ========================================================= */
    /* =========================================================
       SCREEN 5: 3D CINEMA HALL + CURVED CURTAINS + MOBILE IMAX ZOOM
       ========================================================= */
    #screen-5 {{
        max-width: 100vw !important;
        width: 100vw !important;
        height: 100dvh !important;
        padding: 0 !important;
        z-index: 50;
        background: #060204;
        color: #fff8e7;
    }}

    #ticket-stage {{
        position: absolute;
        inset: 0;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 16px;
        z-index: 55;
        background: radial-gradient(circle at 50% 30%, #2a0d1c 0%, #09040a 75%);
        transition: opacity 0.8s ease, transform 0.8s ease;
    }}

    #ticket-stage.hidden {{
        opacity: 0;
        transform: scale(1.06);
        pointer-events: none;
    }}

    .marquee-badge {{
        font-size: clamp(11px, 2vw, 13px);
        letter-spacing: 3px;
        text-transform: uppercase;
        color: #ffd875;
        border: 1px solid rgba(255, 216, 117, 0.45);
        padding: 6px 16px;
        border-radius: 999px;
        margin-bottom: 18px;
        background: rgba(255, 216, 117, 0.08);
        box-shadow: 0 0 20px rgba(255, 195, 75, 0.25);
    }}

    .ticket-card {{
        width: min(92vw, 540px);
        background: linear-gradient(135deg, #f8d47c 0%, #e5a93b 48%, #f6cf6e 100%);
        color: #2b1404;
        border-radius: 18px;
        display: flex;
        flex-direction: row;
        overflow: hidden;
        text-align: left;
        box-shadow: 0 24px 60px rgba(0, 0, 0, 0.75), 0 0 35px rgba(255, 200, 80, 0.35);
        position: relative;
        transition: transform 0.5s cubic-bezier(0.22, 1, 0.36, 1);
    }}

    .ticket-main {{
        flex: 1;
        padding: clamp(18px, 4vw, 28px);
        border-right: 2px dashed rgba(43, 20, 4, 0.35);
        position: relative;
    }}

    .ticket-main::before, .ticket-main::after {{
        content: '';
        position: absolute;
        right: -11px;
        width: 20px;
        height: 20px;
        background: #12060d;
        border-radius: 50%;
    }}
    .ticket-main::before {{ top: -10px; }}
    .ticket-main::after {{ bottom: -10px; }}

    .ticket-sub {{
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 2px;
        text-transform: uppercase;
        opacity: 0.75;
    }}

    .ticket-title {{
        font-family: 'Cinzel Decorative', 'Playfair Display', Georgia, serif;
        font-size: clamp(20px, 4.8vw, 30px);
        font-weight: 900;
        line-height: 1.15;
        margin: 6px 0 8px;
        letter-spacing: 0.5px;
    }}

    .ticket-meta {{
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 8px;
        margin-top: 14px;
        padding-top: 12px;
        border-top: 1px solid rgba(43, 20, 4, 0.2);
        font-size: 11px;
    }}

    .ticket-meta span {{
        display: block;
        font-weight: 800;
        font-size: 13px;
        margin-top: 2px;
    }}

    .ticket-stub {{
        width: clamp(92px, 24vw, 125px);
        background: rgba(43, 20, 4, 0.08);
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 12px;
        text-align: center;
        transition: transform 0.6s ease, opacity 0.6s ease;
    }}

    .ticket-card.torn .ticket-stub {{
        transform: translateY(28px) rotate(12deg);
        opacity: 0.3;
    }}

    .barcode {{
        width: 70%;
        height: 36px;
        background: repeating-linear-gradient(
            90deg,
            #2b1404 0px, #2b1404 3px,
            transparent 3px, transparent 6px,
            #2b1404 6px, #2b1404 7px,
            transparent 7px, transparent 10px
        );
        margin: 8px 0;
        opacity: 0.85;
    }}

    #collect-btn {{
        margin-top: 24px;
        padding: 14px 32px;
        font-size: clamp(14px, 3vw, 16px);
        font-weight: 800;
        letter-spacing: 0.8px;
        color: #1f0d02;
        background: linear-gradient(180deg, #ffe28a 0%, #f5b638 100%);
        border: none;
        border-radius: 999px;
        cursor: pointer;
        box-shadow: 0 10px 30px rgba(245, 182, 56, 0.45);
        transition: transform 0.2s, box-shadow 0.2s;
    }}

    #collect-btn:hover {{
        transform: translateY(-2px) scale(1.03);
        box-shadow: 0 14px 36px rgba(255, 210, 90, 0.65);
    }}

    #cinema-hall {{
        position: absolute;
        inset: 0;
        overflow: hidden;
        background: #050203;
        opacity: 0;
        transition: opacity 1s ease;
    }}

    #cinema-hall.active {{
        opacity: 1;
    }}

    #hall-camera {{
        position: relative;
        width: 100vw;
        height: 100dvh;
        transform-origin: 50% 42%;
        transform: scale(1) translateY(0%);
        transition: transform 2.6s cubic-bezier(0.25, 0.88, 0.32, 1);
    }}

    #hall-camera.zoomed-in {{
        transform: scale(1.42) translateY(3.5%);
    }}

    .hall-ceiling {{
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 22%;
        background: linear-gradient(180deg, #060608 0%, #121014 100%);
        z-index: 2;
        pointer-events: none;
    }}

    .spotlights-row {{
        position: absolute;
        top: 0;
        left: 16%;
        right: 16%;
        height: 44%;
        display: flex;
        justify-content: space-around;
        pointer-events: none;
        z-index: 6;
        transition: opacity 1.4s ease;
    }}

    #hall-camera.zoomed-in .spotlights-row {{
        opacity: 0.12;
    }}

    .spotlight-beam {{
        width: 18%;
        height: 100%;
        background: radial-gradient(ellipse at 50% 0%, rgba(255, 248, 225, 0.78) 0%, rgba(255, 232, 180, 0.16) 42%, transparent 74%);
        clip-path: polygon(44% 0%, 56% 0%, 100% 100%, 0% 100%);
    }}

    .wall-curtain-left, .wall-curtain-right {{
        position: absolute;
        top: 0;
        bottom: 24%;
        width: 17%;
        z-index: 5;
        background:
            repeating-linear-gradient(
                90deg,
                #3a030c 0px,
                #7e091d 11px,
                #46040f 22px,
                #960c24 33px,
                #2e0209 44px
            );
        box-shadow: inset 0 0 40px rgba(0, 0, 0, 0.85);
    }}

    .wall-curtain-left {{
        left: 0;
        clip-path: polygon(0 0, 100% 14%, 100% 94%, 0 100%);
    }}

    .wall-curtain-right {{
        right: 0;
        clip-path: polygon(0 14%, 100% 0, 100% 100%, 0 94%);
    }}

    .wall-pillar-left, .wall-pillar-right {{
        position: absolute;
        top: 11%;
        bottom: 25%;
        width: 4.2%;
        background: linear-gradient(180deg, #1b0509 0%, #3d0711 50%, #140306 100%);
        border-left: 1px solid rgba(255, 190, 120, 0.16);
        border-right: 1px solid rgba(255, 190, 120, 0.16);
        z-index: 6;
        display: flex;
        align-items: center;
        justify-content: center;
    }}
    .wall-pillar-left {{ left: 16.5%; }}
    .wall-pillar-right {{ right: 16.5%; }}

    .sconce-lamp {{
        width: 14px;
        height: 22px;
        border-radius: 4px;
        background: radial-gradient(circle, #fff7d6 0%, #ffae42 60%, transparent 100%);
        box-shadow: 0 0 18px 6px rgba(255, 185, 80, 0.55);
    }}

    .stage-screen-box {{
        position: absolute;
        top: 14%;
        left: 21%;
        right: 21%;
        height: 50%;
        background: #030408;
        border: 4px solid #160a0d;
        box-shadow:
            0 0 0 2px rgba(255, 200, 120, 0.14),
            0 18px 50px rgba(0, 0, 0, 0.95),
            inset 0 0 30px rgba(0, 0, 0, 0.9);
        overflow: hidden;
        z-index: 4;
        display: flex;
        align-items: center;
        justify-content: center;
    }}

    /* MOBILE IMAX FRAMING: Wider 86% screen + balanced 1.18x zoom so front seats & full video stay framed */
    @media (max-width: 768px) {{
        .wall-curtain-left, .wall-curtain-right {{
            width: 5%;
        }}
        .wall-pillar-left {{ left: 4.5%; width: 2.5%; }}
        .wall-pillar-right {{ right: 4.5%; width: 2.5%; }}
        .stage-screen-box {{
            top: 9%;
            left: 7%;
            right: 7%;
            height: 63%;
        }}
        #hall-camera {{
            transform-origin: 50% 44%;
        }}
        #hall-camera.zoomed-in {{
            transform: scale(1.18) translateY(3.2%);
        }}
    }}

    #show-video {{
        width: 100%;
        height: 100%;
        object-fit: contain;
        background: #000;
        opacity: 0;
        transition: opacity 0.8s ease;
    }}

    #show-video.visible {{
        opacity: 1;
    }}

    #video-fallback-overlay {{
        position: absolute;
        inset: 0;
        z-index: 16;
        display: none;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        gap: 10px;
        background: rgba(4, 6, 16, 0.88);
        text-align: center;
        padding: 16px;
    }}

    #video-fallback-overlay.show {{
        display: flex;
    }}

    #video-error-text {{
        font-size: 12px;
        color: #ffd875;
        max-width: 300px;
    }}

    #countdown-box {{
        position: absolute;
        inset: 0;
        z-index: 12;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        text-align: center;
        opacity: 0;
        transform: scale(0.88);
        transition: opacity 0.35s ease, transform 0.35s ease;
        pointer-events: none;
        background: radial-gradient(circle at center, rgba(245, 240, 225, 0.18) 0%, rgba(12, 14, 22, 0.92) 85%);
    }}

    #countdown-box.show {{
        opacity: 1;
        transform: scale(1);
    }}

    .count-ring {{
        width: clamp(82px, 14vw, 118px);
        height: clamp(82px, 14vw, 118px);
        border-radius: 50%;
        border: 2.5px solid rgba(255, 225, 145, 0.92);
        box-shadow: 0 0 30px rgba(255, 200, 90, 0.55), inset 0 0 20px rgba(255, 200, 90, 0.25);
        display: flex;
        align-items: center;
        justify-content: center;
        margin: 0 auto 10px;
        background: rgba(10, 8, 18, 0.72);
        position: relative;
    }}

    .count-ring::before, .count-ring::after {{
        content: '';
        position: absolute;
        background: rgba(255, 220, 130, 0.32);
    }}
    .count-ring::before {{ width: 100%; height: 1px; top: 50%; left: 0; }}
    .count-ring::after {{ width: 1px; height: 100%; left: 50%; top: 0; }}

    #count-number {{
        font-size: clamp(38px, 7vw, 56px);
        font-weight: 900;
        color: #ffe396;
        text-shadow: 0 0 22px rgba(255, 200, 80, 0.95);
        z-index: 2;
    }}

    #count-label {{
        font-size: clamp(10px, 1.6vw, 13px);
        letter-spacing: 2.5px;
        text-transform: uppercase;
        color: #ffdf8e;
    }}

    /* Smooth cross-fade overlay over the final frame of the video */
    #the-end-screen {{
        position: absolute;
        inset: 0;
        z-index: 15;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        text-align: center;
        padding: 16px;
        background: radial-gradient(circle at center, rgba(16, 22, 42, 0.84) 0%, rgba(3, 4, 10, 0.95) 88%);
        backdrop-filter: blur(4px);
        -webkit-backdrop-filter: blur(4px);
        opacity: 0;
        transform: scale(0.96);
        transition: opacity 1.1s ease, transform 1.1s ease;
        pointer-events: none;
    }}

    #the-end-screen.show {{
        opacity: 1;
        transform: scale(1);
    }}

    .end-sub {{
        font-size: clamp(10px, 1.8vw, 13px);
        letter-spacing: 3px;
        text-transform: uppercase;
        color: #ffd875;
        margin-bottom: 6px;
    }}

    .end-title {{
        font-family: 'Playfair Display', Georgia, serif;
        font-style: italic;
        font-size: clamp(34px, 7.5vw, 64px);
        font-weight: 700;
        color: #fff4d2;
        text-shadow: 0 4px 24px rgba(255, 195, 75, 0.75);
        margin-bottom: 6px;
    }}

    .end-note {{
        font-size: clamp(11px, 1.8vw, 14px);
        color: rgba(255, 240, 210, 0.88);
    }}

    /* Seamless center-meeting velvet curtains with curved tie-back opening */
    .stage-valance {{
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 10%;
        z-index: 24;
        background:
            repeating-linear-gradient(
                90deg,
                #46030e 0px,
                #8f0a21 16px,
                #520411 32px,
                #a30d27 48px
            );
        border-bottom: 3px solid #d9a43b;
        box-shadow: 0 8px 22px rgba(0, 0, 0, 0.85);
        pointer-events: none;
    }}

    .curtain-panel {{
        position: absolute;
        top: 0;
        bottom: 0;
        width: 50%;
        z-index: 20;
        background:
            repeating-linear-gradient(
                90deg,
                #3a030c 0px,
                #78081b 10px,
                #a8102b 18px,
                #610515 26px,
                #2c0208 36px
            );
        box-shadow: inset 0 0 45px rgba(0, 0, 0, 0.8);
        transition: transform 2.8s cubic-bezier(0.28, 0.88, 0.32, 1), border-radius 2.8s ease;
    }}

    .curtain-left {{
        left: 0;
        transform-origin: left top;
        box-shadow: inset -4px 0 12px rgba(0, 0, 0, 0.75), inset 0 0 40px rgba(0, 0, 0, 0.7);
        border-bottom-right-radius: 0px;
    }}

    .curtain-right {{
        right: 0;
        transform-origin: right top;
        box-shadow: inset 4px 0 12px rgba(0, 0, 0, 0.75), inset 0 0 40px rgba(0, 0, 0, 0.7);
        border-bottom-left-radius: 0px;
    }}

    .curtain-left.open {{
        transform: translateX(-86%) scaleX(0.30);
        border-bottom-right-radius: 110px;
    }}

    .curtain-right.open {{
        transform: translateX(86%) scaleX(0.30);
        border-bottom-left-radius: 110px;
    }}

    .auditorium-floor {{
        position: absolute;
        bottom: 0;
        left: 0;
        right: 0;
        height: 36%;
        background:
            linear-gradient(90deg, transparent 46.5%, #5c0c1b 47%, #7a1226 50%, #5c0c1b 53%, transparent 53.5%),
            radial-gradient(ellipse at 50% 0%, #3b0812 0%, #140307 85%);
        z-index: 8;
        display: flex;
        flex-direction: column;
        justify-content: flex-end;
        padding-bottom: 0;
        overflow: hidden;
        pointer-events: none;
    }}

    .seat-row {{
        display: flex;
        justify-content: center;
        align-items: flex-end;
        width: 100%;
        gap: 6%;
        margin-bottom: -6px;
    }}

    .seat-block {{
        display: flex;
        gap: 4px;
    }}

    .cinema-seat {{
        border-radius: 10px 10px 2px 2px;
        background: linear-gradient(180deg, #b8142e 0%, #7d091c 58%, #47040f 100%);
        border-top: 2px solid #e03a54;
        box-shadow: 0 -3px 10px rgba(0, 0, 0, 0.75), inset 0 2px 5px rgba(255, 160, 175, 0.3);
        position: relative;
    }}

    .seat-row.front .cinema-seat::after {{
        content: '';
        position: absolute;
        right: -3px;
        bottom: 0;
        width: 5px;
        height: 62%;
        background: #36030b;
        border-radius: 3px 3px 0 0;
    }}

    .seat-row.row-4 .cinema-seat {{ width: clamp(22px, 3.2vw, 36px); height: clamp(20px, 3vh, 30px); opacity: 0.55; }}
    .seat-row.row-3 .cinema-seat {{ width: clamp(28px, 4.2vw, 48px); height: clamp(26px, 4vh, 40px); opacity: 0.72; }}
    .seat-row.row-2 .cinema-seat {{ width: clamp(36px, 5.4vw, 62px); height: clamp(34px, 5.2vh, 52px); opacity: 0.88; }}
    .seat-row.front .cinema-seat {{ width: clamp(46px, 7vw, 84px); height: clamp(46px, 7.5vh, 74px); }}

    #curtain-replay-box {{
        position: absolute;
        top: 40%;
        left: 50%;
        transform: translate(-50%, -50%) translateY(14px);
        z-index: 35;
        opacity: 0;
        transition: opacity 0.8s ease, transform 0.8s ease;
        pointer-events: none;
        display: flex;
        flex-wrap: wrap;
        gap: 12px;
        justify-content: center;
        width: min(88vw, 620px);
    }}

    #curtain-replay-box.show {{
        opacity: 1;
        transform: translate(-50%, -50%) translateY(0);
        pointer-events: auto;
    }}

    .cinema-btn {{
        padding: 12px 24px;
        font-size: 13.5px;
        font-weight: 800;
        color: #261102;
        background: linear-gradient(180deg, #ffe28a 0%, #f5b638 100%);
        border: 1.5px solid #fff3c4;
        border-radius: 999px;
        cursor: pointer;
        box-shadow: 0 10px 26px rgba(0, 0, 0, 0.8);
        transition: transform 0.2s;
    }}

    .cinema-btn:hover {{
        transform: scale(1.04);
    }}

    .cinema-btn.secondary {{
        background: rgba(20, 6, 12, 0.88);
        color: #ffe28a;
        border: 1.5px solid rgba(255, 226, 138, 0.65);
    }}

    .cinema-btn.secondary {{
        background: rgba(20, 6, 12, 0.86);
        color: #ffe28a;
        border: 1.5px solid rgba(255, 226, 138, 0.65);
    }}
</style>
</head>
<body>

<!-- Upgraded Luxury Entry Popup Overlay -->
<div class="entry-overlay" id="entry-overlay">
    <div class="entry-card">
        <div class="entry-ribbon">Specially Crafted for Charita ✨</div>
        <div class="entry-emoji-wrap">🎂</div>
        <h2 class="entry-title">A Birthday Surprise<br>Awaits You</h2>
        <div class="entry-divider"></div>
        <p class="entry-sub">Turn up your sound &amp; tap below to step inside your celebration</p>
        <button class="entry-cta" id="enter-btn">Open Your Surprise 🎁</button>
    </div>
</div>

<!-- Top Bar (Audio Mute/Unmute Only) -->
<div class="top-bar">
    <button class="audio-toggle" id="audio-toggle" title="Mute / Unmute Music">🔊</button>
</div>

<!-- Background Decor -->
<div class="bg-decor" id="bg-decor"></div>

<!-- FX Canvas -->
<canvas id="fx-canvas"></canvas>

<!-- Audio Tracks -->
<audio id="audio-page-1" src="{PAGE_1_AUDIO_URI}" loop preload="auto"></audio>
<audio id="audio-page-2-3" src="{PAGE_2_3_AUDIO_URI}" loop preload="auto"></audio>

<!-- =========================================================
     SCREEN 1: CALM WALK -> VISIT EVERY CANDLE -> START & BLOW
     ========================================================= -->
<div class="screen active" id="screen-1">
    <h1 class="serif-title" id="s1-title">Make a Wish &amp;<br>Blow the Candles</h1>
    <p class="wish-prompt-banner" id="wish-banner">✨ Close your eyes for 3 seconds, make your biggest wish, and blow... ✨</p>

    <div class="celebration-stage" id="celebration-stage">
        <div class="stage-floor-glow"></div>

        <!-- Left Character: Boy (Behind Table) -->
        <div class="char-actor pavan-actor" id="pavan-actor">
            <img id="pavan-img" src="{FIRST_BOY_URI}" alt="" />
        </div>

        <!-- Center Cake & Dessert Stand -->
        <div class="cake-table-unit" id="cake-table-unit">
            <div class="cake-area" id="cake-tap" title="Double-tap cake to blow out candles">
                <div class="candles-row">
                    <div class="candle" id="candle-1">
                        <div class="flame-pivot" id="pivot-1"><div class="flame unlit" id="flame-1"></div></div>
                    </div>
                    <div class="candle" id="candle-2">
                        <div class="flame-pivot" id="pivot-2"><div class="flame unlit" id="flame-2"></div></div>
                    </div>
                    <div class="candle" id="candle-3">
                        <div class="flame-pivot" id="pivot-3"><div class="flame unlit" id="flame-3"></div></div>
                    </div>
                </div>
                <div class="cake-icing"></div>
                <div class="cake-body"></div>
            </div>
            <div class="cake-stand-top"></div>
            <div class="cake-stand-pillar"></div>
            <div class="cake-stand-base"></div>
        </div>

        <!-- Right Character: Girl (Behind Table) -->
        <div class="char-actor charita-actor" id="charita-actor">
            <img id="charita-img" src="{FIRST_GIRL_URI}" alt="" />
        </div>
    </div>

    <div class="controls-slot">
        <button class="btn-rose" id="turn-on-candles-btn" style="display:none;">Turn On Candles 🕯️</button>
        <button class="btn-rose" id="start-blow-btn" style="display:none;">Start &amp; Blow Candles</button>

        <div id="blow-feedback" style="display:none; flex-direction:column; align-items:center;">
            <div class="status-pill" id="status-pill">Blow into your mic or double-tap cake! 🌬️</div>
            <div class="progress-track" id="progress-track">
                <div class="progress-fill" id="progress-fill"></div>
            </div>
        </div>
    </div>
</div>

<!-- =========================================================
     SCREEN 2: UPGRADED POLAROID PHOTO GALLERY & GREETING
     ========================================================= -->
<div class="screen" id="screen-2">
    <div class="s2-badge">Golden Moments ✨</div>
    <div class="polaroid-stage-wrap">
        <div class="polaroid-halo"></div>
        <div class="polaroid-stack" id="polaroid-stack" title="Tap photo for next memory">
            <div class="polaroid-back polaroid-back-1"></div>
            <div class="polaroid-back polaroid-back-2"></div>
            <div class="polaroid-front">
                <img id="charita-photo" src="{PRIMARY_PHOTO_URI}" alt="Charita" />
                <div class="polaroid-footer">
                    <span id="polaroid-hint">Memory 1 ✨</span>
                    <div class="polaroid-dots" id="polaroid-dots"></div>
                </div>
            </div>
        </div>
    </div>
    <p class="italic-caption" id="photo-caption">A wonderful day for a great smile ✨</p>
    <h1 class="hero-name">Happy Birthday<br>Charita!</h1>
    <button class="btn-rose" id="open-wish-btn">Open Your Birthday Wish 💌</button>
    <button class="replay-link" id="replay-btn">Replay Entrance &amp; Blow Candles 🕯️</button>
</div>

<!-- =========================================================
     SCREEN 3: ULTRA-LUXURY 3D ROYAL INVITATION (SEAL FIRST)
     ========================================================= -->
<div class="screen" id="screen-3">
    <div class="invitation-stage" id="invitation-stage">
        <div class="folio-center">
            <div class="parchment-sheet" id="parchment-sheet">
                <svg class="watermark-mandala" viewBox="0 0 100 100">
                    <circle cx="50" cy="50" r="44" fill="none" stroke="#b8892d" stroke-width="1.5" stroke-dasharray="4 3"/>
                    <circle cx="50" cy="50" r="32" fill="none" stroke="#b8892d" stroke-width="1"/>
                    <path d="M50,6 L58,42 L94,50 L58,58 L50,94 L42,58 L6,50 L42,42 Z" fill="none" stroke="#b8892d" stroke-width="1.2"/>
                    <path d="M19,19 L50,38 L81,19 L62,50 L81,81 L50,62 L19,81 L38,50 Z" fill="none" stroke="#b8892d" stroke-width="1"/>
                </svg>

                <svg class="corner-gold corner-tl" viewBox="0 0 60 60">
                    <path d="M4,56 L4,12 Q4,4 12,4 L56,4 M4,32 Q20,32 32,4 M10,48 Q26,26 48,10 M16,16 Q28,16 28,6 M16,16 Q16,28 6,28" fill="none" stroke="#c59b3c" stroke-width="1.9"/>
                    <circle cx="14" cy="14" r="3" fill="#c59b3c"/>
                    <circle cx="24" cy="8" r="1.5" fill="#c59b3c"/>
                    <circle cx="8" cy="24" r="1.5" fill="#c59b3c"/>
                </svg>
                <svg class="corner-gold corner-tr" viewBox="0 0 60 60">
                    <path d="M4,56 L4,12 Q4,4 12,4 L56,4 M4,32 Q20,32 32,4 M10,48 Q26,26 48,10 M16,16 Q28,16 28,6 M16,16 Q16,28 6,28" fill="none" stroke="#c59b3c" stroke-width="1.9"/>
                    <circle cx="14" cy="14" r="3" fill="#c59b3c"/>
                    <circle cx="24" cy="8" r="1.5" fill="#c59b3c"/>
                    <circle cx="8" cy="24" r="1.5" fill="#c59b3c"/>
                </svg>
                <svg class="corner-gold corner-bl" viewBox="0 0 60 60">
                    <path d="M4,56 L4,12 Q4,4 12,4 L56,4 M4,32 Q20,32 32,4 M10,48 Q26,26 48,10 M16,16 Q28,16 28,6 M16,16 Q16,28 6,28" fill="none" stroke="#c59b3c" stroke-width="1.9"/>
                    <circle cx="14" cy="14" r="3" fill="#c59b3c"/>
                    <circle cx="24" cy="8" r="1.5" fill="#c59b3c"/>
                    <circle cx="8" cy="24" r="1.5" fill="#c59b3c"/>
                </svg>
                <svg class="corner-gold corner-br" viewBox="0 0 60 60">
                    <path d="M4,56 L4,12 Q4,4 12,4 L56,4 M4,32 Q20,32 32,4 M10,48 Q26,26 48,10 M16,16 Q28,16 28,6 M16,16 Q16,28 6,28" fill="none" stroke="#c59b3c" stroke-width="1.9"/>
                    <circle cx="14" cy="14" r="3" fill="#c59b3c"/>
                    <circle cx="24" cy="8" r="1.5" fill="#c59b3c"/>
                    <circle cx="8" cy="24" r="1.5" fill="#c59b3c"/>
                </svg>

                <h2 class="wish-heading">Happiest Birthday<br>Charita!</h2>
                <div class="emoji-hero">🤝✨</div>

                <svg class="gold-divider" viewBox="0 0 220 18">
                    <line x1="8" y1="9" x2="86" y2="9" stroke="#c59b3c" stroke-width="1.3"/>
                    <path d="M94,9 Q102,2 110,9 Q102,16 94,9 Z" fill="#c59b3c"/>
                    <path d="M110,9 Q118,2 126,9 Q118,16 110,9 Z" fill="#c59b3c"/>
                    <circle cx="88" cy="9" r="2.2" fill="#c59b3c"/>
                    <circle cx="132" cy="9" r="2.2" fill="#c59b3c"/>
                    <line x1="134" y1="9" x2="212" y2="9" stroke="#c59b3c" stroke-width="1.3"/>
                </svg>

                <div class="wish-body">
                    <p>First of all, Congratulations 🎉</p>
                    <p>Hope you are doing really well ☺️</p>
                    <p>Have a Great day And Wonderful year ahead 🎊</p>
                    <p>Wishing you success &amp; peace in everything!</p>
                    <p>Take care and always keep smiling 🙂</p>
                </div>

                <div class="letter-signoff">— Always cheering for you, Pavan ✨</div>
            </div>
        </div>

        <div class="flap flap-right" id="flap-right">
            <div class="flap-face">
                <div class="damask-panel"></div>
            </div>
            <div class="flap-face flap-back">
                <div class="flap-inner-ornate">
                    <svg viewBox="0 0 120 340" preserveAspectRatio="none">
                        <rect x="8" y="8" width="104" height="324" rx="4" fill="none" stroke="#c59b3c" stroke-width="1.6"/>
                        <rect x="13" y="13" width="94" height="314" rx="2" fill="none" stroke="#c59b3c" stroke-width="0.7" stroke-dasharray="3 2"/>
                        <path d="M8,62 Q60,28 112,62 M8,72 Q60,38 112,72" fill="none" stroke="#c59b3c" stroke-width="1.4"/>
                        <path d="M8,278 Q60,312 112,278 M8,268 Q60,302 112,268" fill="none" stroke="#c59b3c" stroke-width="1.4"/>
                        <circle cx="60" cy="170" r="30" fill="none" stroke="#c59b3c" stroke-width="1.5"/>
                        <circle cx="60" cy="170" r="23" fill="none" stroke="#c59b3c" stroke-width="1" stroke-dasharray="3 2"/>
                        <path d="M60,146 L66,164 L84,170 L66,176 L60,194 L54,176 L36,170 L54,164 Z" fill="#c59b3c" opacity="0.7"/>
                        <circle cx="60" cy="170" r="5" fill="#fdf8ed" stroke="#c59b3c" stroke-width="1.2"/>
                    </svg>
                </div>
            </div>
        </div>

        <div class="flap flap-left" id="flap-left">
            <div class="flap-face">
                <div class="damask-panel"></div>
                <div class="lace-trim"></div>
            </div>
            <div class="flap-face flap-back">
                <div class="flap-inner-ornate">
                    <svg viewBox="0 0 120 340" preserveAspectRatio="none">
                        <rect x="8" y="8" width="104" height="324" rx="4" fill="none" stroke="#c59b3c" stroke-width="1.6"/>
                        <rect x="13" y="13" width="94" height="314" rx="2" fill="none" stroke="#c59b3c" stroke-width="0.7" stroke-dasharray="3 2"/>
                        <path d="M8,62 Q60,28 112,62 M8,72 Q60,38 112,72" fill="none" stroke="#c59b3c" stroke-width="1.4"/>
                        <path d="M8,278 Q60,312 112,278 M8,268 Q60,302 112,268" fill="none" stroke="#c59b3c" stroke-width="1.4"/>
                        <circle cx="60" cy="170" r="30" fill="none" stroke="#c59b3c" stroke-width="1.5"/>
                        <circle cx="60" cy="170" r="23" fill="none" stroke="#c59b3c" stroke-width="1" stroke-dasharray="3 2"/>
                        <path d="M60,146 L66,164 L84,170 L66,176 L60,194 L54,176 L36,170 L54,164 Z" fill="#c59b3c" opacity="0.7"/>
                        <circle cx="60" cy="170" r="5" fill="#fdf8ed" stroke="#c59b3c" stroke-width="1.2"/>
                    </svg>
                </div>
            </div>
        </div>

        <div class="seal-assembly" id="seal-assembly" title="Tap the seal to unlatch">
            <div class="satin-band"></div>
            <svg class="bow-svg" viewBox="0 0 160 125">
                <defs>
                    <linearGradient id="goldSatin" x1="0%" y1="0%" x2="100%" y2="100%">
                        <stop offset="0%" stop-color="#fff2bd"/>
                        <stop offset="45%" stop-color="#d4a33b"/>
                        <stop offset="100%" stop-color="#7c520d"/>
                    </linearGradient>
                    <linearGradient id="goldFold" x1="0%" y1="100%" x2="100%" y2="0%">
                        <stop offset="0%" stop-color="#8f6314"/>
                        <stop offset="50%" stop-color="#f2d580"/>
                        <stop offset="100%" stop-color="#9e7019"/>
                    </linearGradient>
                    <radialGradient id="rubyWax" cx="35%" cy="35%" r="65%">
                        <stop offset="0%" stop-color="#b8294b"/>
                        <stop offset="65%" stop-color="#731129"/>
                        <stop offset="100%" stop-color="#420615"/>
                    </radialGradient>
                </defs>
                <polygon points="70,62 34,118 52,110 62,122 80,68" fill="url(#goldSatin)" stroke="#fff0b8" stroke-width="0.7"/>
                <polygon points="90,62 126,118 108,110 98,122 80,68" fill="url(#goldSatin)" stroke="#fff0b8" stroke-width="0.7"/>
                <path d="M74,56 C32,12 6,36 18,60 C28,78 58,64 74,58 Z" fill="url(#goldFold)" stroke="#fff3c4" stroke-width="0.8"/>
                <path d="M86,56 C128,12 154,36 142,60 C132,78 102,64 86,58 Z" fill="url(#goldFold)" stroke="#fff3c4" stroke-width="0.8"/>
                <path d="M76,56 C44,24 18,40 28,58 C36,72 60,62 76,57 Z" fill="url(#goldSatin)" stroke="#fff5cc" stroke-width="0.9"/>
                <path d="M84,56 C116,24 142,40 132,58 C124,72 100,62 84,57 Z" fill="url(#goldSatin)" stroke="#fff5cc" stroke-width="0.9"/>
                <circle cx="80" cy="58" r="26" fill="url(#goldSatin)" stroke="#fff3c4" stroke-width="1.5"/>
                <circle cx="80" cy="58" r="22" fill="url(#rubyWax)" stroke="#f5d77f" stroke-width="1.8"/>
                <circle cx="80" cy="58" r="17" fill="none" stroke="#f5d77f" stroke-width="0.9" stroke-dasharray="2.5 2"/>
                <text x="80" y="65" text-anchor="middle" font-family="'Cinzel Decorative', Georgia, serif" font-size="18" font-weight="bold" fill="#fce8a6">C</text>
            </svg>
            <div class="tap-seal-hint">Tap Seal to Open ✨</div>
        </div>
    </div>

    <div class="final-actions">
        <button class="btn-pill-sm btn-back" id="back-btn">Back</button>
        <button class="btn-pill-sm btn-finale" id="to-page4-btn" style="display:none;">Balloon Finale 🎈</button>
    </div>
</div>

<!-- =========================================================
     SCREEN 4: POP THE BALLOONS + NEW GOLDEN CONSTELLATION & CROWN
     ========================================================= -->
<div class="screen" id="screen-4">
    <h1 class="serif-title">Pop the Balloons 🎈</h1>
    <p class="wish-prompt-banner" id="p4-banner">Tap each balloon inside the stage to reveal your wish</p>

    <div class="balloon-arena" id="balloon-arena">
        <!-- Corner filigree flourishes -->
        <svg class="arena-corner tl" viewBox="0 0 60 60"><path d="M4,52 L4,12 Q4,4 12,4 L52,4 M10,36 Q22,22 36,10" fill="none" stroke="#c59b3c" stroke-width="2"/><circle cx="14" cy="14" r="2.8" fill="#c59b3c"/></svg>
        <svg class="arena-corner tr" viewBox="0 0 60 60"><path d="M4,52 L4,12 Q4,4 12,4 L52,4 M10,36 Q22,22 36,10" fill="none" stroke="#c59b3c" stroke-width="2"/><circle cx="14" cy="14" r="2.8" fill="#c59b3c"/></svg>
        <svg class="arena-corner bl" viewBox="0 0 60 60"><path d="M4,52 L4,12 Q4,4 12,4 L52,4 M10,36 Q22,22 36,10" fill="none" stroke="#c59b3c" stroke-width="2"/><circle cx="14" cy="14" r="2.8" fill="#c59b3c"/></svg>
        <svg class="arena-corner br" viewBox="0 0 60 60"><path d="M4,52 L4,12 Q4,4 12,4 L52,4 M10,36 Q22,22 36,10" fill="none" stroke="#c59b3c" stroke-width="2"/><circle cx="14" cy="14" r="2.8" fill="#c59b3c"/></svg>

        <!-- Golden Starlight Constellation Ribbon SVG -->
        <svg id="constellation-svg">
            <defs>
                <linearGradient id="goldTrailGrad" x1="0%" y1="0%" x2="100%" y2="0%">
                    <stop offset="0%" stop-color="#f2c14e" stop-opacity="0.25"/>
                    <stop offset="50%" stop-color="#d4942a" stop-opacity="0.95"/>
                    <stop offset="100%" stop-color="#f2c14e" stop-opacity="0.25"/>
                </linearGradient>
            </defs>
            <path id="constellation-path" d="" />
        </svg>

        <!-- Balloons & Word Chips spawn dynamically inside #balloon-layer -->
        <div id="balloon-layer"></div>
    </div>

    <div class="assembled-sentence-box" id="assembled-sentence-box">
        <span class="krishna-accent">🦚</span>
        <div class="assembled-sentence-text" id="assembled-sentence-text">Have the Best Year Ahead, Charita!</div>
        <span class="krishna-accent">🪈</span>
    </div>

    <div class="balloon-progress" id="balloon-progress">0 / 6 Balloons Popped</div>

    <div class="final-actions" id="p4-actions">
        <button class="btn-pill-sm btn-back" id="p4-back-btn">Back to Letter</button>
        <button class="btn-pill-sm btn-premiere" id="to-page5-btn" style="display:none;">Special Show 🎬</button>
        <button class="btn-pill-sm btn-finale" id="p4-replay-btn" style="display:none;">Replay 🔄</button>
    </div>
</div>

<!-- =========================================================
     SCREEN 5: VIP TICKET -> WIDE CINEMA HALL -> CURTAIN & ZOOM
     ========================================================= -->
<div class="screen" id="screen-5">
    <!-- STAGE 1: VIP TICKET COUNTER -->
    <div id="ticket-stage">
        <div class="marquee-badge">Exclusive Birthday Screening</div>
        <div class="ticket-card" id="ticket-card">
            <div class="ticket-main">
                <div class="ticket-sub">VIP Premiere Pass &bull; Admit One</div>
                <div class="ticket-title">CHARITA'S SPECIAL SHOW</div>
                <div style="font-size: 13px; opacity: 0.85;">
                    A starry night celebration crafted just for you.
                </div>
                <div class="ticket-meta">
                    <div>HALL<span>ROYAL 01</span></div>
                    <div>SEAT<span>VIP - A1</span></div>
                    <div>SHOW<span>TONIGHT</span></div>
                </div>
            </div>
            <div class="ticket-stub">
                <div style="font-size: 10px; font-weight: 800; letter-spacing: 1px;">VIP STUB</div>
                <div class="barcode"></div>
                <div style="font-size: 11px; font-weight: 900;">#HBD-2026</div>
            </div>
        </div>
        <button id="collect-btn">Collect Ticket &amp; Enter Hall 🎟️</button>
        <button class="replay-link" id="p5-ticket-back-btn" style="color: #ffd875; margin-top: 14px;">← Back to Balloons</button>
    </div>

    <!-- STAGE 2: 3D CINEMA HALL (IMAGE 1 -> IMAGE 2 -> IMAGE 3) -->
    <div id="cinema-hall">
        <div id="hall-camera">
            <div class="hall-ceiling"></div>

            <div class="spotlights-row">
                <div class="spotlight-beam"></div>
                <div class="spotlight-beam"></div>
                <div class="spotlight-beam"></div>
                <div class="spotlight-beam"></div>
            </div>

            <div class="wall-curtain-left"></div>
            <div class="wall-pillar-left"><div class="sconce-lamp"></div></div>
            <div class="wall-pillar-right"><div class="sconce-lamp"></div></div>
            <div class="wall-curtain-right"></div>

            <div class="stage-screen-box">
                <video id="show-video" playsinline preload="auto"></video>

                <div id="video-fallback-overlay">
                    <div id="video-error-text">Tap below to start Charita's premiere video</div>
                    <button id="manual-play-btn" class="cinema-btn">▶ Play Premiere Video</button>
                </div>

                <div id="countdown-box">
                    <div class="count-ring">
                        <div id="count-number">3</div>
                    </div>
                    <div id="count-label">Feature Presentation</div>
                </div>

                <div id="the-end-screen">
                    <div class="end-sub">Happy Birthday Charita</div>
                    <div class="end-title">The End</div>
                    <div class="end-note">Thank you for watching this special premiere</div>
                </div>

                <div class="stage-valance"></div>
                <div class="curtain-panel curtain-left" id="curtain-left"></div>
                <div class="curtain-panel curtain-right" id="curtain-right"></div>
            </div>

            <div class="auditorium-floor">
                <div class="seat-row row-4">
                    <div class="seat-block">
                        <div class="cinema-seat"></div><div class="cinema-seat"></div><div class="cinema-seat"></div><div class="cinema-seat"></div><div class="cinema-seat"></div>
                    </div>
                    <div class="seat-block">
                        <div class="cinema-seat"></div><div class="cinema-seat"></div><div class="cinema-seat"></div><div class="cinema-seat"></div><div class="cinema-seat"></div>
                    </div>
                </div>
                <div class="seat-row row-3">
                    <div class="seat-block">
                        <div class="cinema-seat"></div><div class="cinema-seat"></div><div class="cinema-seat"></div><div class="cinema-seat"></div><div class="cinema-seat"></div>
                    </div>
                    <div class="seat-block">
                        <div class="cinema-seat"></div><div class="cinema-seat"></div><div class="cinema-seat"></div><div class="cinema-seat"></div><div class="cinema-seat"></div>
                    </div>
                </div>
                <div class="seat-row row-2">
                    <div class="seat-block">
                        <div class="cinema-seat"></div><div class="cinema-seat"></div><div class="cinema-seat"></div><div class="cinema-seat"></div>
                    </div>
                    <div class="seat-block">
                        <div class="cinema-seat"></div><div class="cinema-seat"></div><div class="cinema-seat"></div><div class="cinema-seat"></div>
                    </div>
                </div>
                <div class="seat-row front">
                    <div class="seat-block">
                        <div class="cinema-seat"></div><div class="cinema-seat"></div><div class="cinema-seat"></div><div class="cinema-seat"></div>
                    </div>
                    <div class="seat-block">
                        <div class="cinema-seat"></div><div class="cinema-seat"></div><div class="cinema-seat"></div><div class="cinema-seat"></div>
                    </div>
                </div>
            </div>
        </div>

        <div id="curtain-replay-box">
            <button id="replay-show-btn" class="cinema-btn">Watch Premiere Again</button>
            <button id="p5-back-btn" class="cinema-btn secondary">Back to Pop the Balloons</button>
            <button id="p5-start-btn" class="cinema-btn secondary">Go to Starting</button>
        </div>
    </div>
</div>

<script>
    // =========================================================
    // 1. FLOOD-FILL CUTOUT + WHITE-PATCH & BORDER-SEAM REMOVAL
    // =========================================================
    const LOCAL_MEDIA_PORT = {MEDIA_SERVER_PORT};
    const RAW_BOY_WALK_SEQ = {BOY_WALK_JSON};
    const RAW_GIRL_WALK_SEQ = {GIRL_WALK_JSON};
    const RAW_PAVAN_LIGHT = "{PAVAN_LIGHT_URI}";
    const RAW_PAVAN_STANDING = "{PAVAN_STANDING_URI}";
    const RAW_PAVAN_CLAPPING = "{PAVAN_CLAPPING_URI}";
    const RAW_CHARITA_BLOW = "{CHARITA_BLOW_URI}";
    const RAW_CHARITA_STAND = "{CHARITA_STAND_URI}";

    const cleanBoySeq = [];
    const cleanGirlSeq = [];
    let cleanPavanLightUri = RAW_PAVAN_LIGHT;
    let cleanPavanStandingUri = RAW_PAVAN_STANDING;
    let cleanPavanClappingUri = RAW_PAVAN_CLAPPING;
    let cleanCharitaBlowUri = RAW_CHARITA_BLOW;
    let cleanCharitaStandUri = RAW_CHARITA_STAND;

    let boyFrameIdx = 0;
    let girlFrameIdx = 0;
    let boyWalkingActive = false;
    let girlWalkingActive = false;
    let isBoyClapping = false;
    let isCurrentlyBendingBlow = false;

    const pavanActor = document.getElementById('pavan-actor');
    const pavanImg = document.getElementById('pavan-img');
    const charitaImg = document.getElementById('charita-img');

    function stripBackgroundAndBorder(uri, onDone) {{
        if (!uri) return;
        const img = new Image();
        img.onload = () => {{
            const w = img.naturalWidth;
            const h = img.naturalHeight;
            const c = document.createElement('canvas');
            c.width = w;
            c.height = h;
            const cCtx = c.getContext('2d');
            cCtx.drawImage(img, 0, 0);

            const imgData = cCtx.getImageData(0, 0, w, h);
            const data = imgData.data;

            const isBgCandidate = (pxIdx) => {{
                const r = data[pxIdx];
                const g = data[pxIdx + 1];
                const b = data[pxIdx + 2];
                const a = data[pxIdx + 3];
                if (a < 15) return true;
                const nearWhite = r > 212 && g > 205 && b > 195;
                const nearBlack = r < 18 && g < 18 && b < 18;
                return nearWhite || nearBlack;
            }};

            const visited = new Uint8Array(w * h);
            const queue = [];
            const pushIfBg = (x, y) => {{
                if (x < 0 || x >= w || y < 0 || y >= h) return;
                const pos = y * w + x;
                if (visited[pos]) return;
                if (isBgCandidate(pos * 4)) {{
                    visited[pos] = 1;
                    queue.push(pos);
                }}
            }};

            for (let x = 0; x < w; x++) {{
                pushIfBg(x, 0);
                pushIfBg(x, h - 1);
            }}
            for (let y = 0; y < h; y++) {{
                pushIfBg(0, y);
                pushIfBg(w - 1, y);
            }}

            let head = 0;
            while (head < queue.length) {{
                const pos = queue[head++];
                data[pos * 4 + 3] = 0;
                const x = pos % w;
                const y = (pos - x) / w;
                pushIfBg(x + 1, y);
                pushIfBg(x - 1, y);
                pushIfBg(x, y + 1);
                pushIfBg(x, y - 1);
            }}

            for (let y = 0; y < h; y++) {{
                for (let x = 0; x < w; x++) {{
                    const px = (y * w + x) * 4;
                    if (x <= 5 || x >= w - 6 || y <= 5 || y >= h - 6) {{
                        data[px + 3] = 0;
                        continue;
                    }}
                    if (data[px + 3] > 0 && data[px] > 205 && data[px + 1] > 200 && data[px + 2] > 195) {{
                        const maxCh = Math.max(data[px], data[px + 1], data[px + 2]);
                        const minCh = Math.min(data[px], data[px + 1], data[px + 2]);
                        if (maxCh - minCh < 22) {{
                            data[px + 3] = 0;
                        }}
                    }}
                }}
            }}

            cCtx.putImageData(imgData, 0, 0);
            onDone(c.toDataURL('image/png'));
        }};
        img.src = uri;
    }}

    function syncBoySpriteToState() {{
        if (boyWalkingActive && cleanBoySeq[boyFrameIdx]) {{
            pavanImg.src = cleanBoySeq[boyFrameIdx];
            return;
        }}
        if (activePavanPose === 'light' && cleanPavanLightUri) {{
            pavanImg.src = cleanPavanLightUri;
            return;
        }}
        if (isBoyClapping && cleanPavanClappingUri) {{
            pavanImg.src = cleanPavanClappingUri;
            return;
        }}
        if (cleanPavanStandingUri) {{
            pavanImg.src = cleanPavanStandingUri;
        }} else if (cleanBoySeq[0]) {{
            pavanImg.src = cleanBoySeq[0];
        }}
    }}

    function syncGirlSpriteToState() {{
        if (girlWalkingActive && cleanGirlSeq[girlFrameIdx]) {{
            charitaImg.src = cleanGirlSeq[girlFrameIdx];
            return;
        }}
        if (isCurrentlyBendingBlow && cleanCharitaBlowUri) {{
            charitaImg.src = cleanCharitaBlowUri;
            return;
        }}
        if (cleanCharitaStandUri) {{
            charitaImg.src = cleanCharitaStandUri;
        }} else if (cleanGirlSeq[0]) {{
            charitaImg.src = cleanGirlSeq[0];
        }}
    }}

    RAW_BOY_WALK_SEQ.forEach((uri, idx) => {{
        stripBackgroundAndBorder(uri, (cUri) => {{
            cleanBoySeq[idx] = cUri;
            syncBoySpriteToState();
        }});
    }});

    RAW_GIRL_WALK_SEQ.forEach((uri, idx) => {{
        stripBackgroundAndBorder(uri, (cUri) => {{
            cleanGirlSeq[idx] = cUri;
            syncGirlSpriteToState();
        }});
    }});

    stripBackgroundAndBorder(RAW_PAVAN_LIGHT, (cUri) => {{
        cleanPavanLightUri = cUri;
        syncBoySpriteToState();
    }});

    stripBackgroundAndBorder(RAW_PAVAN_STANDING, (cUri) => {{
        cleanPavanStandingUri = cUri;
        syncBoySpriteToState();
    }});

    stripBackgroundAndBorder(RAW_PAVAN_CLAPPING, (cUri) => {{
        cleanPavanClappingUri = cUri;
        syncBoySpriteToState();
    }});

    stripBackgroundAndBorder(RAW_CHARITA_BLOW, (cUri) => {{
        cleanCharitaBlowUri = cUri;
        syncGirlSpriteToState();
    }});

    stripBackgroundAndBorder(RAW_CHARITA_STAND, (cUri) => {{
        cleanCharitaStandUri = cUri;
        syncGirlSpriteToState();
    }});

    setInterval(() => {{
        if (boyWalkingActive && cleanBoySeq.length > 0) {{
            boyFrameIdx = (boyFrameIdx + 1) % cleanBoySeq.length;
            if (cleanBoySeq[boyFrameIdx]) pavanImg.src = cleanBoySeq[boyFrameIdx];
        }}
        if (girlWalkingActive && cleanGirlSeq.length > 0) {{
            girlFrameIdx = (girlFrameIdx + 1) % cleanGirlSeq.length;
            if (cleanGirlSeq[girlFrameIdx]) charitaImg.src = cleanGirlSeq[girlFrameIdx];
        }}
    }}, 165);

    let activePavanPose = 'walk';

    // =========================================================
    // 2. POPULATE LIVELY BACKGROUND ORBS & TWINKLING SPARKLES
    // =========================================================
    const bgDecor = document.getElementById('bg-decor');
    const orbColors = [
        'rgba(255, 255, 255, 0.55)',
        'rgba(244, 166, 193, 0.35)',
        'rgba(250, 214, 145, 0.40)',
        'rgba(216, 136, 168, 0.28)'
    ];

    for (let i = 0; i < 18; i++) {{
        const orb = document.createElement('div');
        orb.className = 'orb';
        const size = Math.random() * 65 + 24;
        orb.style.width = size + 'px';
        orb.style.height = size + 'px';
        orb.style.left = Math.random() * 100 + 'vw';
        orb.style.background = orbColors[i % orbColors.length];
        orb.style.animationDuration = (Math.random() * 12 + 12) + 's';
        orb.style.animationDelay = (-Math.random() * 18) + 's';
        bgDecor.appendChild(orb);
    }}

    const sparkleIcons = ['✨', '💛', '🌸', '⭐', '🤍'];
    for (let i = 0; i < 16; i++) {{
        const sp = document.createElement('div');
        sp.className = 'sparkle';
        sp.textContent = sparkleIcons[i % sparkleIcons.length];
        sp.style.left = (Math.random() * 92 + 4) + 'vw';
        sp.style.top = (Math.random() * 90 + 5) + 'dvh';
        sp.style.fontSize = (Math.random() * 10 + 12) + 'px';
        sp.style.animationDelay = (Math.random() * 3) + 's';
        bgDecor.appendChild(sp);
    }}

    // =========================================================
    // 3. INTERACTIVE + AUTO-SLIDING POLAROID PHOTO CAROUSEL
    // =========================================================
    const rawPhotoSlides = {PHOTO_SLIDES_JSON};
    const polaroidFrames = rawPhotoSlides.length > 1
        ? rawPhotoSlides.map(s => ({{ uri: s.uri, caption: s.caption, filter: 'none' }}))
        : [
            {{ uri: rawPhotoSlides[0].uri, caption: "A wonderful day for a great smile ✨", filter: "none" }},
            {{ uri: rawPhotoSlides[0].uri, caption: "Wishing you endless happiness ahead 🌟", filter: "contrast(1.04) saturate(1.12) brightness(1.03)" }},
            {{ uri: rawPhotoSlides[0].uri, caption: "Cheers to another amazing year! 🎂", filter: "sepia(0.16) contrast(1.05) brightness(1.02)" }}
        ];

    let currentSlideIdx = 0;
    let slideshowTimer = null;
    const polaroidStack = document.getElementById('polaroid-stack');
    const charitaPhotoEl = document.getElementById('charita-photo');
    const photoCaptionEl = document.getElementById('photo-caption');
    const polaroidDotsEl = document.getElementById('polaroid-dots');
    const polaroidHintEl = document.getElementById('polaroid-hint');

    function showPolaroidSlide(targetIdx) {{
        currentSlideIdx = (targetIdx + polaroidFrames.length) % polaroidFrames.length;
        const frame = polaroidFrames[currentSlideIdx];
        polaroidStack.classList.add('flipping');
        charitaPhotoEl.style.opacity = '0.35';
        setTimeout(() => {{
            charitaPhotoEl.src = frame.uri;
            charitaPhotoEl.style.filter = frame.filter;
            photoCaptionEl.textContent = frame.caption;
            charitaPhotoEl.style.opacity = '1';
            polaroidStack.classList.remove('flipping');
            renderPolaroidDots();
        }}, 160);
    }}

    function renderPolaroidDots() {{
        polaroidDotsEl.innerHTML = '';
        polaroidFrames.forEach((_, idx) => {{
            const d = document.createElement('span');
            d.className = 'polaroid-dot' + (idx === currentSlideIdx ? ' active' : '');
            d.addEventListener('click', (e) => {{
                e.stopPropagation();
                showPolaroidSlide(idx);
                resetSlideshowInterval();
            }});
            polaroidDotsEl.appendChild(d);
        }});
        polaroidHintEl.textContent = `Memory ${{currentSlideIdx + 1}}/${{polaroidFrames.length}} ✨`;
    }}

    function cyclePolaroidPhoto() {{
        showPolaroidSlide(currentSlideIdx + 1);
    }}

    function resetSlideshowInterval() {{
        if (slideshowTimer) clearInterval(slideshowTimer);
        slideshowTimer = setInterval(cyclePolaroidPhoto, 4800);
    }}

    polaroidStack.addEventListener('click', () => {{
        cyclePolaroidPhoto();
        resetSlideshowInterval();
    }});

    function startPhotoSlideshow() {{
        stopPhotoSlideshow();
        currentSlideIdx = 0;
        const firstFrame = polaroidFrames[0];
        charitaPhotoEl.src = firstFrame.uri;
        charitaPhotoEl.style.filter = firstFrame.filter;
        charitaPhotoEl.style.opacity = '1';
        photoCaptionEl.textContent = firstFrame.caption;
        renderPolaroidDots();
        resetSlideshowInterval();
    }}

    function stopPhotoSlideshow() {{
        if (slideshowTimer) {{
            clearInterval(slideshowTimer);
            slideshowTimer = null;
        }}
    }}

    renderPolaroidDots();

    // =========================================================
    // 4. AUDIO CONTROLLER & FOLEY SFX
    // =========================================================
    const entryOverlay = document.getElementById('entry-overlay');
    const enterBtn = document.getElementById('enter-btn');
    const audioPage1 = document.getElementById('audio-page-1');
    const audioPage23 = document.getElementById('audio-page-2-3');
    const audioToggle = document.getElementById('audio-toggle');
    let isMuted = false;
    let sharedAudioCtx = null;

    function ensureAudioCtx() {{
        if (!sharedAudioCtx) {{
            sharedAudioCtx = new (window.AudioContext || window.webkitAudioContext)();
        }}
        if (sharedAudioCtx.state === 'suspended') {{
            sharedAudioCtx.resume().catch(() => {{}});
        }}
    }}

    function playCandleIgniteSfx() {{
        if (isMuted) return;
        try {{
            ensureAudioCtx();
            const now = sharedAudioCtx.currentTime;
            const osc = sharedAudioCtx.createOscillator();
            const gain = sharedAudioCtx.createGain();
            osc.type = 'triangle';
            osc.frequency.setValueAtTime(340, now);
            osc.frequency.exponentialRampToValueAtTime(760, now + 0.14);
            gain.gain.setValueAtTime(0.14, now);
            gain.gain.exponentialRampToValueAtTime(0.001, now + 0.16);
            osc.connect(gain);
            gain.connect(sharedAudioCtx.destination);
            osc.start(now);
            osc.stop(now + 0.17);
        }} catch (e) {{}}
    }}

    function playCandlePopSfx() {{
        if (isMuted) return;
        try {{
            ensureAudioCtx();
            const now = sharedAudioCtx.currentTime;
            const osc = sharedAudioCtx.createOscillator();
            const gain = sharedAudioCtx.createGain();
            osc.type = 'sine';
            osc.frequency.setValueAtTime(220, now);
            osc.frequency.exponentialRampToValueAtTime(55, now + 0.14);
            gain.gain.setValueAtTime(0.22, now);
            gain.gain.exponentialRampToValueAtTime(0.001, now + 0.15);
            osc.connect(gain);
            gain.connect(sharedAudioCtx.destination);
            osc.start(now);
            osc.stop(now + 0.16);
        }} catch (e) {{}}
    }}

    function playBalloonPopSfx(pitchIdx = 0) {{
        if (isMuted) return;
        try {{
            ensureAudioCtx();
            const now = sharedAudioCtx.currentTime;
            const notes = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5];
            const freq = notes[pitchIdx % notes.length];

            const popOsc = sharedAudioCtx.createOscillator();
            const popGain = sharedAudioCtx.createGain();
            popOsc.type = 'sine';
            popOsc.frequency.setValueAtTime(320, now);
            popOsc.frequency.exponentialRampToValueAtTime(65, now + 0.09);
            popGain.gain.setValueAtTime(0.24, now);
            popGain.gain.exponentialRampToValueAtTime(0.001, now + 0.1);
            popOsc.connect(popGain);
            popGain.connect(sharedAudioCtx.destination);
            popOsc.start(now);
            popOsc.stop(now + 0.11);

            const chimeOsc = sharedAudioCtx.createOscillator();
            const chimeGain = sharedAudioCtx.createGain();
            chimeOsc.type = 'triangle';
            chimeOsc.frequency.setValueAtTime(freq, now + 0.04);
            chimeGain.gain.setValueAtTime(0.14, now + 0.04);
            chimeGain.gain.exponentialRampToValueAtTime(0.001, now + 0.36);
            chimeOsc.connect(chimeGain);
            chimeGain.connect(sharedAudioCtx.destination);
            chimeOsc.start(now + 0.04);
            chimeOsc.stop(now + 0.37);
        }} catch (e) {{}}
    }}

    function playSealChimeSfx() {{
        if (isMuted) return;
        try {{
            ensureAudioCtx();
            const notes = [523.25, 659.25, 783.99, 1046.5];
            notes.forEach((freq, idx) => {{
                const now = sharedAudioCtx.currentTime + idx * 0.08;
                const osc = sharedAudioCtx.createOscillator();
                const gain = sharedAudioCtx.createGain();
                osc.type = 'triangle';
                osc.frequency.setValueAtTime(freq, now);
                gain.gain.setValueAtTime(0.12, now);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 0.45);
                osc.connect(gain);
                gain.connect(sharedAudioCtx.destination);
                osc.start(now);
                osc.stop(now + 0.46);
            }});
        }} catch (e) {{}}
    }}

    function playAudioForPage(pageNumber) {{
        audioPage1.muted = isMuted;
        audioPage23.muted = isMuted;
        if (pageNumber === 1) {{
            audioPage23.pause();
            audioPage23.currentTime = 0;
            audioPage1.volume = 0.65;
            audioPage1.play().catch(() => {{}});
        }} else if (pageNumber === 2 || pageNumber === 3 || pageNumber === 4) {{
            audioPage1.pause();
            audioPage1.currentTime = 0;
            audioPage23.volume = 0.75;
            audioPage23.play().catch(() => {{}});
        }} else if (pageNumber === 5) {{
            audioPage1.pause();
            audioPage23.pause();
        }}
    }}

    // =========================================================
    // 5. PAGE 1 CHOREOGRAPHY: CALM WALK -> VISIT EVERY CANDLE -> BLOW
    // =========================================================
    const wishBanner = document.getElementById('wish-banner');
    const charitaActor = document.getElementById('charita-actor');
    const cakeTap = document.getElementById('cake-tap');
    const turnOnCandlesBtn = document.getElementById('turn-on-candles-btn');
    const startBlowBtn = document.getElementById('start-blow-btn');
    const blowFeedback = document.getElementById('blow-feedback');
    const statusPill = document.getElementById('status-pill');
    const progressTrack = document.getElementById('progress-track');
    const progressFill = document.getElementById('progress-fill');

    const flames = [
        document.getElementById('flame-1'),
        document.getElementById('flame-2'),
        document.getElementById('flame-3')
    ];

    let introTimers = [];
    let wishCountdownInterval = null;
    let arrivedAtCake = false;
    let lightingCandles = false;
    let wishReadyToBlow = false;
    let currentActivePage = 1;
    let sealOpenedState = false;

    function clearPage1Timers() {{
        introTimers.forEach(t => clearTimeout(t));
        introTimers = [];
        if (wishCountdownInterval) {{
            clearInterval(wishCountdownInterval);
            wishCountdownInterval = null;
        }}
    }}

    function setBoyStandingPose() {{
        isBoyClapping = false;
        activePavanPose = 'stand';
        pavanActor.classList.remove('reach-c1', 'reach-c2', 'reach-c3', 'clapping');
        pavanActor.classList.add('upright-ready');
        syncBoySpriteToState();
    }}

    function startBoyClappingLoop() {{
        if (candlesBlown && currentActivePage !== 1) return;
        isBoyClapping = true;
        activePavanPose = 'clap';
        pavanActor.classList.remove('reach-c1', 'reach-c2', 'reach-c3');
        pavanActor.classList.add('upright-ready', 'clapping');
        syncBoySpriteToState();
    }}

    function stopBoyClappingLoop() {{
        isBoyClapping = false;
        pavanActor.classList.remove('clapping');
        if (activePavanPose === 'clap') activePavanPose = 'stand';
        syncBoySpriteToState();
    }}

    function setGirlStandingPose() {{
        isCurrentlyBendingBlow = false;
        charitaActor.classList.remove('leaning-blow');
        charitaActor.classList.add('standing-ready');
        syncGirlSpriteToState();
    }}

    function setGirlBendingBlowPose() {{
        isCurrentlyBendingBlow = true;
        charitaActor.classList.remove('standing-ready');
        charitaActor.classList.add('leaning-blow');
        syncGirlSpriteToState();
    }}

    function spawnIgnitionSpark(candleIndex) {{
        const rect = candleEls[candleIndex].getBoundingClientRect();
        const cx = rect.left + rect.width / 2;
        const cy = rect.top - 10;
        const colors = ['#fff3b0', '#ffb703', '#fb8500', '#ffffff'];
        for (let i = 0; i < 16; i++) {{
            const angle = (Math.PI * 2 * i) / 16;
            const spd = Math.random() * 2.5 + 1.2;
            fireworkSparks.push({{
                x: cx,
                y: cy,
                vx: Math.cos(angle) * spd,
                vy: Math.sin(angle) * spd - 0.8,
                size: Math.random() * 2.2 + 1.2,
                life: 0.9,
                decay: 0.032,
                color: colors[i % colors.length]
            }});
        }}
    }}

    function igniteSingleCandle(idx) {{
        flames[idx].classList.remove('unlit', 'out');
        playCandleIgniteSfx();
        spawnIgnitionSpark(idx);
    }}

    function startQuickWishThenShowBlowButton() {{
        let remaining = 3;
        wishBanner.textContent = "✨ Close your eyes for " + remaining + "s, make your biggest wish... ✨";

        wishCountdownInterval = setInterval(() => {{
            remaining -= 1;
            if (remaining > 0) {{
                wishBanner.textContent = "✨ Close your eyes for " + remaining + "s, make your biggest wish... ✨";
            }} else {{
                clearInterval(wishCountdownInterval);
                wishCountdownInterval = null;
                wishBanner.textContent = "✨ Close your eyes for 3 seconds, make your biggest wish, and blow... ✨";
                wishReadyToBlow = true;
                startBlowBtn.style.display = 'inline-block';
            }}
        }}, 400);
    }}

    function handleTurnOnCandlesClick() {{
        if (!arrivedAtCake || lightingCandles || wishReadyToBlow) return;
        lightingCandles = true;
        turnOnCandlesBtn.style.display = 'none';
        activePavanPose = 'light';
        pavanActor.classList.remove('at-cake', 'upright-ready');
        syncBoySpriteToState();

        pavanActor.classList.add('reach-c1');
        introTimers.push(setTimeout(() => {{
            igniteSingleCandle(0);
        }}, 350));

        introTimers.push(setTimeout(() => {{
            pavanActor.classList.remove('reach-c1');
            pavanActor.classList.add('reach-c2');
        }}, 750));
        introTimers.push(setTimeout(() => {{
            igniteSingleCandle(1);
        }}, 1100));

        introTimers.push(setTimeout(() => {{
            pavanActor.classList.remove('reach-c2');
            pavanActor.classList.add('reach-c3');
        }}, 1500));
        introTimers.push(setTimeout(() => {{
            igniteSingleCandle(2);
        }}, 1850));

        introTimers.push(setTimeout(() => {{
            setBoyStandingPose();
            lightingCandles = false;
            startQuickWishThenShowBlowButton();
        }}, 2250));
    }}

    turnOnCandlesBtn.addEventListener('click', handleTurnOnCandlesClick);

    function runPage1StoryIntro() {{
        clearPage1Timers();
        arrivedAtCake = false;
        lightingCandles = false;
        wishReadyToBlow = false;
        isBoyClapping = false;
        isCurrentlyBendingBlow = false;

        pavanActor.style.transition = 'none';
        charitaActor.style.transition = 'none';
        pavanActor.className = 'char-actor pavan-actor';
        charitaActor.className = 'char-actor charita-actor';

        boyWalkingActive = true;
        girlWalkingActive = true;
        boyFrameIdx = 0;
        girlFrameIdx = 0;
        activePavanPose = 'walk';

        syncBoySpriteToState();
        syncGirlSpriteToState();

        flames.forEach(f => {{
            f.classList.remove('out');
            f.classList.add('unlit');
        }});

        wishBanner.textContent = "✨ Close your eyes for 3 seconds, make your biggest wish, and blow... ✨";
        turnOnCandlesBtn.style.display = 'none';
        startBlowBtn.style.display = 'none';
        blowFeedback.style.display = 'none';

        void pavanActor.offsetHeight;
        void charitaActor.offsetHeight;
        pavanActor.style.transition = '';
        charitaActor.style.transition = '';

        introTimers.push(setTimeout(() => {{
            pavanActor.classList.add('at-cake');
            charitaActor.classList.add('at-cake');
        }}, 120));

        introTimers.push(setTimeout(() => {{
            boyWalkingActive = false;
            girlWalkingActive = false;
            setGirlStandingPose();
            setBoyStandingPose();
            arrivedAtCake = true;
            turnOnCandlesBtn.style.display = 'inline-block';
        }}, 3950));
    }}

    function unlockExperienceWithAudio() {{
        ensureAudioCtx();
        entryOverlay.classList.add('hidden');
        playAudioForPage(currentActivePage);
        runPage1StoryIntro();
    }}

    enterBtn.addEventListener('click', unlockExperienceWithAudio);

    audioToggle.addEventListener('click', () => {{
        ensureAudioCtx();
        isMuted = !isMuted;
        audioPage1.muted = isMuted;
        audioPage23.muted = isMuted;
        const showVid = document.getElementById('show-video');
        if (showVid) showVid.muted = isMuted;
        audioToggle.textContent = isMuted ? '🔇' : '🔊';
        if (!isMuted && currentActivePage !== 5) playAudioForPage(currentActivePage);
    }});

    // =========================================================
    // 6. PAGE 4: BALLOONS + NEW GOLDEN CONSTELLATION & ROYAL CROWN
    // =========================================================
    const SENTENCE_WORDS = [
        {{ word: "Have", color: "#f497b6", emoji: "✨" }},
        {{ word: "the", color: "#4ea8a8", emoji: "🦚" }},
        {{ word: "Best", color: "#f7a97c", emoji: "🌟" }},
        {{ word: "Year", color: "#8fd6bd", emoji: "💛" }},
        {{ word: "Ahead,", color: "#f2c14e", emoji: "🪈" }},
        {{ word: "Charita!", color: "#e87b9d", emoji: "🎂" }},
    ];

    const balloonArena = document.getElementById('balloon-arena');
    const balloonLayer = document.getElementById('balloon-layer');
    const constellationSvg = document.getElementById('constellation-svg');
    const constellationPath = document.getElementById('constellation-path');
    const balloonProgressEl = document.getElementById('balloon-progress');
    const p4BannerEl = document.getElementById('p4-banner');
    const assembledSentenceBox = document.getElementById('assembled-sentence-box');
    const toPage4Btn = document.getElementById('to-page4-btn');
    const toPage5Btn = document.getElementById('to-page5-btn');
    const p4ReplayBtn = document.getElementById('p4-replay-btn');

    let balloonNodes = [];
    let poppedBalloonCount = 0;
    let swirlAnimFrame = null;

    function clearBalloonAnimations() {{
        if (swirlAnimFrame) {{
            cancelAnimationFrame(swirlAnimFrame);
            swirlAnimFrame = null;
        }}
    }}

    function getRandomBalloonPositions(count) {{
        const positions = [];
        const minGap = 21;
        let attempts = 0;

        while (positions.length < count && attempts < 450) {{
            attempts += 1;
            const left = Math.round(6 + Math.random() * 72);
            const top = Math.round(6 + Math.random() * 58);

            const tooClose = positions.some((p) => {{
                const dx = p.left - left;
                const dy = (p.top - top) * 1.15;
                return Math.hypot(dx, dy) < minGap;
            }});

            if (!tooClose || attempts > 360) {{
                positions.push({{ left, top }});
            }}
        }}

        return positions;
    }}

    function initBalloonFinale() {{
        clearBalloonAnimations();
        balloonLayer.innerHTML = '';
        balloonNodes = [];
        poppedBalloonCount = 0;

        constellationSvg.classList.remove('visible');
        constellationPath.setAttribute('d', '');
        balloonProgressEl.textContent = `0 / ${{SENTENCE_WORDS.length}} Balloons Popped`;
        p4BannerEl.textContent = "Tap each balloon inside the stage to reveal your wish";
        assembledSentenceBox.classList.remove('shown');
        toPage5Btn.style.display = 'none';
        p4ReplayBtn.style.display = 'none';

        const randomPositions = getRandomBalloonPositions(SENTENCE_WORDS.length);

        SENTENCE_WORDS.forEach((item, idx) => {{
            const pos = randomPositions[idx] || {{ left: 10 + idx * 12, top: 20 }};
            const driftDur = (2.5 + Math.random() * 1.3).toFixed(2);
            const driftDelay = (-Math.random() * 2.5).toFixed(2);

            const bEl = document.createElement('div');
            bEl.className = 'balloon-item';
            bEl.style.left = pos.left + '%';
            bEl.style.top = pos.top + '%';
            bEl.style.animationDuration = driftDur + 's';
            bEl.style.animationDelay = driftDelay + 's';

            const shell = document.createElement('div');
            shell.className = 'balloon-shell';
            shell.style.background = `radial-gradient(circle at 32% 28%, #ffffff 0%, ${{item.color}} 42%, ${{item.color}} 100%)`;
            shell.textContent = item.emoji;

            const cord = document.createElement('div');
            cord.className = 'balloon-cord';

            bEl.appendChild(shell);
            bEl.appendChild(cord);

            const chip = document.createElement('div');
            chip.className = 'word-chip';
            chip.textContent = item.word;
            chip.style.left = (pos.left + 5) + '%';
            chip.style.top = (pos.top + 12) + '%';

            // Add royal crown on the final word ("Charita!")
            if (idx === SENTENCE_WORDS.length - 1) {{
                const crown = document.createElement('span');
                crown.className = 'word-crown';
                crown.textContent = '👑';
                chip.appendChild(crown);
            }}

            bEl.addEventListener('click', () => {{
                if (bEl.classList.contains('popped')) return;
                bEl.classList.add('popped');
                poppedBalloonCount += 1;

                playBalloonPopSfx(idx);
                const rect = bEl.getBoundingClientRect();
                launchFireworkBurst(rect.left + rect.width / 2, rect.top + rect.height / 2);

                chip.classList.add('revealed');
                balloonProgressEl.textContent = `${{poppedBalloonCount}} / ${{SENTENCE_WORDS.length}} Balloons Popped`;

                if (poppedBalloonCount === SENTENCE_WORDS.length) {{
                    setTimeout(runGracefulWordMixing, 500);
                }}
            }});

            balloonLayer.appendChild(bEl);
            balloonLayer.appendChild(chip);
            balloonNodes.push({{ bEl, chip, idx }});
        }});
    }}

    function runGracefulWordMixing() {{
        clearBalloonAnimations();
        p4BannerEl.textContent = "Blending your wish words together...";

        const arenaW = balloonArena.clientWidth || 520;
        const arenaH = balloonArena.clientHeight || 340;
        const mixDurationMs = 2600;
        const startTime = performance.now();

        balloonNodes.forEach(({{ chip }}) => {{
            chip.style.transition = 'none';
        }});

        function stepMix(now) {{
            const elapsed = now - startTime;
            const t = Math.min(1, elapsed / mixDurationMs);
            const smoothWave = Math.sin(t * Math.PI);

            balloonNodes.forEach(({{ chip, idx }}) => {{
                const baseAngle = (Math.PI * 2 * idx) / balloonNodes.length + t * Math.PI * 1.45;
                const radiusX = arenaW * 0.24 * smoothWave;
                const radiusY = arenaH * 0.20 * smoothWave;

                const mx = arenaW * 0.5 + Math.cos(baseAngle) * radiusX;
                const my = arenaH * 0.48 + Math.sin(baseAngle) * radiusY;
                const tilt = Math.sin(baseAngle * 1.5) * 14 * smoothWave;
                const scale = 1 + 0.08 * smoothWave;

                chip.style.left = mx + 'px';
                chip.style.top = my + 'px';
                chip.style.transform = `translate(-50%, -50%) rotate(${{tilt.toFixed(1)}}deg) scale(${{scale.toFixed(3)}})`;
            }});

            if (t < 1) {{
                swirlAnimFrame = requestAnimationFrame(stepMix);
            }} else {{
                settleWordsIntoSentence();
            }}
        }}

        swirlAnimFrame = requestAnimationFrame(stepMix);
    }}

    function settleWordsIntoSentence() {{
        const arenaW = balloonArena.clientWidth || 520;
        const arenaH = balloonArena.clientHeight || 340;
        const isNarrowMobile = window.innerWidth <= 600;
        const settledCoords = [];

        balloonNodes.forEach(({{ chip, idx }}) => {{
            chip.style.transition = 'left 0.9s cubic-bezier(0.22, 0.85, 0.36, 1), top 0.9s cubic-bezier(0.22, 0.85, 0.36, 1), transform 0.7s ease';
            let tx = arenaW / 2;
            let ty = arenaH * 0.50;

            if (isNarrowMobile) {{
                const rowIdx = idx < 3 ? 0 : 1;
                const colIdx = idx % 3;
                const rowCols = 3;
                const colSpacing = Math.min(96, (arenaW - 36) / rowCols);
                const rowStartX = arenaW / 2 - ((rowCols - 1) * colSpacing) / 2;
                tx = rowStartX + colIdx * colSpacing;
                ty = arenaH * (rowIdx === 0 ? 0.40 : 0.62);
            }} else {{
                const spacing = Math.min(104, (arenaW - 60) / Math.max(1, balloonNodes.length));
                const startX = arenaW / 2 - ((balloonNodes.length - 1) * spacing) / 2;
                tx = startX + idx * spacing;
                ty = arenaH * 0.50;
            }}

            chip.style.left = tx + 'px';
            chip.style.top = ty + 'px';
            chip.style.transform = 'translate(-50%, -50%) rotate(0deg) scale(1.02)';
            settledCoords.push({{ x: tx, y: ty }});
        }});

        // Build clean row-by-row arches (no diagonal cross-line on mobile 2-row layout)
        if (settledCoords.length > 1) {{
            let d = '';
            if (isNarrowMobile) {{
                // Row 1: Have -> the -> Best (indices 0, 1, 2)
                d += `M ${{settledCoords[0].x}} ${{settledCoords[0].y}}`;
                for (let i = 1; i < 3; i++) {{
                    const prev = settledCoords[i - 1];
                    const curr = settledCoords[i];
                    const midX = (prev.x + curr.x) / 2;
                    d += ` Q ${{midX}} ${{prev.y - 16}}, ${{curr.x}} ${{curr.y}}`;
                }}
                // Row 2: Year -> Ahead, -> Charita! (indices 3, 4, 5)
                d += ` M ${{settledCoords[3].x}} ${{settledCoords[3].y}}`;
                for (let i = 4; i < settledCoords.length; i++) {{
                    const prev = settledCoords[i - 1];
                    const curr = settledCoords[i];
                    const midX = (prev.x + curr.x) / 2;
                    d += ` Q ${{midX}} ${{prev.y - 16}}, ${{curr.x}} ${{curr.y}}`;
                }}
            }} else {{
                // Single-row gentle wave on laptop/desktop
                d = `M ${{settledCoords[0].x}} ${{settledCoords[0].y}}`;
                for (let i = 1; i < settledCoords.length; i++) {{
                    const prev = settledCoords[i - 1];
                    const curr = settledCoords[i];
                    const midX = (prev.x + curr.x) / 2;
                    const arcY = Math.min(prev.y, curr.y) - 18;
                    d += ` Q ${{midX}} ${{arcY}}, ${{curr.x}} ${{curr.y}}`;
                }}
            }}
            constellationPath.setAttribute('d', d);
        }}

        setTimeout(() => {{
            p4BannerEl.textContent = "🎈 Ready for your Special Show ✨";
            constellationSvg.classList.add('visible');
            const lastNode = balloonNodes[balloonNodes.length - 1];
            if (lastNode) lastNode.chip.classList.add('crowned');
            assembledSentenceBox.classList.add('shown');
            launchRevealCelebration();
            launchConfetti();
            toPage5Btn.style.display = 'inline-block';
            p4ReplayBtn.style.display = 'inline-block';
        }}, 920);
    }}

    // =========================================================
    // 7. UNIFIED FX CANVAS: WIND, FIREWORKS, HEARTS & CONFETTI
    // =========================================================
    const fxCanvas = document.getElementById('fx-canvas');
    const ctx = fxCanvas.getContext('2d');

    function resizeCanvas() {{
        fxCanvas.width = window.innerWidth;
        fxCanvas.height = window.innerHeight;
    }}
    window.addEventListener('resize', resizeCanvas);
    resizeCanvas();

    let windRibbons = [];
    let windSparkles = [];
    let smokePuffs = [];
    let embers = [];
    let confetti = [];
    let fireworkSparks = [];
    let floatingHearts = [];
    let currentWindStrength = 0;

    const candleEls = [
        document.getElementById('candle-1'),
        document.getElementById('candle-2'),
        document.getElementById('candle-3')
    ];

    function getCakeCenter() {{
        const rect = candleEls[1].getBoundingClientRect();
        return {{
            x: rect.left + rect.width / 2,
            y: rect.top
        }};
    }}

    function drawHeartShape(ctx, x, y, size, color, alpha) {{
        ctx.save();
        ctx.globalAlpha = Math.max(0, alpha);
        ctx.translate(x, y);
        ctx.fillStyle = color;
        ctx.beginPath();
        ctx.moveTo(0, size * 0.3);
        ctx.bezierCurveTo(-size * 0.55, -size * 0.25, -size, size * 0.25, 0, size);
        ctx.bezierCurveTo(size, size * 0.25, size * 0.55, -size * 0.25, 0, size * 0.3);
        ctx.fill();
        ctx.restore();
    }}

    function spawnWindGust(strength) {{
        const target = getCakeCenter();
        if (Math.random() < 0.45 + strength * 0.45) {{
            const startY = target.y + (Math.random() * 65 - 32);
            windRibbons.push({{
                x: Math.min(fxCanvas.width - 20, target.x + 150 + Math.random() * 55),
                y: startY,
                len: Math.random() * 85 + 65,
                speed: -((Math.random() * 7 + 9) * (0.7 + strength * 0.6)),
                waveAmp: Math.random() * 7 + 4,
                waveFreq: Math.random() * 0.04 + 0.025,
                phase: Math.random() * Math.PI * 2,
                alpha: Math.min(0.75, 0.3 + strength * 0.45),
                width: Math.random() * 2 + 1.4
            }});
        }}

        for (let i = 0; i < 3; i++) {{
            windSparkles.push({{
                x: target.x + 125 - Math.random() * 40,
                y: target.y + (Math.random() * 60 - 30),
                vx: -((Math.random() * 7 + 8) * (0.8 + strength * 0.5)),
                vy: Math.random() * 2 - 1,
                size: Math.random() * 2.5 + 1.2,
                life: 1.0,
                color: Math.random() > 0.35 ? 'rgba(255, 255, 255, 0.85)' : 'rgba(255, 224, 150, 0.8)'
            }});
        }}

        candleEls.forEach((cEl, idx) => {{
            if (!flames[idx].classList.contains('out') && Math.random() < 0.35) {{
                const r = cEl.getBoundingClientRect();
                embers.push({{
                    x: r.left + r.width / 2,
                    y: r.top - 10,
                    vx: -(Math.random() * 5 + 3),
                    vy: -(Math.random() * 2.5 + 1),
                    size: Math.random() * 2.4 + 1.2,
                    life: 1.0
                }});
            }}
        }});
    }}

    function spawnCandleSmoke(candleIndex) {{
        const rect = candleEls[candleIndex].getBoundingClientRect();
        const originX = rect.left + rect.width / 2;
        const originY = rect.top - 6;

        for (let i = 0; i < 16; i++) {{
            setTimeout(() => {{
                smokePuffs.push({{
                    x: originX + (Math.random() * 6 - 3),
                    y: originY,
                    vx: -(Math.random() * 1.4 + 0.4),
                    vy: -(Math.random() * 1.4 + 0.9),
                    radius: Math.random() * 4 + 3,
                    alpha: 0.52,
                    wobble: Math.random() * Math.PI * 2
                }});
            }}, i * 65);
        }}
    }}

    function launchFireworkBurst(cx, cy) {{
        const palette = ['#ffd166', '#ff758f', '#f4a261', '#fff3b0', '#e0aaff', '#ff9ebb'];
        const count = 44;
        for (let i = 0; i < count; i++) {{
            const angle = (Math.PI * 2 * i) / count + (Math.random() * 0.18 - 0.09);
            const speed = Math.random() * 4.4 + 1.8;
            fireworkSparks.push({{
                x: cx,
                y: cy,
                vx: Math.cos(angle) * speed,
                vy: Math.sin(angle) * speed,
                size: Math.random() * 2.6 + 1.6,
                life: 1.0,
                decay: Math.random() * 0.015 + 0.014,
                color: palette[i % palette.length]
            }});
        }}
    }}

    function launchFloatingHearts(count = 22) {{
        const heartColors = ['#e05780', '#f28482', '#d16b88', '#ffb3c1', '#e6b84c'];
        for (let i = 0; i < count; i++) {{
            setTimeout(() => {{
                floatingHearts.push({{
                    x: fxCanvas.width * (0.14 + Math.random() * 0.72),
                    y: fxCanvas.height * (0.68 + Math.random() * 0.25),
                    vx: Math.random() * 1.2 - 0.6,
                    vy: -(Math.random() * 1.8 + 1.1),
                    wobble: Math.random() * Math.PI * 2,
                    size: Math.random() * 9 + 9,
                    life: 1.0,
                    decay: Math.random() * 0.005 + 0.0045,
                    color: heartColors[i % heartColors.length]
                }});
            }}, i * 110);
        }}
    }}

    function launchRevealCelebration() {{
        const w = fxCanvas.width;
        const h = fxCanvas.height;
        launchFireworkBurst(w * 0.25, h * 0.24);
        setTimeout(() => launchFireworkBurst(w * 0.75, h * 0.22), 260);
        setTimeout(() => launchFireworkBurst(w * 0.5, h * 0.17), 540);
        setTimeout(() => launchFireworkBurst(w * 0.3, h * 0.32), 860);
        setTimeout(() => launchFireworkBurst(w * 0.72, h * 0.3), 1120);
        launchFloatingHearts(26);
    }}

    function launchConfetti() {{
        const colors = ['#c86480', '#e6b84c', '#48a999', '#5c7cfa', '#f06595', '#ff922b'];
        for (let i = 0; i < 150; i++) {{
            confetti.push({{
                x: Math.random() * fxCanvas.width,
                y: Math.random() * fxCanvas.height - fxCanvas.height,
                r: Math.random() * 5 + 3.5,
                speed: Math.random() * 3.5 + 2,
                drift: Math.random() * 2 - 1,
                color: colors[Math.floor(Math.random() * colors.length)]
            }});
        }}
    }}

    const pivots = [
        document.getElementById('pivot-1'),
        document.getElementById('pivot-2'),
        document.getElementById('pivot-3')
    ];

    function renderFxLoop() {{
        ctx.clearRect(0, 0, fxCanvas.width, fxCanvas.height);

        currentWindStrength *= 0.86;
        if (currentWindStrength < 0.01) {{
            currentWindStrength = 0;
            if (arrivedAtCake) {{
                setGirlStandingPose();
            }}
        }}

        pivots.forEach((pivot, i) => {{
            if (!flames[i].classList.contains('out') && !flames[i].classList.contains('unlit')) {{
                const tiltAngle = -(currentWindStrength * (42 + i * 4));
                const stretchY = 1 + currentWindStrength * 0.25;
                pivot.style.transform = `rotate(${{tiltAngle}}deg) skewX(${{tiltAngle * 0.35}}deg) scaleY(${{stretchY}})`;
            }}
        }});

        for (let i = windRibbons.length - 1; i >= 0; i--) {{
            const w = windRibbons[i];
            w.x += w.speed;
            w.alpha -= 0.016;

            ctx.save();
            ctx.beginPath();
            ctx.strokeStyle = `rgba(255, 255, 255, ${{Math.max(0, w.alpha)}})`;
            ctx.lineWidth = w.width;
            ctx.lineCap = 'round';

            const steps = 14;
            for (let s = 0; s <= steps; s++) {{
                const t = s / steps;
                const px = w.x - t * w.len;
                const py = w.y + Math.sin(px * w.waveFreq + w.phase) * w.waveAmp;
                if (s === 0) ctx.moveTo(px, py);
                else ctx.lineTo(px, py);
            }}
            ctx.stroke();
            ctx.restore();

            if (w.alpha <= 0 || w.x < 0) windRibbons.splice(i, 1);
        }}

        for (let i = windSparkles.length - 1; i >= 0; i--) {{
            const sp = windSparkles[i];
            sp.x += sp.vx;
            sp.y += sp.vy + Math.sin(sp.x * 0.04) * 0.8;
            sp.life -= 0.028;

            ctx.save();
            ctx.globalAlpha = Math.max(0, sp.life);
            ctx.fillStyle = sp.color;
            ctx.beginPath();
            ctx.arc(sp.x, sp.y, sp.size, 0, Math.PI * 2);
            ctx.fill();
            ctx.restore();

            if (sp.life <= 0) windSparkles.splice(i, 1);
        }}

        for (let i = embers.length - 1; i >= 0; i--) {{
            const em = embers[i];
            em.x += em.vx;
            em.y += em.vy;
            em.life -= 0.04;

            ctx.save();
            ctx.globalAlpha = Math.max(0, em.life);
            ctx.fillStyle = '#ff9e2c';
            ctx.beginPath();
            ctx.arc(em.x, em.y, em.size, 0, Math.PI * 2);
            ctx.fill();
            ctx.restore();

            if (em.life <= 0) embers.splice(i, 1);
        }}

        for (let i = smokePuffs.length - 1; i >= 0; i--) {{
            const sm = smokePuffs[i];
            sm.wobble += 0.06;
            sm.x += sm.vx + Math.sin(sm.wobble) * 0.7;
            sm.y += sm.vy;
            sm.radius += 0.14;
            sm.alpha -= 0.007;

            ctx.save();
            ctx.fillStyle = `rgba(195, 185, 192, ${{Math.max(0, sm.alpha)}})`;
            ctx.beginPath();
            ctx.arc(sm.x, sm.y, sm.radius, 0, Math.PI * 2);
            ctx.fill();
            ctx.restore();

            if (sm.alpha <= 0) smokePuffs.splice(i, 1);
        }}

        for (let i = confetti.length - 1; i >= 0; i--) {{
            const p = confetti[i];
            p.y += p.speed;
            p.x += p.drift;
            ctx.fillStyle = p.color;
            ctx.beginPath();
            ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
            ctx.fill();
            if (p.y > fxCanvas.height) confetti.splice(i, 1);
        }}

        for (let i = fireworkSparks.length - 1; i >= 0; i--) {{
            const fw = fireworkSparks[i];
            fw.x += fw.vx;
            fw.y += fw.vy;
            fw.vy += 0.045;
            fw.vx *= 0.985;
            fw.life -= fw.decay;

            ctx.save();
            ctx.globalAlpha = Math.max(0, fw.life);
            ctx.fillStyle = fw.color;
            ctx.shadowColor = fw.color;
            ctx.shadowBlur = 8;
            ctx.beginPath();
            ctx.arc(fw.x, fw.y, fw.size, 0, Math.PI * 2);
            ctx.fill();
            ctx.restore();

            if (fw.life <= 0) fireworkSparks.splice(i, 1);
        }}

        for (let i = floatingHearts.length - 1; i >= 0; i--) {{
            const ht = floatingHearts[i];
            ht.wobble += 0.045;
            ht.x += ht.vx + Math.sin(ht.wobble) * 0.65;
            ht.y += ht.vy;
            ht.life -= ht.decay;

            drawHeartShape(ctx, ht.x, ht.y, ht.size, ht.color, ht.life);

            if (ht.life <= 0 || ht.y < -30) floatingHearts.splice(i, 1);
        }}

        requestAnimationFrame(renderFxLoop);
    }}
    requestAnimationFrame(renderFxLoop);

    // =========================================================
    // 8. SCREENS & BLOW + BALLOON + PAGE 5 CINEMA LOGIC
    // =========================================================
    const screen1 = document.getElementById('screen-1');
    const screen2 = document.getElementById('screen-2');
    const screen3 = document.getElementById('screen-3');
    const screen4 = document.getElementById('screen-4');
    const screen5 = document.getElementById('screen-5');

    const openWishBtn = document.getElementById('open-wish-btn');
    const replayBtn = document.getElementById('replay-btn');
    const backBtn = document.getElementById('back-btn');
    const p4BackBtn = document.getElementById('p4-back-btn');

    const flapRight = document.getElementById('flap-right');
    const flapLeft = document.getElementById('flap-left');
    const sealAssembly = document.getElementById('seal-assembly');
    const parchmentSheet = document.getElementById('parchment-sheet');
    let unfoldTimers = [];

    function resetInvitationClosed() {{
        unfoldTimers.forEach(t => clearTimeout(t));
        unfoldTimers = [];
        sealOpenedState = false;
        toPage4Btn.style.display = 'none';

        flapRight.style.transition = 'none';
        flapLeft.style.transition = 'none';
        sealAssembly.style.transition = 'none';

        parchmentSheet.classList.remove('revealed');
        flapRight.classList.remove('open');
        flapLeft.classList.remove('open');
        sealAssembly.classList.remove('unlocked');

        void flapRight.offsetHeight;

        flapRight.style.transition = '';
        flapLeft.style.transition = '';
        sealAssembly.style.transition = '';
    }}

    function unlatchAndOpenInvitation() {{
        if (sealOpenedState) return;
        sealOpenedState = true;
        playSealChimeSfx();
        launchFloatingHearts(14);

        parchmentSheet.classList.add('revealed');
        sealAssembly.classList.add('unlocked');

        unfoldTimers.push(setTimeout(() => {{
            flapRight.classList.add('open');
        }}, 450));

        unfoldTimers.push(setTimeout(() => {{
            flapLeft.classList.add('open');
        }}, 1650));

        unfoldTimers.push(setTimeout(() => {{
            if (currentActivePage === 3 && sealOpenedState) {{
                toPage4Btn.style.display = 'inline-block';
            }}
        }}, 2950));
    }}

    sealAssembly.addEventListener('click', unlatchAndOpenInvitation);

    // ================= PAGE 5 CINEMA PREMIERE LOGIC =================
    const ticketStage = document.getElementById('ticket-stage');
    const ticketCard = document.getElementById('ticket-card');
    const collectBtn = document.getElementById('collect-btn');
    const p5TicketBackBtn = document.getElementById('p5-ticket-back-btn');
    const cinemaHall = document.getElementById('cinema-hall');
    const hallCamera = document.getElementById('hall-camera');
    const curtainLeft = document.getElementById('curtain-left');
    const curtainRight = document.getElementById('curtain-right');
    const countdownBox = document.getElementById('countdown-box');
    const countNumber = document.getElementById('count-number');
    const countLabel = document.getElementById('count-label');
    const theEndScreen = document.getElementById('the-end-screen');
    const curtainReplayBox = document.getElementById('curtain-replay-box');
    const replayShowBtn = document.getElementById('replay-show-btn');
    const p5BackBtn = document.getElementById('p5-back-btn');
    const p5StartBtn = document.getElementById('p5-start-btn');
    const showVideo = document.getElementById('show-video');
    const videoFallbackOverlay = document.getElementById('video-fallback-overlay');
    const videoErrorText = document.getElementById('video-error-text');
    const manualPlayBtn = document.getElementById('manual-play-btn');

    let cinemaTimers = [];
    let cinemaCountdownInterval = null;
    let videoUrlCandidates = [];
    let currentCandidateIdx = 0;

    function clearCinemaTimers() {{
        cinemaTimers.forEach(t => clearTimeout(t));
        cinemaTimers = [];
        if (cinemaCountdownInterval) {{
            clearInterval(cinemaCountdownInterval);
            cinemaCountdownInterval = null;
        }}
    }}

    function openBiPartingCurtains() {{
        curtainLeft.classList.add('open');
        curtainRight.classList.add('open');
    }}

    function closeBiPartingCurtains() {{
        curtainLeft.classList.remove('open');
        curtainRight.classList.remove('open');
    }}

    function buildVideoCandidates() {{
    const isMobile = window.innerWidth <= 768;
    const filename = isMobile ? 'page5_mobile.mp4' : 'page5_laptop.mp4';
    const candidates = [];

    const isLocalhost = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1';
    if (isLocalhost && LOCAL_MEDIA_PORT) {{
        candidates.push(`http://127.0.0.1:${{LOCAL_MEDIA_PORT}}/static/${{filename}}`);
    }}

    // GitHub Pages CDN (serves true video/mp4 with HTTP byte-range streaming)
    candidates.push(`https://pavangoudchinthala.github.io/charita-birthday-premiere/static/${{filename}}`);

    // Streamlit static serving fallback
    try {{
        const pOrigin = window.parent.location.origin;
        if (pOrigin && pOrigin !== 'null') {{
            candidates.push(`${{pOrigin}}/app/static/${{filename}}`);
        }}
    }} catch (e) {{}}
    candidates.push(`/app/static/${{filename}}`);

    return candidates;
    }}

    // Direct GitHub raw stream (works reliably inside Streamlit Cloud iframes)
    candidates.push(`https://raw.githubusercontent.com/pavangoudchinthala/charita-birthday-premiere/main/static/${{filename}}`);

    // Streamlit static serving fallback
    try {{
        const pOrigin = window.parent.location.origin;
        if (pOrigin && pOrigin !== 'null') {{
            candidates.push(`${{pOrigin}}/app/static/${{filename}}`);
        }}
    }} catch (e) {{}}
    candidates.push(`/app/static/${{filename}}`);

    return candidates;
    }}

    function loadNextVideoCandidate() {{
        if (currentCandidateIdx >= videoUrlCandidates.length) {{
            videoErrorText.textContent = "Video could not be decoded. Ensure static/page5_laptop.mp4 is saved in H.264 MP4 format.";
            videoFallbackOverlay.classList.add('show');
            return;
        }}
        const nextUrl = videoUrlCandidates[currentCandidateIdx];
        currentCandidateIdx += 1;
        showVideo.src = nextUrl;
        showVideo.load();
    }}

    showVideo.addEventListener('error', () => {{
        if (currentActivePage === 5) {{
            loadNextVideoCandidate();
        }}
    }});

    function setResponsiveShowVideoSource() {{
        videoUrlCandidates = buildVideoCandidates();
        currentCandidateIdx = 0;
        loadNextVideoCandidate();
    }}

    function attemptPlayPremiereVideo() {{
        videoFallbackOverlay.classList.remove('show');
        showVideo.classList.add('visible');
        showVideo.muted = isMuted;

        const playPromise = showVideo.play();
        if (playPromise !== undefined) {{
            playPromise.catch(() => {{
                showVideo.muted = true;
                showVideo.play().catch(() => {{
                    videoErrorText.textContent = "Tap below to start Charita's premiere video";
                    videoFallbackOverlay.classList.add('show');
                }});
            }});
        }}
    }}

    manualPlayBtn.addEventListener('click', () => {{
        videoFallbackOverlay.classList.remove('show');
        showVideo.muted = isMuted;
        showVideo.play().catch(() => {{}});
    }});

    function resetPage5TicketLobby() {{
        clearCinemaTimers();
        showVideo.pause();
        showVideo.currentTime = 0;
        showVideo.classList.remove('visible');
        videoFallbackOverlay.classList.remove('show');
        theEndScreen.classList.remove('show');
        curtainReplayBox.classList.remove('show');
        countdownBox.classList.remove('show');
        closeBiPartingCurtains();
        hallCamera.classList.remove('zoomed-in');
        cinemaHall.classList.remove('active');
        ticketCard.classList.remove('torn');
        ticketStage.classList.remove('hidden');
        setResponsiveShowVideoSource();
    }}

    function startScreenCountdownAndZoom() {{
        hallCamera.classList.add('zoomed-in');

        const steps = [
            {{ num: '3', text: 'Dimming the Lights...' }},
            {{ num: '2', text: 'Rolling the Projector...' }},
            {{ num: '1', text: 'Enjoy the Show!' }}
        ];

        let idx = 0;
        countdownBox.classList.add('show');
        countNumber.textContent = steps[0].num;
        countLabel.textContent = steps[0].text;

        cinemaCountdownInterval = setInterval(() => {{
            idx++;
            if (idx < steps.length) {{
                countNumber.textContent = steps[idx].num;
                countLabel.textContent = steps[idx].text;
            }} else {{
                clearInterval(cinemaCountdownInterval);
                cinemaCountdownInterval = null;
                countdownBox.classList.remove('show');
                attemptPlayPremiereVideo();
            }}
        }}, 1000);
    }}

    function runPremiereSequence() {{
        clearCinemaTimers();
        theEndScreen.classList.remove('show');
        curtainReplayBox.classList.remove('show');
        countdownBox.classList.remove('show');
        videoFallbackOverlay.classList.remove('show');
        showVideo.classList.remove('visible');
        closeBiPartingCurtains();
        hallCamera.classList.remove('zoomed-in');
        showVideo.pause();
        showVideo.currentTime = 0;

        cinemaTimers.push(setTimeout(() => {{
            openBiPartingCurtains();

            cinemaTimers.push(setTimeout(() => {{
                startScreenCountdownAndZoom();
            }}, 2700));
        }}, 900));
    }}

    collectBtn.addEventListener('click', () => {{
        playSealChimeSfx();
        ticketCard.classList.add('torn');
        setResponsiveShowVideoSource();

        cinemaTimers.push(setTimeout(() => {{
            ticketStage.classList.add('hidden');
            cinemaHall.classList.add('active');
            cinemaTimers.push(setTimeout(runPremiereSequence, 600));
        }}, 450));
    }});

    showVideo.addEventListener('ended', () => {{
        showVideo.classList.remove('visible');
        theEndScreen.classList.add('show');

        cinemaTimers.push(setTimeout(() => {{
            closeBiPartingCurtains();
            hallCamera.classList.remove('zoomed-in');

            cinemaTimers.push(setTimeout(() => {{
                curtainReplayBox.classList.add('show');
            }}, 2800));
        }}, 2400));
    }});

    replayShowBtn.addEventListener('click', () => {{
        runPremiereSequence();
    }});

    p5TicketBackBtn.addEventListener('click', () => showScreen(4));
    p5BackBtn.addEventListener('click', () => showScreen(4));
    p5StartBtn.addEventListener('click', () => resetEntireExperience());

    // ================= CORE PAGE NAVIGATION =================
    let blowProgress = 0;
    let candlesBlown = false;
    let listening = false;
    let activeMicStream = null;
    let gradualBlowTimer = null;

    function stopMicStream() {{
        if (activeMicStream) {{
            try {{
                activeMicStream.getTracks().forEach(track => track.stop());
            }} catch (e) {{}}
            activeMicStream = null;
        }}
    }}

    function showScreen(pageNumber) {{
        currentActivePage = pageNumber;
        if (pageNumber !== 1) {{
            stopBoyClappingLoop();
            if (gradualBlowTimer) {{
                clearInterval(gradualBlowTimer);
                gradualBlowTimer = null;
            }}
        }}
        if (pageNumber !== 4) {{
            clearBalloonAnimations();
        }}
        if (pageNumber !== 5) {{
            clearCinemaTimers();
            showVideo.pause();
        }}
        [screen1, screen2, screen3, screen4, screen5].forEach(s => s.classList.remove('active'));
        if (pageNumber === 1) {{
            stopPhotoSlideshow();
            screen1.classList.add('active');
        }}
        if (pageNumber === 2) {{
            screen2.classList.add('active');
            resetInvitationClosed();
            startPhotoSlideshow();
            launchRevealCelebration();
        }}
        if (pageNumber === 3) {{
            stopPhotoSlideshow();
            resetInvitationClosed();
            screen3.classList.add('active');
        }}
        if (pageNumber === 4) {{
            stopPhotoSlideshow();
            screen4.classList.add('active');
            initBalloonFinale();
        }}
        if (pageNumber === 5) {{
            stopPhotoSlideshow();
            resetPage5TicketLobby();
            screen5.classList.add('active');
        }}

        playAudioForPage(pageNumber);
    }}

    function resetEntireExperience() {{
        stopMicStream();
        stopPhotoSlideshow();
        clearBalloonAnimations();
        clearCinemaTimers();
        showVideo.pause();
        if (gradualBlowTimer) {{
            clearInterval(gradualBlowTimer);
            gradualBlowTimer = null;
        }}
        candlesBlown = false;
        blowProgress = 0;
        listening = false;
        isBoyClapping = false;
        isCurrentlyBendingBlow = false;
        progressFill.style.width = '0%';
        progressTrack.style.display = 'block';
        statusPill.textContent = 'Blow into your mic or double-tap cake! 🌬️';
        pivots.forEach(p => p.style.transform = 'none');
        showScreen(1);
        runPage1StoryIntro();
    }}

    function extinguishSingleCandle(idx) {{
        if (!flames[idx].classList.contains('out')) {{
            flames[idx].classList.add('out');
            playCandlePopSfx();
            spawnCandleSmoke(idx);
        }}
    }}

    function applyWindAndProgress(amount, windIntensity = 0.85) {{
        if (candlesBlown) return;

        startBoyClappingLoop();
        currentWindStrength = Math.min(1, Math.max(currentWindStrength, windIntensity));
        setGirlBendingBlowPose();
        spawnWindGust(currentWindStrength);

        blowProgress = Math.min(100, blowProgress + amount);
        progressFill.style.width = blowProgress + "%";

        if (blowProgress > 10 && blowProgress < 100) {{
            statusPill.textContent = "Keep blowing... 🌬️💨";
            statusPill.classList.add('blowing');
        }}

        if (blowProgress >= 33) extinguishSingleCandle(2);
        if (blowProgress >= 66) extinguishSingleCandle(0);

        if (blowProgress >= 100) {{
            extinguishSingleCandle(1);
            completeCelebration();
        }}
    }}

    function completeCelebration() {{
        if (candlesBlown) return;
        candlesBlown = true;
        listening = false;
        stopMicStream();
        if (gradualBlowTimer) {{
            clearInterval(gradualBlowTimer);
            gradualBlowTimer = null;
        }}

        setGirlStandingPose();
        statusPill.classList.remove('blowing');
        statusPill.textContent = "Many More Happy Returns Of The Day!!! 🎉";
        progressTrack.style.display = "none";

        launchConfetti();

        setTimeout(() => {{
            stopBoyClappingLoop();
            showScreen(2);
        }}, 3500);
    }}

    function beginBlowUiAndClapping() {{
        if (candlesBlown) return;
        ensureAudioCtx();
        playAudioForPage(1);
        startBlowBtn.style.display = 'none';
        blowFeedback.style.display = 'flex';
        statusPill.textContent = "Blow into your mic or double-tap cake! 🌬️";
        startBoyClappingLoop();
    }}

    function triggerGradualCakeBlow() {{
        if (candlesBlown || flames[0].classList.contains('unlit')) return;
        beginBlowUiAndClapping();
        applyWindAndProgress(8, 0.85);

        if (gradualBlowTimer) clearInterval(gradualBlowTimer);
        gradualBlowTimer = setInterval(() => {{
            if (candlesBlown) {{
                clearInterval(gradualBlowTimer);
                gradualBlowTimer = null;
                return;
            }}
            applyWindAndProgress(6, 0.8);
        }}, 420);
    }}

    let lastCakeTapTime = 0;

    function handleCakeDoubleTap(e) {{
        const now = Date.now();
        if (now - lastCakeTapTime < 450) {{
            if (e.cancelable) e.preventDefault();
            lastCakeTapTime = 0;
            triggerGradualCakeBlow();
        }} else {{
            lastCakeTapTime = now;
        }}
    }}

    cakeTap.addEventListener('touchend', handleCakeDoubleTap, {{ passive: false }});
    cakeTap.addEventListener('click', (e) => {{
        // Ignore synthetic mouse click immediately following a touch event
        if (e.sourceCapabilities && e.sourceCapabilities.firesTouchEvents) return;
        handleCakeDoubleTap(e);
    }});

    async function startBlowWithMic() {{
        if (candlesBlown || flames[0].classList.contains('unlit')) return;
        beginBlowUiAndClapping();

        if (listening) return;
        try {{
            const stream = await navigator.mediaDevices.getUserMedia({{
                audio: {{
                    echoCancellation: true,
                    noiseSuppression: true,
                    autoGainControl: false
                }}
            }});
            activeMicStream = stream;
            const micCtx = new (window.AudioContext || window.webkitAudioContext)();
            if (micCtx.state === 'suspended') await micCtx.resume();

            const source = micCtx.createMediaStreamSource(stream);
            const analyser = micCtx.createAnalyser();
            analyser.fftSize = 256;
            analyser.smoothingTimeConstant = 0.6;
            source.connect(analyser);

            const dataArray = new Uint8Array(analyser.frequencyBinCount);
            listening = true;

            let baselineSum = 0;
            let baselineFrames = 0;
            let noiseFloor = 80;
            let sustainedBlowFrames = 0;

            function listenLoop() {{
                if (!listening || candlesBlown) {{
                    try {{ micCtx.close(); }} catch (e) {{}}
                    return;
                }}
                analyser.getByteFrequencyData(dataArray);

                let lowRumbleSum = 0;
                for (let i = 1; i <= 10; i++) lowRumbleSum += dataArray[i];
                const avg = lowRumbleSum / 10;

                if (baselineFrames < 30) {{
                    baselineSum += avg;
                    baselineFrames++;
                    if (baselineFrames === 30) {{
                        noiseFloor = Math.max(65, Math.min(135, (baselineSum / 30) + 12));
                    }}
                }} else {{
                    const delta = avg - noiseFloor;
                    if (avg > 112 && delta > 22) {{
                        sustainedBlowFrames++;
                        if (sustainedBlowFrames >= 7) {{
                            const strength = Math.min(1, delta / 48);
                            applyWindAndProgress(1.4 + strength * 1.4, Math.max(0.45, strength));
                        }}
                    }} else {{
                        sustainedBlowFrames = Math.max(0, sustainedBlowFrames - 2);
                        if (blowProgress > 0 && blowProgress < 100) {{
                            statusPill.classList.remove('blowing');
                        }}
                    }}
                }}
                requestAnimationFrame(listenLoop);
            }}
            listenLoop();
        }} catch (err) {{
            statusPill.textContent = "Double-tap the cake to blow out candles! 🌬️";
        }}
    }}

    startBlowBtn.addEventListener('click', startBlowWithMic);

    openWishBtn.addEventListener('click', () => showScreen(3));
    backBtn.addEventListener('click', () => showScreen(2));
    toPage4Btn.addEventListener('click', () => showScreen(4));
    toPage5Btn.addEventListener('click', () => showScreen(5));
    p4BackBtn.addEventListener('click', () => showScreen(3));
    replayBtn.addEventListener('click', resetEntireExperience);
    p4ReplayBtn.addEventListener('click', resetEntireExperience);
</script>
</body>
</html>
"""

components.html(HTML_APP, height=960, scrolling=False)