<div align="center">

<img src="docs/assets/lamp-trail.svg" alt="Warm lamplight illuminating a single right step on a sheet of paper, trailing gently into distant morning hills." width="100%" />

# Lamplit Exam Review · 灯下看卷

**Start with the step you got right. Take the next one together.**

[![Open Agent Skill](https://img.shields.io/badge/Agent_Skill-Open_Spec-155E59?style=flat-square)](skills/lamplit-exam-review/SKILL.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-19334A?style=flat-square)](LICENSE)
[![Privacy First](https://img.shields.io/badge/Privacy-Local_Redaction_First-E9A33B?style=flat-square)](skills/lamplit-exam-review/scripts/privacy_audit.py)

[简体中文](README.md) · [English](README_EN.md) · [Compatibility Guide](docs/compatibility.md) · [SKILL.md](skills/lamplit-exam-review/SKILL.md)

</div>

---

## What is Lamplit Exam Review?

**Lamplit Exam Review** is an open-source, privacy-first **Agent Skill** built for Chinese high school students (Grades 10–12 across all 9 Gaokao subjects), their parents, and teachers.

High school exam reviews often fail in one of two ways: cold error-hunting that crushes a tired student's confidence, or hollow pep talks and hallucinated grading that can mislead a student facing the most consequential exam of their youth.

Lamplit Exam Review enforces two simultaneous promises: **epistemic rigor** and **evidence-anchored empathy**.

- **Zero Fabrication & Four-Level Evidence**: Every claim must point to an exact page/question and carry an explicit grade (`Explicit / Recomputed / Partial / Pending`). No guessed deductions, no fake trendlines across mismatched exam scales, no single-exam verdicts on a student's future, and an explicit right for the AI to **retract mistakes** when new evidence arrives.
- **Single-Model Accessible, Multi-Model Ready**: Most families only have one AI model. We package **5 portable role agent prompts** (`skills/lamplit-exam-review/agents/01–05*.md`) with a **packet-blinded review protocol** (`T` prompt / `W0` first attempt / `W+` corrections / `K` rubric) so even a single model avoids rubber-stamping itself.
- **Evidence-Anchored Empathy & Safety Guardrails**: No cheap slogans, no clinical labels, clear crisis escalation (`12356` national helpline in China where available), subtraction-first study schedules, non-confrontational parent scripts, verified gender/pronouns, and a standing tradition of writing a dedicated evidence-anchored letter to the student at every milestone.
- **Exam-Driven Multi-Horizon Planning & Standalone A2 Knowledge Atlas** (`references/08-exam-driven-planning-and-atlas.md`): Converts verified past exam papers into goal-oriented **weekly, monthly/end-of-month, midterm, and 30-day final sprint plans** using a strict Inner/Outer Ring evidence boundary (verified gaps vs. ungraded probes vs. zero-evidence newly taught chapters vs. strategic deferrals), plus a standalone A2 four-state Knowledge Atlas (`● Mastered / ▲ Gaps / △ Probes / ★ Optimal Sprint Targets / ○ Deferred`) with cross-subject habit bridges.
- **Editorial Landscape PDF Toolchain**: Four lightweight local Python scripts (`PyMuPDF` + `Pillow` + local Edge/Playwright) for strip indexing, irreversible pixel redaction, `1090 × 750 pt` PDF rendering with zero-LaTeX checks & 144 dpi visual QA, and pre-release privacy auditing.

## Quick Start

### Option 1: One-Sentence Auto-Install via Your AI Agent (No CLI Needed)

Copy and paste this sentence directly to your AI Agent (Antigravity, Codex, Claude Code, Cursor, Pi, Z Code, OpenCode, etc.):

```text
Please install the `lamplit-exam-review` skill from https://github.com/ft54482/lamplit-exam-review into your active skills directory (copy `skills/lamplit-exam-review`), check optional Python dependencies (`pymupdf`, `pillow`) if needed, and let me know how to redact and share my first exam question once ready.
```

### Option 2: CLI or Manual Install

```bash
# Via open Skills CLI
npx skills add ft54482/lamplit-exam-review

# Or clone manually into your project's skills directory
git clone https://github.com/ft54482/lamplit-exam-review.git
cp -r lamplit-exam-review/skills/lamplit-exam-review .agents/skills/

# Optional: run synthetic end-to-end tests for the Python utilities
pip install pymupdf pillow
python tests/test_suite.py
```

Read the full Chinese guide in [README.md](README.md) and the skill entry point in [skills/lamplit-exam-review/SKILL.md](skills/lamplit-exam-review/SKILL.md).

## License & Disclaimer

MIT License ([LICENSE](LICENSE)). All sample questions, notes, SVGs, and tests in this repository are **100% synthetic** and contain zero real student or school data. This skill supports study reflection only and never replaces official grading, licensed teachers, provincial Gaokao policies, or professional healthcare.
