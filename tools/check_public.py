#!/usr/bin/env python3
"""Pre-publish checks for nocturnalfineart.com (stdlib only).

Fails (exit 1) on:
  - broken internal links or missing images/assets,
  - private business data (costs, floors, supplier contacts, internal notes),
  - credentials, localhost or private-network URLs,
  - pages without a Content-Security-Policy, inline event handlers, inline
    executable scripts, external scripts/styles, or http:// resources,
  - images without alt text or without width/height,
  - with --require-production: preview banner present, inquiry form not
    configured, or CNAME not set to nocturnalfineart.com.

    python3 tools/check_public.py [--require-production]
"""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "public"
DOMAIN = "nocturnalfineart.com"
ALLOWED_EMAIL_DOMAINS = {DOMAIN}

FORBIDDEN = [
    (r"(?i)total cost|cost basis|purchase price|acquisition cost|hammer|buyer'?s premium", "private cost data"),
    (r"(?i)\bFPR\b|\bfloor price\b|offer floor|absolute floor|internal notes?|confidence:", "internal pricing/notes"),
    (r"(?i)caringtransitions|estatesales|provenanceauction|tutamail|loop-cycle|actionpacking", "supplier contact"),
    (r"(?i)\b(verify|to be verified|TBD|TODO|lorem ipsum)\b", "unfinished text"),
    (r"AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{30,}|sk_live_[A-Za-z0-9]+", "credential"),
    (r"(?i)\b(localhost|127\.0\.0\.1)\b|\b10\.\d+\.\d+\.\d+\b|\b192\.168\.\d+\.\d+\b", "local/private address"),
    (r"(?i)REQUIRES_[A-Z_]+|\[PRICE PENDING", "unfilled placeholder"),
    (r"(?i)listing draft|item specifics|copy-and-paste|suggested title|pre-publication|listing notes|photograph each|"
     r"decide whether|NFA inventory|auction listing|winning bid|\bproceeds\b", "internal working note"),
    (r"(?i)\bauthenticated (limited|original|print|serigraph|lithograph|edition)|(?<!No )certificate of authenticity (is )?included\b(?! unless)|"
     r"museum collection|appraised|investment|\brare\b|one of a kind|guaranteed authentic", "unsupported artwork claim"),
    (r"(?i)formspree\.io/f/(test|xxxx|your|<id>|placeholder)|example\.(com|org)", "placeholder endpoint or address"),
]


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.imgs, self.scripts, self.styles, self.handlers, self.csp = [], [], [], [], [], None
        self._script_type = None
        self.inline_exec_scripts = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for k in a:
            if k.startswith("on"):
                self.handlers.append(f"{tag}[{k}]")
        if tag == "a" and "href" in a:
            self.links.append(a["href"])
        if tag == "img":
            self.imgs.append(a)
        if tag == "script":
            self._script_type = a.get("type", "text/javascript")
            if "src" in a:
                self.scripts.append(a["src"])
        if tag == "link" and a.get("rel") == "stylesheet":
            self.styles.append(a.get("href", ""))
        if tag == "meta" and a.get("http-equiv", "").lower() == "content-security-policy":
            self.csp = a.get("content", "")
        if tag == "form" and a.get("action"):
            self.links.append(a["action"])

    def handle_data(self, data):
        if self._script_type and data.strip() and self._script_type != "application/ld+json":
            self.inline_exec_scripts += 1

    def handle_endtag(self, tag):
        if tag == "script":
            self._script_type = None


def resolve(page: Path, ref: str) -> bool:
    ref = ref.split("#")[0].split("?")[0]
    if not ref:
        return True
    target = (ROOT / ref.lstrip("/")) if ref.startswith("/") else (page.parent / ref)
    target = target.resolve()
    if ref.endswith("/") or target.is_dir():
        target = target / "index.html"
    return target.exists()


EXCLUDED_IDS = ("nfa-0008", "nfa-0025")   # held works: never published
MONTHS = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}


def check_commerce(pages, require_prod: bool) -> list:
    """eBay links and prices, excluded works, share images."""
    import datetime as dt
    import json as _json
    errs = []
    max_age = int(next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--max-price-age-days=")), "3"))
    for f in pages:
        rel = f.relative_to(ROOT).as_posix()
        t = f.read_text(encoding="utf-8")
        if any(x in rel.lower() for x in EXCLUDED_IDS) or re.search(r"NFA-00(08|25)\b", t):
            errs.append(f"{rel}: excluded work NFA-0008/NFA-0025 published")
        for m in re.finditer(r'property="og:image" content="([^"]+)"', t):
            img = m.group(1).split("/img/", 1)[-1]
            if not (ROOT / "img" / img).exists():
                errs.append(f"{rel}: og:image {m.group(1)} does not exist")
        links = re.findall(r'href="([^"]*ebay[^"]*)"', t)
        for l in links:
            if not re.fullmatch(r"https://www\.ebay\.com/itm/\d{9,15}", l):
                errs.append(f"{rel}: malformed eBay link {l}")
        if not links:
            continue
        pm = re.search(r'<p class="price">\$([\d,]+)\s*<span[^>]*>on eBay, as of (\d{1,2}) ([A-Z][a-z]{2}) (\d{4})', t)
        if not pm:
            errs.append(f"{rel}: eBay link without a dated 'on eBay, as of' price")
            continue
        price = float(pm.group(1).replace(",", ""))
        for ld in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S):
            offer = _json.loads(ld).get("offers")
            if offer and (abs(float(offer["price"]) - price) > 0.001 or offer.get("url") not in links):
                errs.append(f"{rel}: structured-data offer does not match the displayed eBay price/link")
        as_of = dt.date(int(pm.group(4)), MONTHS[pm.group(3)], int(pm.group(2)))
        age = (dt.date.today() - as_of).days
        if require_prod and age > max_age:
            errs.append(f"{rel}: eBay price is {age} days old (limit {max_age}); refresh from a new Seller Hub export")
    return errs


def main() -> int:
    require_prod = "--require-production" in sys.argv
    errors = []
    pages = sorted(ROOT.rglob("*.html"))
    if not pages:
        print("no pages found under public/")
        return 1
    for f in sorted(p for p in ROOT.rglob("*") if p.is_file() and p.suffix in (".html", ".css", ".js", ".xml", ".txt", "")):
        text = f.read_text(encoding="utf-8", errors="replace")
        rel = f.relative_to(ROOT)
        for pat, label in FORBIDDEN:
            for m in re.finditer(pat, text):
                errors.append(f"{rel}: {label}: {m.group(0)[:40]!r}")
        for m in re.finditer(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)", text):
            if m.group(1).lower() not in ALLOWED_EMAIL_DOMAINS and not m.group(0).startswith("_"):
                errors.append(f"{rel}: email address outside {DOMAIN}: {m.group(0)}")
        if re.search(r'(?:src|href)="http://', text):
            errors.append(f"{rel}: insecure http:// resource")
    for f in pages:
        rel = f.relative_to(ROOT)
        p = Page()
        p.feed(f.read_text(encoding="utf-8"))
        if not p.csp or "script-src 'self'" not in p.csp or "default-src 'none'" not in p.csp:
            errors.append(f"{rel}: missing or weak Content-Security-Policy")
        if p.handlers:
            errors.append(f"{rel}: inline event handlers {p.handlers[:3]}")
        if p.inline_exec_scripts:
            errors.append(f"{rel}: inline executable script")
        for s in p.scripts + p.styles:
            if s.startswith(("http:", "https:", "//")):
                errors.append(f"{rel}: external script/style {s}")
            elif not resolve(f, s):
                errors.append(f"{rel}: missing asset {s}")
        for img in p.imgs:
            if not img.get("alt"):
                errors.append(f"{rel}: image without alt {img.get('src')}")
            if not (img.get("width") and img.get("height")):
                errors.append(f"{rel}: image without width/height {img.get('src')}")
            for src in [img.get("src", "")] + [s.strip().split(" ")[0] for s in img.get("srcset", "").split(",") if s.strip()]:
                if src and not src.startswith(("http:", "https:")) and not resolve(f, src):
                    errors.append(f"{rel}: missing image {src}")
        for link in p.links:
            if link.startswith(("mailto:", "#")):
                continue
            if link.startswith(("http:", "https:")):
                if link.startswith("http:"):
                    errors.append(f"{rel}: insecure link {link}")
                continue
            if not resolve(f, link):
                errors.append(f"{rel}: broken link {link}")
    errors += check_commerce(pages, require_prod)
    if require_prod:
        if any("NOT APPROVED FOR DEPLOYMENT" in f.read_text() for f in pages):
            errors.append("preview marked NOT APPROVED FOR DEPLOYMENT: rebuild from a fresh export with approved_for_deployment set")
        cname = (ROOT / "CNAME").read_text().strip() if (ROOT / "CNAME").exists() else ""
        if cname != DOMAIN:
            errors.append(f"CNAME is {cname!r}, expected {DOMAIN!r}")
        home = (ROOT / "index.html").read_text()
        if "Preview build" in home:
            errors.append("preview banner present: inquiry form/email not configured (build with --production)")
        contact = (ROOT / "contact" / "index.html").read_text()
        if 'data-endpoint="https://formspree.io/f/' not in contact:
            errors.append("contact form has no Formspree endpoint")
    for err in errors:
        print(err)
    print(f"check_public: {len(pages)} pages, {len(errors)} problem(s){' [production]' if require_prod else ''}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
