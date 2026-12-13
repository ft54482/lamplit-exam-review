"""Private strip index. --overrides accepts JSON like {"2":[0.20,0.10]}.
Keep these four scripts together. Shared CLI helpers use the standard library only.
"""

import argparse
import csv
import hashlib
import json
import sys
import uuid
from pathlib import Path


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(3, "Invalid arguments. See --help.\n")


class Stop(Exception):
    def __init__(self, code, rule):
        self.code, self.rule = code, rule


def require(condition, rule, code=3):
    if not condition:
        raise Stop(code, rule)


def run(main):
    try:
        return main() or 0
    except Stop as exc:
        print(exc.rule, file=sys.stderr)
        return exc.code
    except ImportError:
        print("Missing dependency. Check Pillow, PyMuPDF or Playwright.", file=sys.stderr)
        return 4
    except (ValueError, KeyError, TypeError, IndexError, ArithmeticError, AttributeError):
        print("Invalid input or configuration.", file=sys.stderr)
        return 3
    except Exception:  # noqa: BLE001 - redact third-party exception text at the CLI boundary
        # OS and renderer messages can contain private paths or document text.
        print("Read, write or rendering failure. Check files and local browser.", file=sys.stderr)
        return 4


def pdf_lib():
    try:
        import pymupdf
    except ImportError:
        raise Stop(4, "PyMuPDF required for PDF operations. Install pymupdf locally.") from None
    pymupdf.TOOLS.mupdf_display_errors(False)
    pymupdf.TOOLS.mupdf_display_warnings(False)
    return pymupdf


def digest(path):
    with path.open("rb") as stream:
        h = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1048576), b""):
            h.update(chunk)
        return h.hexdigest()


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, data):
    with path.open("x", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)


def fresh(out):
    require(not out.exists(), "Use a new output directory.")
    out.mkdir(parents=True)


def report(source, config, out, count, state, issues):
    return {
        "schema_version": 1,
        "run": uuid.uuid4().hex,
        "input_digest": source,
        "config_digest": fingerprint(config),
        "page_count": count,
        "state": state,
        "issues": issues,
        "output_digests": {p.name: digest(p) for p in sorted(out.iterdir()) if p.is_file()},
    }


def check_files(folder, record):
    for name, expected in record["output_digests"].items():
        p = folder / name
        require(
            p.name == name and not p.is_symlink() and p.is_file() and digest(p) == expected,
            "Output changed.",
            1,
        )


def strip(page, rect, width):
    from PIL import Image

    pdf = pdf_lib()
    scale = width / page.rect.width
    # get_pixmap clips in the rotated display space, unlike text extraction.
    pix = page.get_pixmap(matrix=pdf.Matrix(scale, scale), clip=rect, colorspace=pdf.csRGB, alpha=False)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def save_group(rows, width, path):
    from PIL import Image, ImageDraw

    heights = [max(a.height, b.height, 18) + 6 for _, a, b in rows]
    canvas = Image.new("RGB", (2 * width + 64, 22 + sum(heights)), "#e5ebe7")
    draw = ImageDraw.Draw(canvas)
    for x, label in ((6, "PAGE"), (56, "TOP"), (width + 60, "BOTTOM")):
        draw.text((x, 4), label, fill="#19334a")
    y = 22
    for (num, a, b), height in zip(rows, heights):
        draw.text((6, y + 2), f"{num:04}", fill="#19334a")
        canvas.paste(a, (56, y))
        canvas.paste(b, (width + 60, y))
        y += height
    canvas.save(path)


def main():
    parser = Parser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--top", type=float, default=0.16)
    parser.add_argument("--bottom", type=float, default=0.12)
    parser.add_argument("--rows", type=int, default=10)
    parser.add_argument("--width", type=int, default=900)
    parser.add_argument("--overrides", type=Path)
    a = parser.parse_args()
    overrides = read(a.overrides) if a.overrides else {}
    require(a.rows > 0 and a.width > 0, "Invalid dimensions.")
    for t, b in [(a.top, a.bottom), *overrides.values()]:
        require(t > 0 and b > 0 and t + b < 1, "Invalid strip proportions.")
    config = [a.top, a.bottom, a.rows, a.width, overrides]
    pdf = pdf_lib()
    source = digest(a.input)
    fresh(a.out)
    issues, records, group, seen = [], [], [], {}
    count = 0
    try:
        with pdf.open(a.input) as doc:
            if not doc.is_pdf or doc.needs_pass or not doc.page_count:
                raise RuntimeError
            count = doc.page_count
            require(
                all(1 <= int(k) <= count and str(int(k)) == k for k in overrides),
                "Invalid override page.",
            )
            for n in range(1, count + 1):
                try:
                    page = doc[n - 1]
                    w, h = page.rect.width, page.rect.height
                    t, b = overrides.get(str(n), (a.top, a.bottom))
                    boxes = [[0, 0, w, h * t], [0, h * (1 - b), w, h]]
                    top, bottom = [strip(page, pdf.Rect(box), a.width) for box in boxes]
                    key = hashlib.sha256(top.tobytes() + bottom.tobytes()).hexdigest()
                    blank = all(img.convert("L").getextrema()[0] >= 246 for img in (top, bottom))
                    records.append(
                        {
                            "file_id": "F001",
                            "page": n,
                            "rotation": page.rotation,
                            "boxes": boxes,
                            "group": (n - 1) // a.rows + 1,
                            "row": len(group) + 1,
                            "strips_blank": blank,
                            "similar_to": seen.get(key),
                            "subject": "",
                            "volume": "",
                            "printed_page": "",
                            "questions": "",
                            "kind": "",
                            "missing": "",
                            "status": "",
                        }
                    )
                    seen.setdefault(key, n)
                    group.append((n, top, bottom))
                except (RuntimeError, ValueError):
                    issues.append({"page": n, "rule": "unreadable_page"})
                if (n % a.rows == 0 or n == count) and group:
                    save_group(group, a.width, a.out / f"strips-{(n - 1) // a.rows + 1:03}.png")
                    group.clear()
    except (RuntimeError, ValueError):
        issues.append({"rule": "unreadable_or_encrypted"})
    if digest(a.input) != source:
        issues.append({"rule": "source_changed"})
    if records:
        with (a.out / "routing.csv").open("x", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
    result = report(source, config, a.out, count, "incomplete" if issues else "private", issues)
    write(a.out / "index.json", dict(result, pages=records))
    return 4 if issues else 0


if __name__ == "__main__":
    sys.exit(run(main))
