"""Local snapshot scan. Keep reports, inventory and rules outside the root.

scan --root DIR --out NEW [--blocklist JSON_OR_LINES] [--inventory JSON].
Rules are one forbidden fragment per line or {"terms":[...]}. Inventory maps
relative POSIX names to {"sha256":"...","type":"svg","source":"original",
"purpose":"..."} entries. Accepted origins: original, synthetic. With no
inventory a clean text scan can exit 0 for linting only.
verify --root DIR --report REPORT --review REVIEW (repeat inventory and rules).
Review JSON: report_digest, files (ordered anonymous IDs), visuals (ordered
visual IDs), history_reviewed=true, release_reviewed=true. History and release
coverage must be separately inspected. The scanner cannot see handwriting or
prove origin. 1 blocked, 2 unresolved, 3 input error, 4 dependency/read failure.
"""

import html
import json
import os
import re
import sys
import unicodedata
import urllib.parse
import warnings
from pathlib import Path

# Do not create bytecode inside a snapshot when auditing this repository.
sys.dont_write_bytecode = True
from pdf_strip_index import (
    Parser,
    digest,
    fingerprint,
    fresh,
    pdf_lib,
    read,
    report,
    require,
    run,
    write,
)

RULES = {
    "identity": r"(?:姓名|昵称|考生号|准考证号|考号|座位号|学号|班级|学校(?:名称)?|校名|"
    r"老师姓名|教师姓名|所在城市|家庭住址|联系方式|手机号|微信号)[\"']?[:=][\"']?[\w\u3400-\u9fff]",
    "number": r"(?:考号|准考证号|学号|座位号|考生号|班级)[#-]?\d+",
    "field": r"(?:姓名|考号|座位号)(?:[ \t]+(?:\|[ \t]*)?|\|[ \t]+)[\"']?\w",
    "class": r"(?:高|初)[一二三123][（(]?\d+[)）]?班",
    "school": r"[\u3400-\u9fff]{2,12}(?:中学|小学|实验学校|高级中学)(?:校区|[·:，。]|$)",
    "contact": r"(?<!\d)1[3-9]\d{9}(?!\d)|[\w.+-]+@[\w.-]+\.[a-z]{2,}",
    "local_path": r"(?<![a-z])(?:[a-z]:[\\/]|file:[\\/])|/(?:home|users)/[^/\s]+/|\\\\[\w.-]+\\",
    "private_link": r"https?://(?:localhost|127\.|10\.|192\.168\.|172\.(?:1[6-9]|2\d|3[01])\.)",
    "payload": r"data:(?:image|application|video|audio)/|;base64\s*,",
}
PATTERNS = {k: re.compile(v, re.IGNORECASE) for k, v in RULES.items()}
TEXT = {
    ".md",
    ".txt",
    ".py",
    ".html",
    ".htm",
    ".svg",
    ".json",
    ".jsonl",
    ".css",
    ".xml",
    ".csv",
    ".tsv",
    ".toml",
    ".yaml",
    ".yml",
    ".ini",
    ".js",
    ".rst",
    ".sh",
    ".ps1",
    ".cfg",
    ".lock",
}
VISUAL = {".svg", ".pdf", ".jpg", ".jpeg", ".png", ".webp", ".gif", ".tiff", ".bmp"}
LIMIT = 16 * 1024 * 1024


def normalize(value):
    for _ in range(4):
        old = value
        value = unicodedata.normalize("NFKC", html.unescape(urllib.parse.unquote(value)))
        value = re.sub(
            r"\\(?:u([\da-fA-F]{4})|x([\da-fA-F]{2})|U([\da-fA-F]{8}))",
            lambda m: chr(int(next(v for v in m.groups() if v), 16)),
            value,
        )
        value = "".join(c for c in value if unicodedata.category(c) != "Cf")
        if value == old:
            break
    return value


def compact(value):
    return re.sub(r"\s+", "", value).casefold()


def hits(value, terms):
    decoded = normalize(value)
    visible = re.sub(r"<[^<>]{1,512}>", "", decoded)
    flat = compact(visible)
    for name, pat in PATTERNS.items():
        for view in (value, decoded, visible, flat):
            match = pat.search(view)
            if match:
                yield (
                    name,
                    view.count("\n", 0, match.start()) + 1,
                    match.start() - view.rfind("\n", 0, match.start()),
                )
                break
    searchable = compact(decoded) if terms else ""
    if any(term in flat or term in searchable for term in terms):
        yield "local_term", 0, 0


def read_terms(path):
    if not path:
        return []
    raw = path.read_text(encoding="utf-8-sig")
    terms = json.loads(raw) if raw.lstrip().startswith(("{", "[")) else raw.splitlines()
    if isinstance(terms, dict):
        terms = terms["terms"]
    require(isinstance(terms, list) and all(isinstance(t, str) for t in terms), "Invalid terms.")
    normalized = [compact(normalize(term)) for term in terms if term.strip()]
    require(normalized and all(normalized), "Empty blocklist or term.")
    return normalized


def contents(path, ext):
    if ext == ".pdf":
        with pdf_lib().open(path) as doc:
            if doc.needs_pass or doc.embfile_count():
                yield "attachment_or_password", None
                return
            yield "metadata", str(doc.metadata) + doc.get_xml_metadata()
            for n, page in enumerate(doc, 1):
                yield n, page.get_text()
                for annot in page.annots():
                    yield n, str(annot.info)
                    if annot.type[1] == "FileAttachment":
                        yield "attachment", None
                for link in page.get_links():
                    yield n, str(link)
                for widget in page.widgets():
                    yield n, str(widget.field_value)
    elif ext in VISUAL and ext != ".svg":
        from PIL import Image

        with Image.open(path) as im:
            yield "metadata", str(im.info) + str(dict(im.getexif()))
            if getattr(im, "n_frames", 1) > 1:
                yield "multi_frame", None
            im.load()
    else:
        raw = path.read_bytes()
        encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
        text = raw.decode(encoding)
        if "\0" in text:
            yield "binary", None
            return
        yield "content", text
        if ext not in TEXT and path.name.lower() not in {
            "license",
            "notice",
            ".gitignore",
            ".gitattributes",
            ".editorconfig",
            "makefile",
        }:
            yield "unknown_format", None
        if ext == ".svg" and re.search(
            r"<(?:script|image|foreignObject)\b|<!ENTITY", text, re.IGNORECASE
        ):
            yield "active_svg", None


def linked(p):
    return (
        p.is_symlink()
        or getattr(p, "is_junction", lambda: False)()
        or bool(getattr(p.lstat(), "st_file_attributes", 0) & 0x400)
    )


def walk(path):
    try:
        with os.scandir(path) as entries:
            paths = sorted(Path(e.path) for e in entries)
    except OSError:
        yield path, "unreadable_directory"
        return
    for p in paths:
        try:
            if linked(p):
                yield p, "link"
            elif p.is_dir():
                if p.name == ".git":
                    yield p, "history_objects"
                else:
                    yield from walk(p)
            else:
                yield p, None if p.is_file() else "special_file"
        except OSError:
            yield p, "unreadable"


def scan(a):
    terms = read_terms(a.rules)
    inv = read(a.inventory) if a.inventory else {}
    require(isinstance(inv, dict), "Invalid inventory.")
    records, issues, names, snapshot = [], [], set(), []
    for n, (path, error) in enumerate(walk(a.root), 1):
        rel = path.relative_to(a.root).as_posix()
        names.add(rel)
        ident = f"F{n:05}"
        ext = path.suffix.lower()
        entry = {"id": ident, "visual": ext in VISUAL, "checked": False}
        records.append(entry)

        def add(rule, state="pending", location="item", line=0, column=0, ident=ident):
            issues.append(
                {
                    "id": ident,
                    "state": state,
                    "rule": rule,
                    "location": location,
                    "line": line,
                    "column": column,
                }
            )

        def inspect(value, where):
            for key, line, col in hits(value, terms):
                add(key, "blocked", where, line, col)

        inspect(rel, "name")
        sha = None
        try:
            if error:
                add(error)
            elif path.stat().st_size > LIMIT:
                add("oversize")
            else:
                sha = digest(path)
                for location, value in contents(path, ext):
                    if value is None:
                        add(location)
                    else:
                        inspect(value, location)
                entry["checked"] = True
                if digest(path) != sha:
                    add("changed")
        except (OSError, UnicodeError, ValueError, RuntimeError, OverflowError):
            add("unreadable")
        snapshot.append([rel, sha, error])
        if a.inventory:
            item = inv.get(rel)
            if not item:
                add("unlisted")
            elif item["sha256"] != sha:
                add("digest_mismatch", "blocked")
            elif (
                item.get("type", "").lstrip(".").lower() != (ext or path.name).lstrip(".").lower()
                or item.get("source") not in ("original", "synthetic")
                or not item.get("purpose")
            ):
                add("origin")
        if entry["visual"]:
            add("visual_review")
    for n, _ in enumerate(sorted(inv.keys() - names), 1):
        issues.append({"id": f"M{n:05}", "rule": "missing", "state": "pending"})
    if not records:
        issues.append({"id": "ROOT", "rule": "empty", "state": "pending"})
    blocked = sum(i["state"] == "blocked" for i in issues)
    pending = len(issues) - blocked
    state = "blocked" if blocked else "pending" if pending else "text_checked"
    result = report(fingerprint(snapshot), [inv, terms, RULES], a.out, 0, state, issues)
    result.update(
        files=records,
        total=len(records),
        checked=sum(r["checked"] for r in records),
        blocked=blocked,
        pending=pending,
        skipped=sum(not r["checked"] for r in records),
        signed=0,
        history="unverified",
    )
    return result


def main():
    warnings.simplefilter("ignore")
    parser = Parser(description=__doc__)
    cmd = parser.add_subparsers(dest="command", required=True)
    s, v = cmd.add_parser("scan"), cmd.add_parser("verify")
    for p in (s, v):
        p.add_argument("--root", type=Path, required=True)
        p.add_argument("--blocklist", "--rules", dest="rules", type=Path)
        p.add_argument("--inventory", type=Path)
    s.add_argument("--out", type=Path, required=True)
    v.add_argument("--report", type=Path, required=True)
    v.add_argument("--review", "--signoff", type=Path)
    a = parser.parse_args()
    require(a.root.is_dir() and not linked(a.root), "Invalid snapshot root.")
    if a.command == "verify":
        a.out = a.report.parent
    for p in [a.out, a.rules, a.inventory, getattr(a, "review", None)]:
        require(not p or not p.resolve().is_relative_to(a.root.resolve()), "Keep audit inputs private.")
    if a.command == "scan":
        fresh(a.out)
        result = scan(a)
        write(a.out / "report.json", result)
        print(result["state"], result["total"], result["blocked"], result["pending"])
        return 1 if result["blocked"] else 2 if result["pending"] else 0
    require(a.report.is_file(), "Missing scan report.", 2)
    old = read(a.report)
    now = scan(a)
    require(
        all(now[k] == old.get(k) for k in ("input_digest", "config_digest", "files", "issues"))
        and not now["blocked"],
        "Blocked or changed snapshot.",
        1,
    )
    require(a.review and a.review.is_file(), "Missing signoff.", 2)
    review = read(a.review)
    require(isinstance(review, dict) and review.get("report_digest"), "Incomplete signoff.", 2)
    require(review["report_digest"] == digest(a.report), "Stale signoff.", 1)
    require(
        a.inventory
        and not now["skipped"]
        and all(i["rule"] == "visual_review" for i in now["issues"])
        and review.get("files") == [r["id"] for r in now["files"]]
        and review.get("visuals") == [r["id"] for r in now["files"] if r["visual"]]
        and review.get("history_reviewed") is True
        and review.get("release_reviewed") is True,
        "Incomplete origin, visual, history or release review.",
        2,
    )
    print("指定版本和范围内未发现泄露，已人工复核")


if __name__ == "__main__":
    sys.exit(run(main))
