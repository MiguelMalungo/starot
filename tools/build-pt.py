#!/usr/bin/env python3
"""Build pt/index.html, the static Portuguese twin of index.html (GitHub Pages cannot vary by ?lang=).
Run after every change to index.html:  python3 tools/build-pt.py"""
import pathlib, re, sys
root = pathlib.Path(__file__).resolve().parent.parent
s = (root / "index.html").read_text()
TITLE = "STAROT · Tarot, Mapa Astral, Numerologia e Flash de Tatuagem Grátis"
DESC = ("Tarot, mapa astral, numerologia e signo maia grátis. Transforme a sua leitura em nove desenhos "
        "de flash de tatuagem prontos a imprimir (SVG, PNG).")
def sub(pat, rep):
    global s
    s, n = re.subn(pat, lambda m: rep, s, count=1)
    if n != 1: sys.exit(f"build-pt: pattern not found: {pat}")
sub(r'<html lang="en">', '<html lang="pt-BR">')
sub(r'<head>\n', '<head>\n<base href="/">\n')
sub(r'<title>.*?</title>', f'<title>{TITLE}</title>')
sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{DESC}">')
sub(r'<link rel="canonical" href="[^"]*">', '<link rel="canonical" href="https://starot.one/pt/">')
sub(r'<meta property="og:locale" content="en_US">\n<meta property="og:locale:alternate" content="pt_BR">',
    '<meta property="og:locale" content="pt_BR">\n<meta property="og:locale:alternate" content="en_US">')
sub(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{TITLE}">')
sub(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{DESC}">')
sub(r'<meta property="og:url" content="[^"]*">', '<meta property="og:url" content="https://starot.one/pt/">')
sub(r'<meta name="twitter:title" content="[^"]*">', '<meta name="twitter:title" content="STAROT · Tarot, mapa astral e flash de tatuagem grátis">')
sub(r'<meta name="twitter:description" content="[^"]*">', '<meta name="twitter:description" content="A sua leitura, desenhada em pó de estrelas, transformada em nove desenhos de flash de tatuagem.">')
# the intro/FAQ in Portuguese in the served HTML, so crawlers see it without JS
# parse the UI_PT dictionary (the runtime i18n table) out of index.html
m_ui = re.search(r"const UI_PT=\{(.*?)\n?\};", s, flags=re.S)
if not m_ui: sys.exit("build-pt: UI_PT not found")
UI = {}
for k, v in re.findall(r"'([^']+)':'([^']*)'", m_ui.group(1)):
    if k in UI: sys.exit(f"build-pt: duplicate UI_PT key {k}")
    UI[k] = v
if len(UI) != 125: sys.exit(f"build-pt: expected 125 UI_PT keys, parsed {len(UI)}")
if re.sub(r"'[^']+':'[^']*'|[\s,]", "", m_ui.group(1)): sys.exit("build-pt: UI_PT has unparsed content")
pt = {k: v for k, v in UI.items() if k.startswith("about.")}

# bake every data-t element's inner HTML (source-text edit; nothing else is touched)
def bake_t(m):
    tag, key = m.group(2), m.group(3)
    if key not in UI: sys.exit(f"build-pt: data-t key {key!r} missing from UI_PT")
    if re.search(r"<%s[\s>/]" % tag, m.group(4), flags=re.I): sys.exit(f"build-pt: nested <{tag}> in data-t {key!r}")
    return m.group(1) + UI[key] + m.group(5)
s, n_t = re.subn(r'(<([a-zA-Z][a-zA-Z0-9]*)(?:\s[^<>]*?)?\sdata-t="([^"]*)"[^<>]*>)(.*?)(</\2>)',
                 bake_t, s, flags=re.S)
if n_t != 125: sys.exit(f"build-pt: expected 125 data-t elements, replaced {n_t}")
# data-tp -> placeholder, data-ta -> alt
def bake_attr(dattr, attr):
    global s
    def f(m):
        tagtxt, key = m.group(0), m.group(1)
        if key not in UI: sys.exit(f"build-pt: {dattr} key {key!r} missing from UI_PT")
        val = UI[key].replace("&", "&amp;").replace('"', "&quot;")
        tagtxt, n = re.subn(r'(\s%s=)"[^"]*"' % attr, lambda mm: mm.group(1) + '"' + val + '"', tagtxt, count=1)
        if n != 1: sys.exit(f"build-pt: no {attr}= to replace on {dattr}={key!r}")
        return tagtxt
    s, n = re.subn(r'<[a-zA-Z][^<>]*?\s%s="([^"]*)"[^<>]*>' % dattr, f, s)
    return n
n_tp, n_ta = bake_attr("data-tp", "placeholder"), bake_attr("data-ta", "alt")
if n_tp != 3 or n_ta != 2: sys.exit(f"build-pt: unexpected data-tp/data-ta counts {n_tp}/{n_ta}")
# PT alt text for the social preview image (new translation of the EN alt)
IMG_ALT = "Mapa astral STAROT e folha de flash de tatuagem"
sub(r'<meta property="og:image:alt" content="[^"]*">', f'<meta property="og:image:alt" content="{IMG_ALT}">')
sub(r'<meta name="twitter:image:alt" content="[^"]*">', f'<meta name="twitter:image:alt" content="{IMG_ALT}">')
import json
qs = sorted(int(k[7:]) for k in pt if re.fullmatch(r"about\.q\d+", k))
faq_pt = json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": "pt-BR", "mainEntity": [
    {"@type": "Question", "name": pt[f"about.q{i}"], "acceptedAnswer": {"@type": "Answer", "text": pt[f"about.a{i}"]}} for i in qs]},
    ensure_ascii=False)
s, n = re.subn(r'(<script type="application/ld\+json" id="faqLd">\n).*?(\n</script>)', lambda m: m.group(1) + faq_pt + m.group(2), s, count=1, flags=re.S)
if n != 1: sys.exit("build-pt: faqLd not found")

if UI["menu.h1"] != 'Escolha o seu<br><em>instrumento.</em>': sys.exit("build-pt: menu.h1 changed in UI_PT")
# PT-specific WebApplication JSON-LD
webapp_pt = {
  "@context": "https://schema.org",
  "@type": "WebApplication",
  "name": "STAROT",
  "url": "https://starot.one/pt/",
  "applicationCategory": "LifestyleApplication",
  "operatingSystem": "Any (web browser)",
  "inLanguage": "pt-BR",
  "description": (
    "Tarot, mapa astral, numerologia e signo maia grátis, mais um gerador de flash de tatuagem "
    "com folhas prontas a imprimir (SVG/PNG/ZIP). O STAROT em starot.one é um app web gratuito e "
    "independente de Miguel Ferraz Guedes e não tem afiliação com o app de astrologia Starot AI "
    "(starot.ai / NOONWAKE)."
  ),
  "image": "https://starot.one/og.jpg",
  "screenshot": "https://starot.one/og.jpg",
  "dateModified": "2026-12-17",
  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
  "author": {
    "@type": "Person",
    "name": "Miguel Ferraz Guedes",
    "url": "https://miguelfguedes.pt",
    "sameAs": [
      "https://www.instagram.com/1gato100futuro/",
      "https://www.tiktok.com/@1gato100vidas",
      "https://linktr.ee/miguelfguedes",
    ],
  },
}
# pull sameAs from the EN block we are replacing, so handles stay in sync
m_wa = re.search(r'<script type="application/ld\+json">\n(\{"@context":"https://schema\.org","@type":"WebApplication".*?)\n</script>', s, flags=re.S)
if not m_wa: sys.exit("build-pt: WebApplication not found for sameAs sync")
en_wa = json.loads(m_wa.group(1))
webapp_pt["author"]["sameAs"] = en_wa["author"]["sameAs"]
webapp_pt["author"]["url"] = en_wa["author"]["url"]
# multi-line layout similar to EN
desc_json = json.dumps(webapp_pt["description"], ensure_ascii=False)
same_json = json.dumps(webapp_pt["author"]["sameAs"], ensure_ascii=False, separators=(",", ":"))
url_json = json.dumps(webapp_pt["author"]["url"], ensure_ascii=False)
webapp_pt_block = (
  '<script type="application/ld+json">\n'
  '{"@context":"https://schema.org","@type":"WebApplication","name":"STAROT","url":"https://starot.one/pt/",\n'
  '"applicationCategory":"LifestyleApplication","operatingSystem":"Any (web browser)","inLanguage":"pt-BR",\n'
  f'"description":{desc_json},\n'
  '"image":"https://starot.one/og.jpg",\n'
  '"screenshot":"https://starot.one/og.jpg",\n'
  '"dateModified":"2026-12-17",\n'
  '"offers":{"@type":"Offer","price":"0","priceCurrency":"EUR"},\n'
  f'"author":{{"@type":"Person","name":"Miguel Ferraz Guedes","url":{url_json},\n'
  f'"sameAs":{same_json}' + '}}\n'
  '</script>'
)
s, n = re.subn(
    r'<script type="application/ld\+json">\n\{"@context":"https://schema\.org","@type":"WebApplication".*?\n</script>',
    webapp_pt_block,
    s, count=1, flags=re.S)
if n != 1: sys.exit("build-pt: WebApplication replace failed")

sub(r'<script>\n', "<script>window.FORCE_LANG='pt'</script>\n<script>\n")
# static footer terms link -> PT terms page (source-text edit on the generated file only; index.html is untouched)
TERMS_OLD = '<a class="terms-link" id="termsLink" href="/terms.html" data-t="legal.terms" hidden>'
TERMS_NEW = '<a class="terms-link" id="termsLink" href="/termos.html" data-t="legal.terms" hidden>'
if s.count(TERMS_OLD) != 1: sys.exit(f"build-pt: #termsLink footer anchor found {s.count(TERMS_OLD)} times, expected exactly 1")
s = s.replace(TERMS_OLD, TERMS_NEW, 1)
# static English labels/aria-labels that carry no data-t -> PT (exact source-text edits; each must match exactly once)
def exact_once(old, new):
    global s
    if s.count(old) != 1: sys.exit(f"build-pt: expected exactly 1 match, found {s.count(old)}: {old!r}")
    s = s.replace(old, new, 1)
exact_once('<button class="deal-btn gold" data-go="ink" id="featGo">↓ &nbsp;Get my tattoo files</button>',
           '<button class="deal-btn gold" data-go="ink" id="featGo">↓ &nbsp;Quero os meus arquivos</button>')
exact_once('<button id="redeal">↻ &nbsp;Ask again</button>', '<button id="redeal">↻ &nbsp;Perguntar de novo</button>')
exact_once('<button id="offerBtn">✦ &nbsp;Leave an offering</button>', '<button id="offerBtn">✦ &nbsp;Deixar uma oferenda</button>')
for _bid in ("offerClose", "unlockClose", "stClose", "exClose"):
    exact_once(f'<button class="offer-close" id="{_bid}" aria-label="Close">',
               f'<button class="offer-close" id="{_bid}" aria-label="Fechar">')
# static /pt/ language buttons: on /pt/ they switch to English, so serve what the runtime sets
# (b.textContent=PT?'EN':'PT'; b.setAttribute('aria-label',PT?'English':'Português'); no title is set)
exact_once('<button class="label nav lang" id="langBtn" aria-label="Português">PT</button>',
           '<button class="label nav lang" id="langBtn" aria-label="English">EN</button>')
exact_once('<button class="label lang lang-m" id="langBtnM" aria-label="Português">PT</button>',
           '<button class="label lang lang-m" id="langBtnM" aria-label="English">EN</button>')
out = root / "pt" / "index.html"
out.parent.mkdir(exist_ok=True)
s = s.replace("<!DOCTYPE html>\n", "<!DOCTYPE html>\n<!-- generated by tools/build-pt.py from index.html; do not edit -->\n", 1)
out.write_text(s)
print("wrote", out.relative_to(root))
