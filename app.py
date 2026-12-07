"""
LensCoach: frontend demo (Streamlit)
Run locally:   streamlit run app.py
Everything here works in DEMO MODE (no AI calls, no API key, no cost).
Look for the "BACKEND HOOK" comments to see where a real AI would plug in later.
"""
import io
import math
import re
import time

import cv2
import numpy as np
import streamlit as st
from PIL import Image, ImageDraw, ImageFilter

st.set_page_config(page_title="LensCoach", page_icon="📷", layout="wide")

ORANGE = "#F28A2E"

# ----------------------------------------------------------------------------
# Styles (colors and shapes taken from the LensCoach mockup)
# ----------------------------------------------------------------------------
st.markdown(
    """
<style>
.stApp { background: #FBF6F0; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 1.4rem; max-width: 1180px; }
h1, h2, h3, p, label, span, div { font-family: "Inter", "DM Sans", "Segoe UI", sans-serif; }

/* cards */
div[data-testid="stVerticalBlockBorderWrapper"],
div[class*="st-key-card"] {
  background: #FFFFFF; border: 1px solid #F1E9DF !important; border-radius: 18px !important;
  box-shadow: 0 1px 2px rgba(60,40,10,.04);
}
.hdr { display:flex; align-items:center; gap:10px; font-weight:700; font-size:1.05rem; margin:2px 0 8px 0; color:#1E2A2B; }
.hdr.big { font-size:1.45rem; }
.num { background:#F28A2E; color:#fff; width:24px; height:24px; border-radius:50%;
       display:inline-flex; align-items:center; justify-content:center; font-size:.8rem; font-weight:700; flex:none; }
.brand { display:flex; align-items:center; gap:12px; font-size:1.7rem; font-weight:700; color:#1E2A2B; }
.sub { color:#6E7A7B; font-size:.9rem; margin:-4px 0 10px 0; }

/* uploader looks like the dashed drop zone */
[data-testid="stFileUploaderDropzone"] { border:1.5px dashed #D9D2C7; background:#FFFFFF; border-radius:12px; }
/* buttons */
button[kind="primary"] { border-radius:12px; font-weight:700; padding:.65rem 1rem; }
[data-testid="stDownloadButton"] button { background:#FDEBDB; color:#B4530A; border:1px solid #F7D3B0;
  border-radius:12px; font-weight:700; padding:.65rem 1rem; width:100%; }
[data-testid="stDownloadButton"] button:hover { background:#FBDDBF; color:#8F3F05; border-color:#F2BC8A; }

/* settings table */
table.settings { width:100%; border-collapse:collapse; }
table.settings, table.settings tr, table.settings td { border-left:none !important; border-right:none !important; border-top:none !important; }
table.settings td { padding:10px 6px; border-bottom:1px solid #F0EAE0 !important; font-size:.93rem; vertical-align:top; }
table.settings tr:last-child td { border-bottom:none; }
table.settings td.k { font-weight:700; width:24%; }
table.settings td.v { font-weight:600; width:18%; }
table.settings td.r { color:#5C6869; }

/* rule of thirds */
.thirds { position:relative; width:100%; aspect-ratio:3/2; border:1.5px solid #D9D2C7; border-radius:10px; background:#FCFAF6; }
.thirds b { position:absolute; background:#D9D2C7; }
.thirds .v { top:0; bottom:0; width:1.5px; } .thirds .h { left:0; right:0; height:1.5px; }
.thirds i { position:absolute; width:12px; height:12px; border-radius:50%; background:#F28A2E; border:2px solid #fff;
            box-shadow:0 0 0 1.5px #F28A2E; transform:translate(-50%,-50%); }
ul.tips { margin:0; padding-left:1.1rem; } ul.tips li { margin-bottom:.55rem; color:#2B3839; }
ul.tips li::marker { color:#F28A2E; }

/* before / after labels and recipe chips */
.pill { display:inline-block; padding:3px 12px; border-radius:999px; font-size:.78rem; font-weight:700; }
.pill.before { background:#0E2B2F; color:#fff; } .pill.after { background:#F28A2E; color:#fff; }
.chip { display:inline-block; background:#FDEBDB; color:#B4530A; font-weight:700; border-radius:999px;
        padding:5px 14px; margin:0 8px 8px 0; font-size:.9rem; }
.badge-new { background:#F28A2E; color:#fff; font-size:.65rem; font-weight:700; padding:2px 7px; border-radius:999px; margin-left:6px; }
button[data-baseweb="tab"] { font-weight:700; }
</style>
""",
    unsafe_allow_html=True,
)

# ----------------------------------------------------------------------------
# Helpers: images
# ----------------------------------------------------------------------------
MAX_BYTES = 5 * 1024 * 1024
FILE_ERROR = "We could not read this file. Please upload a JPG or PNG under 5 MB with a clear photo."


def load_image(uploaded):
    """Return an RGB numpy array (max 900 px) or None. Shows the error message from the spec."""
    if uploaded is None:
        return None
    try:
        if uploaded.size > MAX_BYTES:
            raise ValueError("too large")
        img = Image.open(uploaded).convert("RGB")
        img.thumbnail((900, 900))
        return np.array(img)
    except Exception:
        st.error(FILE_ERROR)
        return None


@st.cache_data
def sample_image(kind: str) -> np.ndarray:
    """Built-in sample photos so the demo works without uploads."""
    w, h = 640, 420
    warm = kind == "reference"
    top, bot = ((255, 190, 120), (250, 140, 70)) if warm else ((150, 165, 175), (110, 120, 125))
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / h
        d.line([(0, y), (w, y)], fill=tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3)))
    d.ellipse([w * .62, h * .18, w * .62 + h * .34, h * .18 + h * .34], fill=(255, 235, 170) if warm else (205, 210, 212))
    d.rectangle([0, h * .74, w, h], fill=(70, 60, 40) if warm else (70, 78, 80))
    pc = (30, 22, 18) if warm else (40, 44, 46)
    cx = w * .36
    d.ellipse([cx - h * .08, h * .34, cx + h * .08, h * .5], fill=pc)
    d.rounded_rectangle([cx - h * .14, h * .48, cx + h * .14, h * .86], radius=int(h * .07), fill=pc)
    return np.array(im.filter(ImageFilter.GaussianBlur(.8)))


def to_png_bytes(arr: np.ndarray) -> bytes:
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="PNG")
    return buf.getvalue()


# ----------------------------------------------------------------------------
# Photo editor: color transfer in LAB space (no AI cost)
# BACKEND HOOK: this runs locally. A real version could use a stronger model here.
# ----------------------------------------------------------------------------
def color_transfer(src_rgb, ref_rgb, strength):
    s = cv2.cvtColor(src_rgb, cv2.COLOR_RGB2LAB).astype("float32")
    r = cv2.cvtColor(ref_rgb, cv2.COLOR_RGB2LAB).astype("float32")
    sm, ss = s.reshape(-1, 3).mean(0), s.reshape(-1, 3).std(0) + 1e-6
    rm, rs = r.reshape(-1, 3).mean(0), r.reshape(-1, 3).std(0) + 1e-6
    ratio = np.clip(rs / ss, 0.5, 2.0)
    t = np.clip((s - sm) * ratio + rm, 0, 255)
    out = s * (1 - strength) + t * strength
    out = cv2.cvtColor(out.astype("uint8"), cv2.COLOR_LAB2RGB)
    stats = dict(dL=(rm[0] - sm[0]) / 255 * 100, da=(rm[1] - sm[1]) / 255 * 100, db=(rm[2] - sm[2]) / 255 * 100,
                 contrast=(ratio[0] - 1) * 100, sat=(float(np.clip((rs[1] + rs[2]) / (ss[1] + ss[2]), 0.5, 2.0)) - 1) * 100)
    return out, stats


def edit_recipe(stats, strength):
    """Turn the numbers into a recipe a person can copy into Lightroom or Snapseed."""
    k = strength
    rows = []
    v = stats["dL"] * k
    rows.append(("Brightness", v, "Brings the exposure closer to the reference." if v > 0 else "Darkens the photo to match the reference mood."))
    v = stats["db"] * k
    rows.append(("Temperature", v, "Adds warmth, like golden-hour light." if v > 0 else "Cools the tones for a calmer look."))
    v = stats["da"] * k
    rows.append(("Tint", v, "Shifts slightly toward magenta to match skin tones." if v > 0 else "Shifts slightly toward green to match the reference."))
    v = stats["contrast"] * k
    rows.append(("Contrast", v, "Adds punch between lights and shadows." if v > 0 else "Softens the contrast for a gentler look."))
    v = stats["sat"] * k
    rows.append(("Saturation", v, "Makes colors richer." if v > 0 else "Mutes colors for a calmer palette."))
    return rows


# ----------------------------------------------------------------------------
# Exposure maths for the "What if?" coach (demo engine, no AI)
# ----------------------------------------------------------------------------
APERTURES = [1.4, 1.8, 2.0, 2.8, 4.0, 5.6, 8.0, 11.0]
SHUTTERS = [30, 60, 125, 250, 500, 1000, 2000]   # 1/x seconds, one stop apart
ISOS = [100, 200, 400, 800, 1600, 3200]          # one stop apart


def snap(value, options):
    return min(options, key=lambda o: abs(o - value))


def ev_change(old, new):
    """Stops of light gained (+) or lost (-) when going from old to new settings."""
    return (-2 * math.log2(new["ap"] / old["ap"]) + math.log2(old["sh"] / new["sh"]) + math.log2(new["iso"] / old["iso"]))


def compensate(base, new):
    """Adjust shutter first (down to 1/60 handheld), then ISO, to keep the original exposure."""
    need = round(-ev_change(base, new))
    sh_i, iso_i = SHUTTERS.index(new["sh"]), ISOS.index(new["iso"])
    if need > 0:      # too dark: slower shutter, then higher ISO
        moved = min(need, sh_i - 1) if sh_i > 1 else 0
        sh_i -= moved
        iso_i = min(len(ISOS) - 1, iso_i + (need - moved))
    elif need < 0:    # too bright: faster shutter, then lower ISO
        need = -need
        moved = min(need, len(SHUTTERS) - 1 - sh_i)
        sh_i += moved
        iso_i = max(0, iso_i - (need - moved))
    return dict(new, sh=SHUTTERS[sh_i], iso=ISOS[iso_i])


def fmt(p):
    return f"f/{p['ap']:g} · 1/{p['sh']} s · ISO {p['iso']}"


def parse_settings(text, plan):
    t = text.lower()
    new, found = dict(plan), False
    m = re.search(r"\bf\s*/?\s*(\d+(?:\.\d+)?)\b", t)
    if m:
        new["ap"], found = snap(float(m.group(1)), APERTURES), True
    m = re.search(r"1\s*/\s*(\d{2,4})", t)
    if m:
        new["sh"], found = snap(int(m.group(1)), SHUTTERS), True
    m = re.search(r"\biso\s*(\d{2,4})", t)
    if m:
        new["iso"], found = snap(int(m.group(1)), ISOS), True
    return new, found


# BACKEND HOOK: replace this function with a call to Claude (send the plan as TEXT only,
# never the photos again) to get real answers. The demo version below uses rules.
def coach_reply(text, plan):
    t = text.lower()
    new, found = parse_settings(text, plan)
    if found and new != plan:
        stops = ev_change(plan, new)
        parts = []
        if new["ap"] != plan["ap"]:
            if new["ap"] > plan["ap"]:
                parts.append(f"A smaller opening (f/{new['ap']:g}) keeps more of the background sharp, so your subject separates less.")
            else:
                parts.append(f"A wider opening (f/{new['ap']:g}) blurs the background more and lets in more light.")
        if new["sh"] != plan["sh"]:
            parts.append("A slower shutter lets in more light but risks blur." if new["sh"] < plan["sh"] else "A faster shutter freezes motion and lets in less light.")
        if new["iso"] != plan["iso"]:
            parts.append("A higher ISO brightens the photo but adds noise." if new["iso"] > plan["iso"] else "A lower ISO gives a cleaner image but needs more light.")
        light = f"Net effect: {abs(stops):.1f} stops {'less' if stops < 0 else 'more'} light." if abs(stops) >= 0.3 else "Net effect: about the same exposure."
        fix = compensate(plan, new)
        msg = " ".join(parts) + " " + light
        if fix != new:
            msg += f" To keep your exposure, try {fmt(fix)}."
        return msg, fix
    if "cloud" in t or "overcast" in t or "dark" in t:
        fix = dict(plan, iso=min(ISOS[-1], plan["iso"] * 2), sh=max(60, plan["sh"] // 2) if plan["sh"] > 60 else plan["sh"])
        fix["sh"], fix["iso"] = snap(fix["sh"], SHUTTERS), snap(fix["iso"], ISOS)
        return ("Cloudy light is softer and about 1 to 2 stops dimmer. Set white balance to Cloudy, open a little more light "
                f"with a slower shutter and a higher ISO. Try {fmt(fix)}."), fix
    if "tripod" in t:
        fix = dict(plan, sh=125, iso=100, ap=snap(2.8, APERTURES))
        return (f"With a tripod you can use a slower shutter and keep ISO low for a cleaner image. Try {fmt(fix)}, "
                "as long as your subject stands still."), fix
    if "iso" in t or "noise" in t:
        return "ISO controls how sensitive the sensor is. Low ISO means a cleaner image, high ISO brightens dark scenes but adds grain. Keep it as low as the light allows.", None
    if "why" in t or "reason" in t:
        return (f"Your plan {fmt(plan)} keeps the background soft, freezes small movements and keeps noise low. "
                "Tap any setting in the playground to see what happens when you change it."), None
    if "shutter" in t or "blur" in t:
        return "Shutter speed controls motion. Around 1/500 s freezes a walking subject, and 1/125 s is fine for a still person if you hold the camera firmly.", None
    return ("I can explain what happens when you change aperture, shutter speed or ISO. Try \"What if I use f/4?\", "
            "\"It got cloudy\" or \"I have no tripod\"."), None


# ----------------------------------------------------------------------------
# Plan data and state
# ----------------------------------------------------------------------------
CAMERAS = ["Canon EOS R50 + 50mm f/1.8", "Sony A6400 + 35mm f/1.8", "Nikon Z50 + 50mm f/1.8",
           "Fujifilm X-T30 + 35mm f/2", "iPhone 15 Pro (Pro mode)", "Samsung Galaxy S24 (Pro mode)"]

if "plan" not in st.session_state:
    st.session_state.plan = dict(ap=1.8, sh=500, iso=100, wb="Cloudy", focus="Eye AF")
    st.session_state.base = dict(st.session_state.plan)
    st.session_state.chat = [dict(role="assistant", content="Hi! I know your shot plan. Ask me what happens if you change a setting.", suggestion=None)]
    st.session_state.pg_ap, st.session_state.pg_sh, st.session_state.pg_iso = 1.8, 500, 100


def sync_playground():
    p = st.session_state.plan
    st.session_state.pg_ap, st.session_state.pg_sh, st.session_state.pg_iso = p["ap"], p["sh"], p["iso"]


def reasons(p):
    ap = ("Keeps a shallow depth of field for a soft background." if p["ap"] <= 2.8 else
          "Balances background blur with sharpness on your subject." if p["ap"] <= 5.6 else
          "Keeps most of the scene sharp, front to back.")
    sh = ("Freezes motion and avoids blur." if p["sh"] >= 500 else
          "Fast enough for a still subject when handheld." if p["sh"] >= 125 else
          "Slow: use a tripod or brace the camera.")
    iso = "Maintains high image quality with low noise." if p["iso"] <= 200 else "Raises sensitivity for dim light, with some noise."
    return [("Aperture", f"f/{p['ap']:g}", ap), ("Shutter", f"1/{p['sh']} s", sh), ("ISO", str(p["iso"]), iso),
            ("White balance", p["wb"], "Adds warmth for a natural, cozy look."), ("Focus", p["focus"], "Keeps the subject's eyes sharp.")]


def ask(text):
    st.session_state.chat.append(dict(role="user", content=text, suggestion=None))
    reply, fix = coach_reply(text, st.session_state.plan)
    st.session_state.chat.append(dict(role="assistant", content=reply, suggestion=fix))


def apply_plan(fix):
    st.session_state.plan = dict(st.session_state.plan, **{k: fix[k] for k in ("ap", "sh", "iso")})
    sync_playground()
    st.session_state.chat.append(dict(role="assistant", content=f"Done. Your plan now uses {fmt(st.session_state.plan)}.", suggestion=None))


def ask_from_playground():
    ap, sh, iso = st.session_state.pg_ap, st.session_state.pg_sh, st.session_state.pg_iso
    ask(f"What if I use f/{ap:g}, 1/{sh} s and ISO {iso}?")


# ----------------------------------------------------------------------------
# Header
# ----------------------------------------------------------------------------
def logo_svg():
    blades = "".join(
        f'<line x1="{20 + 5 * math.cos(math.radians(a)):.1f}" y1="{20 + 5 * math.sin(math.radians(a)):.1f}" '
        f'x2="{20 + 14 * math.cos(math.radians(a + 25)):.1f}" y2="{20 + 14 * math.sin(math.radians(a + 25)):.1f}"/>'
        for a in range(0, 360, 60))
    return (f'<svg width="42" height="42" viewBox="0 0 40 40"><circle cx="20" cy="20" r="19.5" fill="{ORANGE}"/>'
            f'<g stroke="#fff" stroke-width="2.4" stroke-linecap="round">{blades}</g><circle cx="20" cy="20" r="14.5" fill="none" stroke="#fff" stroke-width="2"/></svg>')


h1, h2 = st.columns([5, 1.3], vertical_alignment="center")
h1.markdown(f'<div class="brand">{logo_svg()}LensCoach</div>', unsafe_allow_html=True)
demo = h2.toggle("Demo mode", value=True, help="Demo mode needs no AI. It uses example answers.")
if not demo:
    st.info("AI mode is not connected yet. This frontend keeps using demo answers. See the BACKEND HOOK comments in app.py.")

tab_plan, tab_edit, tab_chat = st.tabs(["Shot plan", "Edit my photo ✨", "Ask the coach ✨"])

# ----------------------------------------------------------------------------
# TAB 1: Shot plan (mirrors the mockup)
# ----------------------------------------------------------------------------
with tab_plan:
    left, right = st.columns([1, 1.05], gap="medium")
    with left:
        with st.container(border=True, key="card_inputs"):
            st.markdown('<div class="hdr"><span class="num">1</span>Reference photo</div>', unsafe_allow_html=True)
            c1, c2 = st.columns([1, 2.1], vertical_alignment="center")
            ref_file = c2.file_uploader("Reference photo", type=["jpg", "jpeg", "png"], key="ref_up", label_visibility="collapsed")
            ref_img = load_image(ref_file)
            c1.image(ref_img if ref_img is not None else sample_image("reference"), width="stretch")

            st.markdown('<div class="hdr"><span class="num">2</span>Scene photo</div>', unsafe_allow_html=True)
            c1, c2 = st.columns([1, 2.1], vertical_alignment="center")
            scene_file = c2.file_uploader("Scene photo", type=["jpg", "jpeg", "png"], key="scene_up", label_visibility="collapsed")
            scene_img = load_image(scene_file)
            c1.image(scene_img if scene_img is not None else sample_image("scene"), width="stretch")

            st.markdown('<div class="hdr"><span class="num">3</span>Camera:</div>', unsafe_allow_html=True)
            camera = st.selectbox("Camera", CAMERAS, label_visibility="collapsed")
            st.markdown('<div class="hdr"><span class="num">4</span>Note (optional)</div>', unsafe_allow_html=True)
            note = st.text_area("Note", placeholder="Add any additional details...", label_visibility="collapsed", height=80)

        if st.button("5  Create my shot plan  →", type="primary", width="stretch"):
            with st.spinner("Reading your photos..."):
                time.sleep(0.9)  # BACKEND HOOK: call the AI here with both photos, camera and note
            plan = dict(ap=1.8, sh=500, iso=100, wb="Cloudy", focus="Eye AF")
            n = note.lower()
            if "tripod" in n and "no tripod" not in n:
                plan.update(sh=125, ap=2.8)
            st.session_state.plan, st.session_state.base = plan, dict(plan)
            sync_playground()
            st.toast("Your shot plan is ready")

    plan = st.session_state.plan
    with right:
        with st.container(border=True, key="card_settings"):
            st.markdown('<div class="hdr big"><span class="num">6</span>Camera settings</div>', unsafe_allow_html=True)
            rows = "".join(f'<tr><td class="k">{k}</td><td class="v">{v}</td><td class="r">{r}</td></tr>' for k, v, r in reasons(plan))
            st.markdown(f'<table class="settings">{rows}</table>', unsafe_allow_html=True)
        with st.container(border=True, key="card_tips"):
            st.markdown('<div class="hdr big"><span class="num">7</span>Composition tips</div>', unsafe_allow_html=True)
            t1, t2 = st.columns([1, 1.4], vertical_alignment="center")
            t1.markdown('<div class="thirds"><b class="v" style="left:33.3%"></b><b class="v" style="left:66.6%"></b>'
                        '<b class="h" style="top:33.3%"></b><b class="h" style="top:66.6%"></b>'
                        '<i style="left:33.3%;top:33.3%"></i><i style="left:66.6%;top:33.3%"></i>'
                        '<i style="left:33.3%;top:66.6%"></i><i style="left:66.6%;top:66.6%"></i></div>', unsafe_allow_html=True)
            t2.markdown('<ul class="tips"><li>Place your subject on a rule-of-thirds intersection.</li>'
                        '<li>Leave some negative space in the direction of their gaze.</li>'
                        '<li>Use leading lines to guide the viewer\'s eye.</li></ul>', unsafe_allow_html=True)
        txt = f"LensCoach shot plan\nCamera: {camera}\n\n" + "\n".join(f"{k}: {v} - {r}" for k, v, r in reasons(plan))
        txt += "\n\nComposition: subject on a rule-of-thirds point; leave space where they look; use leading lines."
        st.download_button("8  ⬇  Download plan", txt, file_name="lenscoach_plan.txt", width="stretch")

# ----------------------------------------------------------------------------
# TAB 2: Edit my photo (new feature)
# ----------------------------------------------------------------------------
with tab_edit:
    st.markdown('<div class="hdr big">Edit my photo</div><div class="sub">Upload the photo you took. LensCoach matches it to the look of your reference and gives you the recipe.</div>', unsafe_allow_html=True)
    e_left, e_right = st.columns([1, 2.2], gap="medium")
    with e_left:
        with st.container(border=True, key="card_edit_in"):
            my_file = st.file_uploader("My photo", type=["jpg", "jpeg", "png"], key="mine_up")
            my_img = load_image(my_file)
            strength = st.slider("Style intensity", 0, 100, 70, format="%d%%") / 100
            st.caption("Reference: the photo from the Shot plan tab." if ref_img is not None else "Reference: sample golden-hour photo. Upload yours in the Shot plan tab.")
            if my_img is None:
                st.caption("Showing a sample photo until you upload yours.")
    source = my_img if my_img is not None else sample_image("scene")
    reference = ref_img if ref_img is not None else sample_image("reference")
    reference_r = cv2.resize(reference, (source.shape[1], source.shape[0]))
    edited, stats = color_transfer(source, reference_r, strength)
    with e_right:
        with st.container(border=True, key="card_edit_out"):
            b, a = st.columns(2)
            b.markdown('<span class="pill before">Before</span>', unsafe_allow_html=True)
            b.image(source, width="stretch")
            a.markdown('<span class="pill after">After</span>', unsafe_allow_html=True)
            a.image(edited, width="stretch")
    with st.container(border=True, key="card_recipe"):
        st.markdown('<div class="hdr">Edit recipe <span style="font-weight:400;color:#6E7A7B">(copy it into Lightroom or Snapseed)</span></div>', unsafe_allow_html=True)
        recipe = edit_recipe(stats, strength)
        st.markdown("".join(f'<span class="chip">{n} {v:+.0f}</span>' for n, v, _ in recipe), unsafe_allow_html=True)
        st.markdown('<table class="settings">' + "".join(f'<tr><td class="k">{n}</td><td class="v">{v:+.0f}</td><td class="r">{r}</td></tr>' for n, v, r in recipe) + "</table>", unsafe_allow_html=True)
        st.download_button("⬇  Download edited photo", to_png_bytes(edited), file_name="lenscoach_edit.png", mime="image/png")

# ----------------------------------------------------------------------------
# TAB 3: Ask the coach (new feature)
# ----------------------------------------------------------------------------
with tab_chat:
    c_left, c_right = st.columns([1, 1.6], gap="medium")
    with c_left:
        with st.container(border=True, key="card_playground"):
            st.markdown('<div class="hdr big">What if?</div><div class="sub">Change a setting and the coach explains the effect.</div>', unsafe_allow_html=True)
            st.markdown(f"**Your plan:** {fmt(st.session_state.plan)}")
            st.select_slider("Aperture (f/)", APERTURES, key="pg_ap")
            st.select_slider("Shutter (1/x s)", SHUTTERS, key="pg_sh")
            st.select_slider("ISO", ISOS, key="pg_iso")
            new = dict(ap=st.session_state.pg_ap, sh=st.session_state.pg_sh, iso=st.session_state.pg_iso)
            stops = ev_change(st.session_state.plan, new)
            st.metric("Exposure change", f"{stops:+.1f} stops")
            st.button("Explain this change", type="primary", width="stretch", on_click=ask_from_playground)
    with c_right:
        with st.container(border=True, key="card_chat"):
            st.markdown('<div class="hdr big">Ask the coach</div>', unsafe_allow_html=True)
            labels = ["What if I use f/4?", "Why these settings?", "It got cloudy", "I have no tripod"]
            qa, qb = st.columns(2)
            for i, label in enumerate(labels):
                (qa if i % 2 == 0 else qb).button(label, width="stretch", on_click=ask, args=(label,), key=f"quick_{i}")
            if prompt := st.chat_input("Ask about any setting..."):
                ask(prompt)
            box = st.container(height=420, border=False)
            with box:
                for i, m in enumerate(st.session_state.chat):
                    with st.chat_message(m["role"], avatar="📷" if m["role"] == "assistant" else "🙂"):
                        st.write(m["content"])
                        if m.get("suggestion") and i == len(st.session_state.chat) - 1:
                            st.button(f"Update my plan to {fmt(m['suggestion'])}", key=f"apply_{i}", type="primary", on_click=apply_plan, args=(m["suggestion"],))
