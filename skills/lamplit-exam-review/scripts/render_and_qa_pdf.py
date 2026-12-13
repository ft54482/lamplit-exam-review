"""Offline print and inspection. All output directories must be new.

build: use static self-contained HTML with one .sheet per page. For non-demo
material supply --manifest {"html_digest":"...", "ledger_digest":"...",
"audience":"student","page_count":1} and --ledger {"claims":[...]}.
Each data-sid claim requires sid, volume, question, part, id, version, layer,
page, audience, purpose, text, checked=true, withdrawn=false. Optional totals
contain parts (decimal strings) and total. Approve the entire HTML before use.
check: --index is the build index.json. Without it only the PDF is inspected.
signoff: --qa qa.json --pdf CURRENT_PDF --review JSON with qa_digest, pdf_digest and pages
(ordered page numbers personally inspected at native size). No automatic signature.
"""

import html
import re
import sys
import unicodedata
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path

from pdf_strip_index import (
    Parser,
    check_files,
    digest,
    fresh,
    pdf_lib,
    read,
    report,
    require,
    run,
    write,
)

SIZE = (1090, 750)
TEX = re.compile(
    r"\$[^$]*\$|\\[()[\]]|\\(?:d?frac|tfrac|sqrt|begin|end|left|right|sum|int|"
    r"times|cdot|alpha|beta|theta|mathrm|text|overline|boxed|mathbb|displaystyle)"
    r"|mathjax|katex|math/tex|latex|[_^]\{",
    re.IGNORECASE,
)
LEAK = re.compile(r"复测(?:参考)?答案|核验卡|retest[-_ ]?answer", re.IGNORECASE)


def residual(text):
    text = unicodedata.normalize("NFKC", html.unescape(text))
    return TEX.search(re.sub(r"[\s\u200b-\u200f\ufeff]", "", text))


class StaticHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        require(
            tag
            not in {
                "script",
                "iframe",
                "embed",
                "object",
                "link",
                "base",
                "form",
                "meta-refresh",
                "frame",
                "foreignobject",
                "canvas",
                "video",
                "audio",
            },
            "Only static inline markup allowed.",
            1,
        )
        for key, value in attrs:
            require(
                not key.startswith("on")
                and key not in {"src", "srcset", "http-equiv"}
                and (not key.endswith("href") or (value or "").startswith("#")),
                "External or active content.",
                1,
            )


def validate(a):
    source = a.html.read_text(encoding="utf-8-sig")
    require(not residual(source), "HTML: formula residue.", 1)
    parser = StaticHTML()
    parser.feed(source)
    parser.close()
    text = "".join(parser.parts)
    require(not residual(text), "HTML nodes: formula residue.", 1)
    require(
        not re.search(r"@import|url\s*\(|overflow(?:-x|-y)?\s*:\s*(hidden|clip)", source, re.IGNORECASE),
        "External or clipped content.",
        1,
    )
    if a.audience == "student":
        require(
            not LEAK.search(html.unescape(source)) and not LEAK.search(re.sub(r"\s", "", text)),
            "Audience mismatch.",
            1,
        )
    if not a.ledger and not a.manifest:
        require(a.demo, "Supply reviewed inputs or use --demo for synthetic drafts.", 2)
        return source, {}, {}
    require(a.ledger and a.manifest, "Both reviewed inputs required.", 2)
    meta, ledger = read(a.manifest), read(a.ledger)
    require(
        meta["html_digest"] == digest(a.html)
        and meta["ledger_digest"] == digest(a.ledger)
        and meta["audience"] == a.audience,
        "Changed input or audience.",
        1,
    )
    claims, seen = {}, set()
    for c in ledger["claims"]:
        key = tuple(c[k] for k in ("volume", "question", "part", "id"))
        require(
            key not in seen
            and c["sid"] not in claims
            and c["checked"] is True
            and c["withdrawn"] is False
            and c["audience"] == a.audience
            and all(c[k] for k in ("version", "layer", "page", "text", "purpose", "sid")),
            "Duplicate or unapproved claim.",
            1,
        )
        if a.audience == "student":
            require(not LEAK.search(c["purpose"]), "Restricted purpose.", 1)
        seen.add(key)
        claims[c["sid"]] = c
    require(claims, "Missing claims.", 2)
    for row in ledger.get("totals", []):
        values = [Decimal(str(n)) for n in row["parts"]]
        require(
            values
            and all(v.is_finite() and v >= 0 for v in values)
            and sum(values) == Decimal(str(row["total"])),
            "Score mismatch.",
            1,
        )
    return source, meta, claims


LAYOUT = """async () => {
  await document.fonts.ready;
  await Promise.all([...document.images].map(i => i.decode()));
  // Reading layout flushes styles, even when author scripts and animation frames are disabled.
  document.body.getBoundingClientRect();
  return [...document.querySelectorAll('.sheet')].map(sheet => {
    const box = sheet.getBoundingClientRect();
    const bad = [...sheet.querySelectorAll('*')].some(e => {
      const r = e.getBoundingClientRect();
      return r.width && r.height && (r.left < box.left-1 || r.top < box.top-1 ||
        r.right > box.right+1 || r.bottom > box.bottom+1 ||
        e.scrollWidth > e.clientWidth+1 && e.clientWidth>0 ||
        e.scrollHeight > e.clientHeight+1 && e.clientHeight>0);
    });
    return {text:sheet.innerText, width:box.width, height:box.height,
      overflow:bad || sheet.scrollWidth>sheet.clientWidth+1 ||
        sheet.scrollHeight>sheet.clientHeight+1,
      claims:[...sheet.querySelectorAll('[data-sid]')].map(e=>[e.dataset.sid,e.innerText])};
  });
}"""


def valid_box(page):
    return not page.rotation and all(
        all(abs(v - target) <= 0.5 for v, target in zip(rect, (0, 0, *SIZE)))
        for rect in (page.mediabox, page.cropbox, page.rect)
    )


def text_issues(text, audience):
    if not text.strip():
        yield "missing_text"
    if residual(text):
        yield "formula_residue"
    if re.search(r"[\ufffd\x00\u25a1]", text):
        yield "missing_glyph"
    if audience == "student" and LEAK.search(re.sub(r"\s", "", text)):
        yield "audience"
    if re.search(r"(?:file|https?)://", text, re.IGNORECASE):
        yield "source_footer"


def build(a):
    source, meta, claims = validate(a)
    pdf = pdf_lib()
    from playwright.sync_api import Error, sync_playwright

    fresh(a.out)
    dest = a.out / "report.pdf"
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="msedge" if a.engine == "edge" else None)
            page = browser.new_page(java_script_enabled=False, offline=True)
            page.route("**/*", lambda route: route.abort())
            page.emulate_media(media="print")
            page.set_content(source)
            layout = page.evaluate(LAYOUT)
            require(
                layout and (not meta or len(layout) == meta["page_count"]), "Sheet count mismatch.", 1
            )
            matched = set()
            for n, sheet in enumerate(layout, 1):
                require(
                    not sheet["overflow"]
                    and abs(sheet["width"] * 0.75 - SIZE[0]) < 0.5
                    and abs(sheet["height"] * 0.75 - SIZE[1]) < 0.5,
                    f"Layout error: page {n}.",
                    1,
                )
                require(not list(text_issues(sheet["text"], a.audience)), f"Visible text: page {n}.", 1)
                for sid, value in sheet["claims"]:
                    if meta:
                        require(
                            sid in claims and claims[sid]["text"] == value and claims[sid]["page"] == n,
                            f"Claim mismatch: page {n}.",
                            1,
                        )
                        matched.add(sid)
            require(matched == set(claims), "Unused claim.", 1)
            data = page.pdf(
                prefer_css_page_size=True,
                print_background=True,
                display_header_footer=False,
                scale=1,
                margin=dict.fromkeys(["top", "bottom", "left", "right"], "0"),
            )
            browser.close()
    except Error:
        require(False, "Browser failed. Check local Playwright Chromium or Edge.", 4)
    with pdf.open(stream=data, filetype="pdf") as doc:
        require(len(doc) == len(layout), "Unexpected printed pages.", 1)
        for page in doc:
            require(valid_box(page), "Incorrect paper size.", 1)
            # Chromium rounds some media boxes by a fraction of a point.
            page.set_mediabox(pdf.Rect(0, 0, *SIZE))
            require(not list(text_issues(page.get_text(), a.audience)), "Printed text failed.", 1)
        doc.set_metadata({})
        doc.save(dest)
    result = report(
        digest(a.html),
        [meta, a.audience, a.engine],
        a.out,
        len(layout),
        "draft" if not meta else "printed",
        [],
    )
    write(
        a.out / "index.json",
        dict(result, audience=a.audience, pdf_digest=digest(dest), layout_checked=True),
    )


def save_contact(out, group, number):
    from PIL import Image, ImageDraw

    sheet = Image.new("RGB", (1110, 1230), "#e4ebe6")
    draw = ImageDraw.Draw(sheet)
    for i, (n, image) in enumerate(group):
        x, y = 5 + 555 * (i % 2), 410 * (i // 2)
        draw.text((x, y + 6), f"{n:03}", fill="#19334a")
        sheet.paste(image, (x, y + 24))
    sheet.save(out / f"contact-{number:03}.png")


def check(a):
    from PIL import Image

    pdf = pdf_lib()
    idx = read(a.index) if a.index else {}
    source = digest(a.pdf)
    require(a.dpi == 144, "Use 144 dpi.")
    fresh(a.out)
    issues, pages, group = [], [], []
    if idx and idx["pdf_digest"] != source:
        issues.append({"rule": "version_mismatch"})
    with pdf.open(a.pdf) as doc:
        require(not doc.needs_pass and doc.page_count, "Unreadable PDF.", 4)
        if idx and len(doc) != idx["page_count"]:
            issues.append({"rule": "count_mismatch"})
        for n, page in enumerate(doc, 1):
            faults = list(text_issues(page.get_text(), idx.get("audience", "student")))
            if not valid_box(page):
                faults.append("paper_size")
            if page.rect.get_area() > 4_000_000:
                issues.append({"page": n, "rule": "oversize"})
                continue
            pix = page.get_pixmap(dpi=144, alpha=False, colorspace=pdf.csRGB)
            im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            if im.size != (2180, 1500):
                faults.append("pixel_size")
            if im.convert("L").getextrema()[0] > 248:
                faults.append("blank")
            im.save(a.out / f"page-{n:03}.png", dpi=(144, 144))
            im.thumbnail((545, 375))
            group.append((n, im))
            if len(group) == 6 or n == len(doc):
                save_contact(a.out, group, (n - 1) // 6 + 1)
                group.clear()
            issues.extend({"page": n, "rule": rule} for rule in faults)
            pages.append(
                {"page": n, "size": [pix.width, pix.height], "issues": faults, "human": "pending"}
            )
        count = len(doc)
    result = report(source, idx, a.out, count, "blocked" if issues else "visual_review_required", issues)
    write(
        a.out / "qa.json",
        dict(
            result,
            pages=pages,
            layout_checked=idx.get("layout_checked", False),
            build_state=idx.get("state", "unknown"),
        ),
    )
    write(
        a.out / "review-template.json",
        {"qa_digest": digest(a.out / "qa.json"), "pdf_digest": source, "pages": []},
    )
    return 1 if issues else 0


def signoff(a):
    qa, review = read(a.qa), read(a.review)
    require(
        not qa["issues"]
        and review["qa_digest"] == digest(a.qa)
        and review["pdf_digest"] == qa["input_digest"],
        "Blocked or stale review.",
        1,
    )
    require(a.pdf and a.pdf.is_file(), "Supply the current PDF via --pdf.", 2)
    require(digest(a.pdf) == qa["input_digest"], "PDF changed.", 1)
    check_files(a.qa.parent, qa)
    require(review["pages"] == list(range(1, qa["page_count"] + 1)), "Incomplete visual review.", 2)
    require(qa["layout_checked"] and qa["build_state"] == "printed", "Draft only.", 2)
    write(
        a.qa.parent / "signoff.json",
        {
            "qa_digest": digest(a.qa),
            "review_digest": digest(a.review),
            "pdf_digest": qa["input_digest"],
            "state": "reviewed",
        },
    )


def main():
    parser = Parser(description=__doc__)
    cmd = parser.add_subparsers(dest="command", required=True)
    b, c, s = [cmd.add_parser(k) for k in ("build", "check", "signoff")]
    for sub in (b, c):
        sub.add_argument("--out", type=Path, required=True)
    b.add_argument("--html", type=Path, required=True)
    b.add_argument("--manifest", type=Path)
    b.add_argument("--ledger", type=Path)
    b.add_argument("--demo", action="store_true", help="Synthetic draft only; cannot sign off.")
    b.add_argument("--audience", choices=("student", "parent", "teacher"), default="student")
    b.add_argument("--engine", choices=("playwright", "edge"), default="playwright")
    c.add_argument("--pdf", type=Path, required=True)
    c.add_argument("--index", type=Path)
    c.add_argument("--dpi", type=int, default=144)
    s.add_argument("--qa", type=Path, required=True)
    s.add_argument("--review", type=Path, required=True)
    s.add_argument("--pdf", type=Path, help="Current PDF required for signoff.")
    a = parser.parse_args()
    return {"build": build, "check": check, "signoff": signoff}[a.command](a)


if __name__ == "__main__":
    sys.exit(run(main))
