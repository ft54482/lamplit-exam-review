"""Run with python tests/test_suite.py. No network or real source material."""

import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import quote

import pymupdf as pdf
from PIL import Image, ImageOps

SKILL = Path(__file__).resolve().parents[1] / "skills" / "lamplit-exam-review"
SCRIPTS = SKILL / "scripts"
INDEX, REDACT, PRINT, AUDIT = (
    "pdf_strip_index",
    "extract_and_redact",
    "render_and_qa_pdf",
    "privacy_audit",
)


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    return path


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_pdf(path, count):
    with pdf.open() as doc:
        for n in range(count):
            page = doc.new_page(width=120, height=120)
            if n == 4:
                continue
            page.insert_text((25, 60), "x = 4", fontsize=12)
            if n == 5:
                continue
            for (x, y), color in zip(
                [(0, 0), (100, 0), (100, 100), (0, 100)], [(1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, 0)]
            ):
                page.draw_rect((x, y, x + 20, y + 20), color=color, fill=color)
            page.set_rotation(n % 4 * 90)
        doc.save(path)
    return path


def manuscript(body):
    return (
        "<!doctype html><meta charset='utf-8'><style>"
        "@page {size:1090pt 750pt;margin:0}body{margin:0}"
        ".sheet{width:1090pt;height:750pt;box-sizing:border-box;break-after:page;"
        "padding:48pt;font-size:24pt}.sheet:last-child{break-after:auto}</style>" + body
    )


class Synthetic(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.d = Path(temp.name)

    def cli(self, name, *args, code=0, isolated=False):
        cmd = [sys.executable, "-B", *(["-S"] if isolated else []), SCRIPTS / (name + ".py"), *args]
        proc = subprocess.run(cmd, cwd=self.d, capture_output=True, timeout=90, check=False)
        output = (proc.stdout + proc.stderr).decode("utf-8", errors="replace")
        self.assertEqual(proc.returncode, code, (name, output))
        return output

    def test_strips_103_physical_pages(self):
        source = make_pdf(self.d / "set.pdf", 103)
        out = self.d / "private"
        self.cli(
            INDEX,
            "--input",
            source,
            "--out",
            out,
            "--width",
            "120",
            "--rows",
            "10",
            "--top",
            ".2",
            "--bottom",
            ".2",
        )
        rows = read(out / "index.json")["pages"]
        self.assertEqual([r["page"] for r in rows], list(range(1, 104)))
        self.assertEqual(rows[-1]["row"], 3)
        self.assertEqual(len(list(out.glob("strips-*.png"))), 11)
        self.assertTrue(rows[4]["strips_blank"] and rows[5]["strips_blank"])
        self.assertEqual(rows[8]["similar_to"], 1)
        with (out / "routing.csv").open(encoding="utf-8-sig", newline="") as f:
            self.assertEqual(len(list(csv.DictReader(f))), 103)
        with Image.open(out / "strips-001.png") as im:
            colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (0, 0, 0)]
            for i in range(4):
                y = 22 + i * 30
                sampled = [im.getpixel((x, y + j)) for x, j in ((65, 9), (165, 9), (290, 15), (190, 15))]
                self.assertEqual(sampled, colors[-i:] + colors[:-i])
        self.cli(INDEX, "--input", source, "--out", out, code=3)
        self.cli(INDEX, "--input", source, "--out", "bad", "--bottom", ".9", code=3)

    def test_no_dependency_and_bad_pdf(self):
        bad = self.d / "bad.pdf"
        bad.write_bytes(b"not a document")
        message = self.cli(INDEX, "--input", bad, "--out", "missing", code=4, isolated=True)
        self.assertIn("PyMuPDF", message)
        self.cli(INDEX, "--input", bad, "--out", "bad", code=4)
        self.assertEqual(read(self.d / "bad/index.json")["state"], "incomplete")

    def test_raster_redaction_and_stale_review(self):
        source = make_pdf(self.d / "test.pdf", 4)
        before = sha(source)
        profile = save(
            self.d / "profile.json",
            {
                "angle": 0,
                "pages": {"3": {"angle": 1.5}},
                "masks": [{"kind": "custom", "box": [0, 0.15, 0.65, 0.65]}],
            },
        )
        self.cli(
            REDACT,
            "propose",
            "--input",
            source,
            "--out",
            "preview",
            "--pages",
            "1-4",
            "--profile",
            profile,
        )
        review = read(self.d / "preview/review.json")
        self.assertEqual(len(list((self.d / "preview").glob("preview-*.png"))), 4)
        args = ("apply", "--input", source, "--review", "review.json", "--out", "clean")

        def apply(code):
            save(self.d / "review.json", review)
            self.cli(REDACT, *args, code=code)

        apply(2)
        for item in review["pages"]:
            item.update(confirmed=True, content_safe=True)
            for mask in item["masks"]:
                mask["decision"] = "mask" if mask["kind"] == "custom" else "diagram"
        review["pages"][0]["rotation"] = 90
        apply(1)
        review["pages"][0]["rotation"] = 0
        missing = review["pages"].pop()
        apply(2)
        review["pages"].append(missing)
        apply(0)
        self.assertEqual(sha(source), before)
        out = self.d / "clean"
        manifest = out / "manifest.json"
        with pdf.open(source) as doc:
            for page, record in zip(doc, read(manifest)["pages"], strict=True):
                pix = page.get_pixmap(dpi=144)
                expected = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                if record["angle"]:
                    expected = expected.rotate(
                        1.5, Image.Resampling.BICUBIC, expand=True, fillcolor="white"
                    )
                (rect,) = record["rectangles"]
                self.assertEqual(rect[0], 0)
                expected.paste((25, 51, 74), rect)
                with Image.open(out / f"page-{record['page']:03}.png") as output:
                    self.assertFalse(output.info)
                    self.assertEqual(output.tobytes(), expected.tobytes())
        sign = save(self.d / "signed.json", {"manifest_digest": sha(manifest), "pages": [1, 2, 3, 4]})
        verify = ("verify", "--manifest", manifest, "--signoff", sign)
        self.cli(REDACT, *verify)
        (out / "page-001.png").write_bytes(b"changed")
        self.cli(REDACT, *verify, code=1)

    def test_exif_is_applied_once_and_removed(self):
        image = Image.new("RGB", (180, 100), "white")
        image.paste("black", (12, 8, 54, 42))
        exif = Image.Exif()
        exif[274] = 6
        exif[270] = "synthetic-only"
        src = self.d / "oriented.jpg"
        image.save(src, exif=exif)
        self.cli(REDACT, "propose", "--input", src, "--out", "pre")
        review = read(self.d / "pre/review.json")
        item = review["pages"][0]
        self.assertEqual(item["size"], [100, 180])
        item.update(confirmed=True, content_safe=True)
        for mask in item["masks"]:
            mask["decision"] = "diagram"
        save(self.d / "review.json", review)
        self.cli(REDACT, "apply", "--input", src, "--review", "review.json", "--out", "out")
        with Image.open(src) as original, Image.open(self.d / "out/page-001.png") as clean:
            self.assertEqual(clean.tobytes(), ImageOps.exif_transpose(original).tobytes())
            self.assertFalse(clean.getexif() or clean.info)

    def test_print_template_and_reject_formula_or_overflow(self):
        template = SKILL / "templates/subject_report.html"
        self.cli(PRINT, "build", "--html", template, "--out", "printed", "--demo")
        with pdf.open(self.d / "printed/report.pdf") as doc:
            self.assertEqual(len(doc), 1)
            self.assertEqual(doc[0].rect, pdf.Rect(0, 0, 1090, 750))
            self.assertIn("移项", doc[0].get_text())
        self.cli(
            PRINT,
            "check",
            "--pdf",
            "printed/report.pdf",
            "--out",
            "preview",
            "--index",
            "printed/index.json",
            "--dpi",
            "144",
        )
        qa = read(self.d / "preview/qa.json")
        self.assertEqual(qa["issues"], [])
        self.assertEqual(qa["build_state"], "draft")
        with Image.open(self.d / "preview/page-001.png") as page:
            self.assertEqual(page.size, (2180, 1500))
            for dpi in page.info["dpi"]:
                self.assertAlmostEqual(dpi, 144, delta=0.1)
        review = read(self.d / "preview/review-template.json")
        save(self.d / "draft.json", dict(review, pages=[1]))
        self.cli(PRINT, "signoff", "--qa", "preview/qa.json", "--review", "draft.json", code=2)
        for n, content in enumerate(
            [
                r"\frac{1}{2}",
                "<b>&#92;fr</b><i>ac</i>",
                "$x$",
                "复测答案",
                "<div style='height:900pt'>X</div>",
            ]
        ):
            path = self.d / "bad.html"
            path.write_text(manuscript(f"<section class='sheet'>{content}</section>"), encoding="utf-8")
            self.cli(PRINT, "build", "--html", path, "--out", f"bad-{n}", "--demo", code=1)

    def test_seven_page_print_qa_and_signoff(self):
        path = self.d / "clean.html"
        letters = ["step 1 costs $5", *(f"step {i}" for i in range(2, 8))]
        path.write_text(
            manuscript(
                "".join(
                    f"<section class='sheet'><p data-sid='A{i}'>{text}</p></section>"
                    for i, text in enumerate(letters, 1)
                )
            ),
            encoding="utf-8",
        )
        claims = [
            {
                "sid": f"A{i}",
                "volume": "V",
                "question": "Q",
                "part": "a",
                "id": i,
                "version": 1,
                "layer": "O",
                "page": i,
                "audience": "student",
                "purpose": "example",
                "text": text,
                "checked": True,
                "withdrawn": False,
            }
            for i, text in enumerate(letters, 1)
        ]
        ledger = save(
            self.d / "ledger.json",
            {"claims": claims, "totals": [{"parts": ["0.1", "0.2"], "total": "0.3"}]},
        )
        meta = save(
            self.d / "manifest.json",
            {
                "html_digest": sha(path),
                "ledger_digest": sha(ledger),
                "audience": "student",
                "page_count": 7,
            },
        )
        self.cli(
            PRINT, "build", "--html", path, "--out", "build", "--ledger", ledger, "--manifest", meta
        )
        result = self.d / "build/report.pdf"
        self.cli(
            PRINT, "check", "--pdf", result, "--out", "qa", "--index", "build/index.json", "--dpi", "144"
        )
        out = self.d / "qa"
        self.assertEqual(len(list(out.glob("contact-*.png"))), 2)
        self.assertEqual(len(list(out.glob("page-*.png"))), 7)
        self.assertEqual(read(out / "qa.json")["pages"][-1]["size"], [2180, 1500])
        review = read(out / "review-template.json")
        args = ("signoff", "--qa", "qa/qa.json", "--review", "review.json", "--pdf", result)
        save(self.d / "review.json", review)
        self.cli(PRINT, *args, code=2)
        review["pages"] = list(range(1, 8))
        save(self.d / "review.json", review)
        self.cli(PRINT, *args)
        result.write_bytes(result.read_bytes() + b" ")
        self.cli(PRINT, *args, code=1)

    def test_pdf_text_and_size_failures(self):
        path = self.d / "bad.pdf"
        with pdf.open() as doc:
            doc.new_page(width=1090, height=750).insert_text((50, 50), r"\sqrt{2}")
            doc.new_page(width=500, height=500)
            doc.save(path)
        self.cli(PRINT, "check", "--pdf", path, "--out", "qa", code=1)
        faults = {i["rule"] for i in read(self.d / "qa/qa.json")["issues"]}
        self.assertTrue({"formula_residue", "paper_size", "missing_text", "blank"} <= faults)

    def test_separate_retest_cards(self):
        source = (SKILL / "templates/retest_card.md").read_text(encoding="utf-8")

        def card(role):
            start, end = (f"<!-- {role}_{tag} -->" for tag in ("BEGIN", "END"))
            self.assertEqual(source.count(start), 1)
            self.assertEqual(source.count(end), 1)
            return source.split(start)[1].split(end)[0]

        student, reviewer = card("STUDENT"), card("REVIEWER")
        self.assertLess(source.index("STUDENT_END"), source.index("REVIEWER_BEGIN"))
        for text in ("0–2", "2–8", "8–12", "12–15", "x² = 7x", "x > 0"):
            self.assertIn(text, student)
        for text in ("核验卡", "x = 0", "x = 7", "x(x − 7)"):
            self.assertIn(text, reviewer)
            self.assertNotIn(text, student)

    def test_privacy_fields_without_blocklist(self):
        nested = self.d / "candidate/.hidden/nested"
        nested.mkdir(parents=True)
        value = "SYNTHETIC_ONLY_09"
        samples = [
            "姓\u200b名" + "&#65306;" + value,
            "考号" + "＝" + value,
            "座位号" + "%3A" + value,
            "姓名" + "\t" + value,
            "考号" + " | " + value,
            chr(81) + chr(58) + "/" + value,
            "fi\u200dle" + "%3A%2F%2F%2F" + value,
        ]
        for n, sample in enumerate(samples):
            (nested / f"{n}.txt").write_text(sample, encoding="utf-8")
        output = self.cli(AUDIT, "scan", "--root", "candidate", "--out", "out", code=1)
        report = self.d / "out/report.json"
        self.assertNotIn(value, output + report.read_text(encoding="utf-8"))
        self.assertEqual(
            {i["id"] for i in read(report)["issues"] if i["state"] == "blocked"},
            {f"F{n:05}" for n in range(1, len(samples) + 1)},
        )

    def test_local_blocklist_and_anonymous_report(self):
        root = self.d / "candidate"
        root.mkdir()
        term = "SyntheticMarker"
        (self.d / "private.txt").write_text(term + "\n", encoding="utf-8")
        (root / "note.md").write_text(
            quote(quote("Ｓyn\u200bthe&#116;ic<b>Mark</b>er")), encoding="utf-8"
        )
        (root / (term + ".md")).write_text("x² = 4x", encoding="utf-8")
        self.cli(AUDIT, "scan", "--root", root, "--out", "clean")
        output = self.cli(
            AUDIT, "scan", "--root", root, "--out", "blocked", "--blocklist", "private.txt", code=1
        )
        report = self.d / "blocked/report.json"
        self.assertEqual(
            {i["location"] for i in read(report)["issues"] if i["rule"] == "local_term"},
            {"name", "content"},
        )
        result = output + report.read_text(encoding="utf-8")
        for secret in (term, str(root), "note.md", "private.txt", "Mark</b>er"):
            self.assertNotIn(secret.casefold(), result.casefold())

    def test_private_variants_never_echo(self):
        root = self.d / "candidate"
        root.mkdir()
        term = "TOKEN" + "SYNTHETIC"
        rules = save(self.d / "rules.json", {"terms": [term]})
        samples = [
            "姓\n名" + "：" + term,
            "考\u200b号" + "：" + "１２３",
            "座 位 号" + "&#58;123",
            "学校" + "：" + term,
            quote(term[:3]) + "%45N" + term[5:],
            chr(81) + chr(58) + chr(92) + term,
            "file" + ":///" + term,
            r"\u59d3\u540d" + chr(58) + term,
        ]
        for i, sample in enumerate(samples):
            (root / f".hidden-{i}.md").write_text(sample, encoding="utf-16" if i == 1 else "utf-8")
        (root / "art.svg").write_text(f"<svg><desc>{term}</desc></svg>", encoding="utf-8")
        with pdf.open() as doc:
            doc.new_page()
            doc.set_metadata({"title": term})
            doc.save(root / "art.pdf")
        output = self.cli(AUDIT, "scan", "--root", root, "--rules", rules, "--out", "a", code=1)
        report = self.d / "a/report.json"
        self.assertNotIn(term, output + report.read_text(encoding="utf-8"))
        issues = read(report)["issues"]
        self.assertEqual(len({i["id"] for i in issues if i["state"] == "blocked"}), len(samples) + 2)
        self.assertTrue({"identity", "local_path", "local_term"} <= {i["rule"] for i in issues})

    def test_clean_snapshot_and_review_invalidation(self):
        root = self.d / "candidate"
        root.mkdir()
        text = root / "example.md"
        text.write_text("x² = 4x · https://example.org/help · P01 · Q1", encoding="utf-8")
        self.cli(AUDIT, "scan", "--root", root, "--out", "lint")
        Image.new("RGB", (12, 12), "white").save(root / "art.png")
        inv = save(
            self.d / "inventory.json",
            {
                p.name: {"sha256": sha(p), "type": p.suffix, "source": "synthetic", "purpose": "test"}
                for p in root.iterdir()
            },
        )
        base = ("--root", root, "--inventory", inv)
        self.cli(AUDIT, "scan", *base, "--out", "audit", code=2)
        report = self.d / "audit/report.json"
        self.assertEqual(read(report)["blocked"], 0)
        unsigned = ("verify", *base, "--report", report)
        self.cli(AUDIT, *unsigned, code=2)
        self.cli(AUDIT, *unsigned, "--signoff", "absent.json", code=2)
        self.cli(AUDIT, *unsigned, "--review", save(self.d / "empty.json", {}), code=2)
        review = save(
            self.d / "review.json",
            {
                "report_digest": sha(report),
                "files": ["F00001", "F00002"],
                "visuals": ["F00001"],
                "history_reviewed": True,
                "release_reviewed": True,
            },
        )
        args = ("verify", *base, "--report", report, "--review", review)
        self.cli(AUDIT, *args)
        text.write_bytes(text.read_bytes() + b"!")
        self.cli(AUDIT, *args, code=1)

    def test_unknown_file_is_not_ignored(self):
        root = self.d / "candidate"
        root.mkdir()
        (root / ".unknown").write_bytes(b"\x00\xff")
        self.cli(AUDIT, "scan", "--root", root, "--out", "audit", code=2)
        self.assertEqual(read(self.d / "audit/report.json")["skipped"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
