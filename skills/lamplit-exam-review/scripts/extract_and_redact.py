"""Create PRIVATE gridded previews, then write new, opaque RGB PNGs.

propose --pages 1,3-5 (default all), optional --profile JSON:
{"rotation":0,"masks":[{"kind":"custom","box":[0,0,1,0.1]}],
 "pages":{"2":{"rotation":90,"angle":1.5}}}
Rotation is clockwise, fine angle counterclockwise. Re-propose after changing either.
Copy review.json outside the preview directory. Edit normalized boxes, set decision
to mask, adjust or diagram, add boxes as needed and set confirmed and content_safe
true per page only after checking alignment and subject marks. Apply to a new folder.
After visual inspection supply --signoff JSON {"manifest_digest":"...","pages":[1,2]}
with SHA-256 of manifest.json and the exact ordered physical pages. Private use only.
"""

import hashlib
import math
import sys
from contextlib import contextmanager
from itertools import pairwise
from pathlib import Path

from pdf_strip_index import (
    Parser,
    check_files,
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

COVER = (25, 51, 74)
DEFAULTS = {
    "name": [0, 0, 0.48, 0.14],
    "number": [0.48, 0, 1, 0.14],
    "grid": [0, 0.14, 0.16, 0.48],
    "barcode": [0.58, 0.14, 0.85, 0.23],
    "qr": [0.85, 0.14, 1, 0.29],
    "footer": [0, 0.94, 1, 1],
    "handwriting": [0, 0.48, 0.06, 0.94],
}


@contextmanager
def source(path):
    from PIL import Image, ImageOps

    if path.suffix.lower() == ".pdf" and path.is_file():
        pdf = pdf_lib()
        with pdf.open(path) as doc:
            require(not doc.needs_pass and doc.page_count, "Unreadable PDF.", 4)

            def load(n):
                pix = doc[n - 1].get_pixmap(dpi=144, colorspace=pdf.csRGB, alpha=False)
                return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)

            yield digest(path), doc.page_count, load
    else:
        paths = sorted(path.iterdir()) if path.is_dir() else [path]
        require(
            paths and all(p.is_file() and not p.is_symlink() for p in paths),
            "Only regular image files allowed.",
        )

        def load(n):
            with Image.open(paths[n - 1]) as im:
                require(getattr(im, "n_frames", 1) == 1, "Split multi-frame images first.")
                rgba = ImageOps.exif_transpose(im).convert("RGBA")
                base = Image.new("RGB", rgba.size, "white")
                base.paste(rgba, mask=rgba.getchannel("A"))
                return base

        hashes = [digest(p) for p in paths]
        yield (fingerprint(hashes) if path.is_dir() else hashes[0]), len(paths), load


def selection(spec, count):
    if spec == "all":
        return list(range(1, count + 1))
    pages = []
    for item in spec.split(","):
        pair = item.split("-")
        lo, hi = int(pair[0]), int(pair[-1])
        require(len(pair) <= 2 and 1 <= lo <= hi <= count, "Invalid page selection.")
        pages.extend(range(lo, hi + 1))
    require(pages == sorted(set(pages)), "Use ascending unique pages.")
    return pages


def estimate(image):
    """Only suggest a deskew angle when row contrast clearly improves."""
    thumb = image.convert("L")
    thumb.thumbnail((480, 480))
    scores = {}
    for i in range(-6, 7):
        result = thumb.rotate(i / 2, fillcolor=255).resize((1, thumb.height))
        profile = result.tobytes()
        scores[i / 2] = sum((a - b) ** 2 for a, b in pairwise(profile))
    best = max(scores, key=scores.get)
    return best if scores[best] > 1.18 * scores[0] else 0


def dense_regions(image):
    """Flag dense horizontal/vertical runs locally, without decoding any symbol."""
    thumb = image.convert("L")
    thumb.thumbnail((768, 768))
    w, h = thumb.size
    for y in range(0, h, 56):
        for x in range(0, w, 56):
            right, bottom = min(x + 72, w), min(y + 72, h)
            tile = thumb.crop((x, y, right, bottom))
            lo, hi = tile.getextrema()
            if hi - lo < 32:
                continue
            binary = tile.point(lambda v, threshold=(hi + lo) / 2: 255 if v > threshold else 0)
            counts = []
            for view in (binary, binary.rotate(90, expand=True)):
                raw = view.tobytes()
                rows = [raw[i : i + view.width] for i in range(0, len(raw), view.width)]
                counts.append(sum(sum(a != b for a, b in pairwise(row)) >= 10 for row in rows))
            if max(counts) >= 18:
                yield {
                    "kind": "dense_grid" if min(counts) >= 12 else "stripes",
                    "box": [x / w, y / h, right / w, bottom / h],
                }


def pixels(box, size):
    x, y, r, b = box
    require(0 <= x < r <= 1 and 0 <= y < b <= 1, "Invalid normalized box.")
    w, h = size
    return [
        max(0, math.floor(x * w) - 2),
        max(0, math.floor(y * h) - 2),
        min(w, math.ceil(r * w) + 2),
        min(h, math.ceil(b * h) + 2),
    ]


def preview(im, masks, path):
    from PIL import Image, ImageDraw

    left = im.copy()
    left.thumbnail((850, 1150))
    w, h = left.size
    right = left.copy()
    draw = ImageDraw.Draw(left)
    for i in range(1, 10):
        draw.line((w * i / 10, 0, w * i / 10, h), "#96bab2")
        draw.line((0, h * i / 10, w, h * i / 10), "#96bab2")
    for index, m in enumerate(masks, 1):
        rect = pixels(m["box"], left.size)
        draw.rectangle(rect, outline="#e9a33b", width=2)
        draw.text(rect[:2], str(index), fill="#19334a", stroke_width=1, stroke_fill="white")
        right.paste(COVER, rect)
    pair = Image.new("RGB", (2 * w + 10, h), "#eee")
    pair.paste(left)
    pair.paste(right, (w + 10, 0))
    pair.save(path)


def transform(im, options):
    from PIL import Image

    rotation = options.get("rotation", 0)
    require(rotation in (0, 90, 180, 270), "Invalid rotation.")
    im = im.rotate(-rotation, expand=True)
    angle = options["angle"] if "angle" in options else estimate(im)
    require(-3 <= angle <= 3, "Invalid fine angle.")
    if angle:
        im = im.rotate(angle, Image.Resampling.BICUBIC, expand=True, fillcolor="white")
    return im, {
        "rotation": rotation,
        "angle": angle,
        "size": list(im.size),
        "raster": hashlib.sha256(im.tobytes()).hexdigest(),
    }


def propose(a, sha, count, load):
    if a.index:
        idx = read(a.index)
        require(
            idx["input_digest"] == sha and idx["page_count"] == count and not idx.get("issues"),
            "Stale or incomplete index.",
            1,
        )
    ids = selection(a.pages, count)
    profile = read(a.profile) if a.profile else {}
    fresh(a.out)
    pages = []
    for n in ids:
        opts = {**profile, **profile.get("pages", {}).get(str(n), {})}
        im, settings = transform(load(n), opts)
        default = [{"kind": k, "box": v} for k, v in DEFAULTS.items()]
        masks = [
            {"kind": m["kind"], "box": m["box"], "decision": "pending"}
            for m in opts.get("masks", default) + list(dense_regions(im))
        ]
        preview(im, masks, a.out / f"preview-{n:03}.png")
        pages.append(dict(page=n, **settings, masks=masks, confirmed=False, content_safe=False))
    result = report(sha, [ids, profile], a.out, len(ids), "private_preview", [])
    write(a.out / "review.json", dict(result, selection=ids, pages=pages, binding=binding(sha, pages)))


def binding(sha, pages):
    return fingerprint(
        [sha, [[p[k] for k in ("page", "rotation", "angle", "size", "raster")] for p in pages]]
    )


def verify_pixels(path, record):
    from PIL import Image

    with Image.open(path) as im:
        require(
            im.format == "PNG"
            and im.mode == "RGB"
            and not im.info
            and list(im.size) == record["size"]
            and not im.getexif(),
            "Unexpected metadata or format.",
            1,
        )
        for rect in record["rectangles"]:
            require(im.crop(rect).getextrema() == tuple((v, v) for v in COVER), "Non-opaque mask.", 1)


def apply(a, sha, count, load):
    review = read(a.review)
    pages = review["pages"]
    require(sha == review["input_digest"], "Source changed.", 1)
    require(
        len(pages) == review["page_count"] > 0 and [p["page"] for p in pages] == review["selection"],
        "Missing review.",
        2,
    )
    require(binding(sha, pages) == review["binding"], "Re-propose after transform change.", 1)
    for p in pages:
        require(
            1 <= p["page"] <= count and p["confirmed"] is True and p["content_safe"] is True,
            "Review alignment and subject marks.",
            2,
        )
        for m in p["masks"]:
            require(m["decision"] in ("mask", "adjust", "diagram"), "Unreviewed mask.", 2)
            pixels(m["box"], p["size"])
    fresh(a.out)
    outputs = []
    for p in pages:
        n = p["page"]
        im, settings = transform(load(n), p)
        require(all(p[k] == v for k, v in settings.items()), "Raster changed.", 1)
        rects = [pixels(m["box"], im.size) for m in p["masks"] if m["decision"] != "diagram"]
        for rect in rects:
            im.paste(COVER, rect)
        from PIL import Image

        path = a.out / f"page-{n:03}.png"
        Image.frombytes("RGB", im.size, im.tobytes()).save(path)
        record = {
            "page": n,
            "size": p["size"],
            "rotation": p["rotation"],
            "angle": p["angle"],
            "rectangles": rects,
            "confirmed": True,
        }
        verify_pixels(path, record)
        outputs.append(record)
    result = report(sha, review, a.out, len(outputs), "visual_review_required", [])
    write(a.out / "manifest.json", dict(result, pages=outputs))


def verify(a):
    manifest = read(a.manifest)
    sign = read(a.signoff)
    require(digest(a.manifest) == sign["manifest_digest"], "Stale signoff.", 1)
    pages = [p["page"] for p in manifest["pages"]]
    require(
        pages == sign["pages"] and len(pages) == manifest["page_count"] > 0, "Incomplete signoff.", 2
    )
    expected = {f"page-{n:03}.png" for n in pages}
    require(
        set(manifest["output_digests"]) == expected and not manifest["issues"], "Unexpected files.", 1
    )
    allowed = expected | {a.manifest.name}
    if a.signoff.parent.resolve() == a.manifest.parent.resolve():
        allowed.add(a.signoff.name)
    require(
        {p.name for p in a.manifest.parent.iterdir()} <= allowed,
        "Keep unreviewed files outside the clean folder.",
        1,
    )
    check_files(a.manifest.parent, manifest)
    for p in manifest["pages"]:
        verify_pixels(a.manifest.parent / f"page-{p['page']:03}.png", p)
    print("Verified for private review only.")


def main():
    parser = Parser(description=__doc__)
    cmds = parser.add_subparsers(dest="command", required=True)
    prop = cmds.add_parser("propose")
    prop.add_argument("--pages", default="all")
    prop.add_argument("--profile", type=Path)
    prop.add_argument("--index", type=Path)
    edit = cmds.add_parser("apply")
    edit.add_argument("--review", type=Path, required=True)
    for sub in (prop, edit):
        sub.add_argument("--input", type=Path, required=True)
        sub.add_argument("--out", type=Path, required=True)
    check = cmds.add_parser("verify")
    check.add_argument("--manifest", type=Path, required=True)
    check.add_argument("--signoff", type=Path, required=True)
    a = parser.parse_args()
    if a.command == "verify":
        return verify(a)
    require(
        not a.input.is_dir() or not a.out.resolve().is_relative_to(a.input.resolve()),
        "Keep outputs outside input.",
    )
    with source(a.input) as args:
        return (propose if a.command == "propose" else apply)(a, *args)


if __name__ == "__main__":
    sys.exit(run(main))
