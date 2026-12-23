"""Render the social preview images in public/og/.

Run from the repo root:  python3 design/social/render.py
Needs Python Playwright and a Chromium/Chrome build (set CHROME to its path if it is not found).
"""
import asyncio, base64, os, pathlib
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "public" / "og"

def uri(rel):
    return "data:image/svg+xml;base64," + base64.b64encode((ROOT / rel).read_bytes()).decode()

LOGO = uri("src/assets/logo.svg")

# Same fonts as the site (from node_modules, embedded so the render needs no network).
def font(name, rel):
    data = base64.b64encode((ROOT / "node_modules" / rel).read_bytes()).decode()
    return f"@font-face{{font-family:'{name}';src:url(data:font/woff2;base64,{data}) format('woff2');font-weight:100 900}}"

FONTS = "".join([
    font("Inter", "@fontsource-variable/inter/files/inter-latin-wght-normal.woff2"),
    font("Jakarta", "@fontsource-variable/plus-jakarta-sans/files/plus-jakarta-sans-latin-wght-normal.woff2"),
    font("JBMono", "@fontsource-variable/jetbrains-mono/files/jetbrains-mono-latin-wght-normal.woff2"),
])

IMAGES = {
    "home": dict(
        kicker="", title="Health Data Guides",
        text="Practical guidebooks on health data standards and systems, for people new to the topic.",
        url="healthdataguides.com", art=uri("design/social/pages-art.svg"), art_kind="pages",
        glow1="#2b2f6b", glow2="#3b1d5c"),
    "fhir": dict(
        kicker="Health Data Guides", title="FHIR",
        text="How health data is modelled, exchanged and secured with HL7 FHIR.",
        url="healthdataguides.com/fhir", art=uri("src/assets/guide-fhir.svg"), art_kind="card",
        glow1="#173a7a", glow2="#0d4b5a"),
    "cql": dict(
        kicker="Health Data Guides", title="CQL",
        text="Write clinical logic in Clinical Quality Language, then build the tooling.",
        url="healthdataguides.com/cql", art=uri("src/assets/guide-cql.svg"), art_kind="card",
        glow1="#4a1d7a", glow2="#6b1747"),
    "dhis2": dict(
        kicker="Health Data Guides", title="DHIS2",
        text="Report indicators into national health systems, and get the mapping right.",
        url="healthdataguides.com/dhis2", art=uri("src/assets/guide-dhis2.svg"), art_kind="card",
        glow1="#6b3a0c", glow2="#6e2410"),
    "smart": dict(
        kicker="Health Data Guides", title="WHO SMART Guidelines",
        text="From WHO guideline to working software: DAKs, L3 IGs and engines.",
        url="healthdataguides.com/smart", art=uri("src/assets/guide-smart.svg"), art_kind="card",
        glow1="#0f4d2a", glow2="#06493a"),
    "terminology": dict(
        kicker="Health Data Guides", title="Clinical terminologies",
        text="SNOMED CT, LOINC and ICD in depth: value sets, mapping and terminology servers.",
        url="healthdataguides.com/terminology", art=uri("src/assets/guide-terminology.svg"), art_kind="card",
        glow1="#6b1024", glow2="#5c1414"),
    "analytics": dict(
        kicker="Health Data Guides", title="Analytics and privacy",
        text="Turn health records into trustworthy indicators, and share them without exposing patients.",
        url="healthdataguides.com/analytics", art=uri("src/assets/guide-analytics.svg"), art_kind="card",
        glow1="#2b3a52", glow2="#1f2a3d"),
    "cds-hooks": dict(
        kicker="Health Data Guides", title="CDS Hooks",
        text="Decision support in the clinician's workflow: hooks, cards and the services behind them.",
        url="healthdataguides.com/cds-hooks", art=uri("src/assets/guide-cds-hooks.svg"), art_kind="card",
        glow1="#0f4a46", glow2="#0d3b38"),
    "dicom": dict(
        kicker="Health Data Guides", title="DICOM",
        text="Medical images from file to archive to viewer, then on to reports, FHIR and research.",
        url="healthdataguides.com/dicom", art=uri("src/assets/guide-dicom.svg"), art_kind="card",
        glow1="#5c3a06", glow2="#4a2f08"),
}

def page(d):
    brand = (f'<div class="brand"><img src="{LOGO}" width="52" height="52">{d["kicker"]}</div>'
             if d["kicker"] else f'<div class="brand big"><img src="{LOGO}" width="84" height="84"></div>')
    art = (f'<img class="pages" src="{d["art"]}">' if d["art_kind"] == "pages"
           else f'<img class="card" src="{d["art"]}">')
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{FONTS}
html,body{{margin:0;width:1200px;height:630px;overflow:hidden}}
body{{font-family:Inter,sans-serif;color:#fff;position:relative;
  background:radial-gradient(circle at 85% 15%,{d['glow1']} 0,transparent 55%),
             radial-gradient(circle at 5% 105%,{d['glow2']} 0,transparent 50%),#12131a}}
.left{{position:absolute;left:72px;top:0;bottom:0;width:560px;display:flex;flex-direction:column;justify-content:center}}
.brand{{display:flex;align-items:center;gap:16px;font-family:Jakarta;font-size:24px;font-weight:700;color:#c7cdfa;margin-bottom:34px}}
h1{{font-family:Jakarta;font-weight:800;font-size:74px;line-height:1.04;margin:0 0 24px;letter-spacing:-1.5px}}
p{{font-size:28px;line-height:1.4;color:#c9cbd3;margin:0}}
.url{{position:absolute;left:72px;bottom:50px;font-size:21px;color:#9aa0b4;font-family:JBMono,monospace}}
.pages{{position:absolute;right:20px;top:50%;width:560px;transform:translateY(-50%)}}
.card{{position:absolute;right:-30px;top:50%;width:540px;border-radius:22px;transform:translateY(-50%) rotate(-3deg);box-shadow:0 30px 70px rgba(0,0,0,.55)}}
</style></head><body>
<div class="left">{brand}<h1 style="font-size:{d.get('title_size', 74)}px">{d['title']}</h1><p>{d['text']}</p></div>
<div class="url">{d['url']}</div>{art}</body></html>"""

async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        kw = {"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {}
        b = await p.chromium.launch(args=["--no-sandbox"], **kw)
        pg = await b.new_page(viewport={"width": 1200, "height": 630})
        for name, d in IMAGES.items():
            await pg.set_content(page(d)); await pg.evaluate("document.fonts.ready"); await pg.wait_for_timeout(300)
            await pg.screenshot(path=str(OUT / f"{name}.png"))
            print("wrote", OUT / f"{name}.png")
        await b.close()

asyncio.run(main())
