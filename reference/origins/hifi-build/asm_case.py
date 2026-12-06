#!/usr/bin/env python3
"""Assemble the Origins case-study artifact: embed fonts, logo, all real assets,
and the working app prototype (as a base64 data-URI iframe).
Run: python3 reference/origins/hifi-build/asm_case.py
Output: <scratchpad>/origins-case.html (or ./origins-case.html).

  --site   instead write the portfolio site's copy: site/public/work/origins/index.html
           (links back to /#projects) + app.html beside it, loaded by the iframe as a page
           rather than an inline data: URI."""
from PIL import Image
import base64, io, json, pathlib, re, subprocess, sys

REPO = pathlib.Path(__file__).resolve().parents[3]
org = REPO / "reference/origins"
site = REPO / "site"
build = pathlib.Path(__file__).resolve().parent
cache = REPO / "reference/oxfam/hifi-build/fontcache"
src = (build / "origins-case.src.html").read_text()

SITE_MODE = "--site" in sys.argv
# same lookup as asm_app.py (it writes origins-app.html there): newest scratchpad, else CWD
_scratch = sorted(pathlib.Path("/tmp/claude-0").glob("*/*/scratchpad"))
SCRATCH = _scratch[-1] if _scratch else pathlib.Path(".")
out_dir = SCRATCH

# ---- fonts: site woff2 (Space Grotesk + IBM Plex) + cached Oswald for the type specimen ----
fcss = []
for fam, wt, fn in [("Space Grotesk",400,"space-grotesk-400"),("Space Grotesk",500,"space-grotesk-500"),
                    ("Space Grotesk",700,"space-grotesk-700"),("IBM Plex Sans",400,"ibm-plex-sans-400"),
                    ("IBM Plex Sans",500,"ibm-plex-sans-500"),("IBM Plex Sans",600,"ibm-plex-sans-600"),
                    ("IBM Plex Mono",400,"ibm-plex-mono-400"),("IBM Plex Mono",500,"ibm-plex-mono-500")]:
    b64 = base64.b64encode((site / "public/fonts" / f"{fn}.woff2").read_bytes()).decode()
    fcss.append(f'@font-face{{font-family:"{fam}";font-style:normal;font-weight:{wt};font-display:swap;'
                f'src:url(data:font/woff2;base64,{b64}) format("woff2")}}')
for wt in ("500","600","700"):
    fp = cache / f"oswald-{wt}.woff2"
    if fp.exists():
        b64 = base64.b64encode(fp.read_bytes()).decode()
        fcss.append(f'@font-face{{font-family:"Oswald";font-style:normal;font-weight:{wt};font-display:swap;'
                    f'src:url(data:font/woff2;base64,{b64}) format("woff2")}}')
src = src.replace("/*FONTS*/", "\n".join(fcss))

# ---- images ----
def embed(relpath, maxw, q=82, trim=False):
    im = Image.open(org / relpath)
    if im.mode in ("RGBA", "P", "LA"):
        bg = Image.new("RGB", im.size, (255, 255, 255))
        rgba = im.convert("RGBA")
        bg.paste(rgba, mask=rgba.split()[-1])
        im = bg
    elif im.mode != "RGB":
        im = im.convert("RGB")
    if trim:  # crop the white canvas around the artwork, leaving a small margin
        from PIL import ImageChops
        th = 12 if trim is True else trim  # a number trims harder: ignores light labels, keeps only the dark phone outline
        box = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255))).convert("L").point(lambda v: 255 if v > th else 0).getbbox()
        if box:
            m = 6 if trim is True else 0
            im = im.crop((max(box[0]-m, 0), max(box[1]-m, 0), min(box[2]+m, im.width), min(box[3]+m, im.height)))
    if im.width > maxw:
        im = im.resize((maxw, round(im.height * maxw / im.width)), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, "JPEG", quality=q, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()

M = {
 "hero":      ("assets/origins logos/falls.jpeg", 1500, 80),
 "cluttered": ("screens/Cluterred Home.png", 800, 82),
 "pricing":   ("screens/Contradictory Pricing Deal.PNG", 800, 82),
 "survey_u":  ("flow/User Survey - In-Person.png", 1100, 84),
 "survey_n":  ("flow/Non-User Survey - In-Person.png", 1100, 84),
 "persona1":  ("assets/persona assets/Noelle’s Origins Customer Persona.png", 1100, 84),
 "persona2":  ("assets/persona assets/Origins Customer Persona_ Jared.png", 1100, 84),
 "flow_pain": ("flow/User Flow Analysis - Pain Points.png", 1500, 84),
 "lofi_new":  ("lofi/Low-Fi New Sections .png", 1100, 84),
 "lofi_g1a":  ("lofi/Lo-Fi Guide Page V1a.png", 760, 82),
 "lofi_g2":   ("lofi/Lo-Fi Guide Page V2.png", 760, 82),
 "lofi_shop": ("lofi/Lo-Fi Main Shop Page.png", 760, 82),
 "lofi_scroll":("lofi/Lo-Fi Main Shop Page - Scrolled Down.png", 760, 82),
 "lifestyle": ("assets/Brand Identity/Lifestyle Overview.png", 900, 84),
 "sizetoggle":("hifi/Hi-Fi Full Size Toggle.png", 900, 84),
 "home_v1b":  ("hifi/Hi-Fi Home Page V1b - Bigger Image.png", 760, 82),
 "home_v2":   ("hifi/Hi-Fi Home Page V2.png", 760, 82),
 "acct_v1":   ("hifi/Hi-Fi Account Settings V1.png", 760, 82),
 "acct_v2":   ("hifi/Hi-Fi Account Settings V2.png", 760, 82),
 "tile_v1":   ("lofi/Product Tile V1.png", 680, 86, True),
 "tile_v2":   ("lofi/Product Tile V2.png", 680, 86, True),
 "tile_v3":   ("lofi/Product Tile V3.png", 680, 86, True),
 "tile_v4":   ("lofi/Product Tile V4.png", 680, 86, True),
 "flow_rec":  ("flow/User Flow - Recommended Changes.png", 1500, 84),
 "hifi_over": ("hifi/Hi-Fi Overview.png", 1500, 84),
 "hifi_land": ("hifi/Hi-Fi Landing Page.png", 760, 82, 120),
 "hifi_deals":("hifi/DEALS.png", 760, 82, 120),
 "hifi_prod": ("hifi/Hi-Fi Product Page - Shop - Concentrate.png", 760, 82, 120),
 "hifi_edu":  ("hifi/EDUCATION.png", 760, 82, 120),
 "hifi_acct": ("hifi/Hi-Fi Account Page.png", 760, 82, 120),
}
IMG = {}
for k, (rel, w, q, *trim) in M.items():
    try:
        IMG[k] = embed(rel, w, q, *trim)
    except Exception as e:
        print("WARN", k, rel, e)
if SITE_MODE:  # real image files instead of a 5 MB page of inline data: URIs
    img_dir = site / "public/work/origins/img"
    if img_dir.exists():
        for old in img_dir.glob("*.jpg"):
            old.unlink()
    img_dir.mkdir(parents=True, exist_ok=True)
    for k, uri in list(IMG.items()):
        if uri:
            (img_dir / f"{k}.jpg").write_bytes(base64.b64decode(uri.split(",", 1)[1]))
            IMG[k] = f"/work/origins/img/{k}.jpg"
src = src.replace("/*IMGMAP*/", json.dumps(IMG))

# ---- Skills and Tools rows (shared lists with the Astro case studies) ----
import html as _html
_methods = json.loads((site / "src/data/methods.json").read_text())["origins"]
_rows = "".join(f'<span class="mono">{label}</span><ul aria-label="{label}">'
                + "".join(f"<li>{_html.escape(m)}</li>" for m in items) + "</ul>"
                for label, items in (("Skills", _methods["skills"]), ("Tools", _methods["tools"])) if items)
src = src.replace("<!--METHODS-->", '<div class="case-methods">' + _rows + "</div>")

# ---- logo ----
logo = (site / "public/brand/motz-white.svg").read_text()
logo = re.sub(r'fill="#[0-9A-Fa-f]{6}"', 'fill="currentColor"', logo)
logo = re.sub(r'<svg ', '<svg style="display:block;width:100%;height:100%" ', logo, count=1)
src = src.replace("<!--LOGO-->", logo)

# ---- app prototype: build fresh, then embed as base64 ----
subprocess.run([sys.executable, str(build / "asm_app.py")], check=True, cwd=str(REPO))
app_path = SCRATCH / "origins-app.html"
app_doc = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
           '<meta name="viewport" content="width=device-width, initial-scale=1">'
           '<title>Origins App</title></head><body>' + app_path.read_text() + '</body></html>')
if SITE_MODE:
    src = src.replace("/*PROTODOC*/", "").replace("%%APPSRC%%", "/work/origins/app.html")
    src = src.replace("%%WORK_HREF%%", "/#projects").replace("%%NEXT_HREF%%", "/work/premier")
    src = src.replace("%%HOME_HREF%%", "/").replace("%%OXFAM_HREF%%", "/work/oxfam").replace("%%PREMIER_HREF%%", "/work/premier")
    src = src.replace("%%ABOUT_HREF%%", "/#about").replace("%%RESUME_HREF%%", "/resume").replace("%%CONTACT_HREF%%", "/#contact")
else:
    src = src.replace("/*PROTODOC*/", base64.b64encode(app_doc.encode()).decode())
    src = src.replace("%%APPSRC%%", "").replace("%%WORK_HREF%%", "#").replace("%%NEXT_HREF%%", "#")
    src = src.replace("%%HOME_HREF%%", "#top").replace("%%OXFAM_HREF%%", "#").replace("%%PREMIER_HREF%%", "#")
    src = src.replace("%%ABOUT_HREF%%", "#").replace("%%RESUME_HREF%%", "#").replace("%%CONTACT_HREF%%", "#")

# ---- encode: entities outside script/style, \u-escapes inside script ----
def esc_script(block):
    return ''.join(c if ord(c) < 128 else '\\u%04X' % ord(c) for c in block)
segs = re.split(r'(<script[\s\S]*?</script>|<style[\s\S]*?</style>)', src)
src = ''.join(esc_script(x) if x[:7] == '<script'
              else (x if x[:6] == '<style'
                    else x.encode('ascii', 'xmlcharrefreplace').decode()) for x in segs)

if SITE_MODE:
    dest = site / "public/work/origins"; dest.mkdir(parents=True, exist_ok=True)
    out = dest / "index.html"
    out_s = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
             '<meta name="viewport" content="width=device-width, initial-scale=1">'
             '<title>Origins App Redesign &mdash; Jack Motzkin</title>'
             '<link rel="icon" href="/favicon.svg" type="image/svg+xml"></head><body>' + src + '</body></html>')
    out.write_text(out_s)
    (dest / "app.html").write_text(app_doc)
    print(f"wrote {dest / 'app.html'} ({len(app_doc)//1024} KB)")
else:
    out = out_dir / "origins-case.html"
    out.write_text(out_s := src)
print(f"wrote {out} ({len(out_s)//1024} KB); imgs={len(IMG)}; "
      f"markers left={out_s.count('/*IMGMAP*/')+out_s.count('/*FONTS*/')+out_s.count('<!--LOGO-->')+out_s.count('/*PROTODOC*/')+out_s.count('%%')}")
