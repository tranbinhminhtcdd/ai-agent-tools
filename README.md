# AI Agent Tools

A curated, domain-organized monorepo of portable tools and skills for AI agents. Each tool is grouped by functional domain under `tools/`, defines a clean multi-level module hierarchy, and owns its tests and public-hygiene gate.

## Directory Structure

```text
tools/
├── video-editing/          # Unified video production suite (DaVinci Resolve, Motion Graphics, Screencast, Explainer)
├── academic/               # Bilingual academic prose, document production, LaTeX diffs, literature research
├── presentations/          # PowerPoint pipelines, classroom decks, LaTeX slides, Sheets formatting
├── engineering/            # PR lifecycle, review gates, auditing, agent work loops & relay ops
└── web/                    # UI/UX design rules, headless web toolkit & form driver
```

## Catalog by Domain

### 1. Video Editing (`tools/video-editing/`)

Unified flagship package for end-to-end video creation, beat-synced NLE automation, VFX, and screen capture (`tools/video-editing/SKILL.md`):

| Module | Purpose | Entry point |
|---|---|---|
| [`video-editing`](tools/video-editing/) | Master video-editing skill router, references & shared unit tests | `tools/video-editing/SKILL.md` |
| [`davinci-resolve`](tools/video-editing/pipelines/davinci-resolve/) | Audio beat/808-bass analysis (`librosa`), OTIO Multicam unwrapping & GPU Fusion Adjustment Clip VFX (`90°` vertical streaks, invert strobes, RGB prism, bass shake, whip cuts, scene-isolated B&W) | `tools/video-editing/pipelines/davinci-resolve/SKILL.md` |
| [`motion-graphics`](tools/video-editing/pipelines/motion-graphics/) | Deterministic 60fps Pillow/NumPy data-motion & HUD overlay rendering piped directly into FFmpeg `libx264` | `tools/video-editing/pipelines/motion-graphics/SKILL.md` |
| [`screencast-capture`](tools/video-editing/pipelines/screencast-capture/) | Headless Chrome CDP (`Page.startScreencast`) webapp demo capture without browser chrome | `tools/video-editing/pipelines/screencast-capture/SKILL.md` |
| [`explainer-video`](tools/video-editing/pipelines/explainer-video/) | Four-rung explainer workflow: controlled text, diagram, interactive HTML, narrated video | `tools/video-editing/pipelines/explainer-video/SKILL.md` |

### 2. Academic Writing & Research (`tools/academic/`)

| Tool | Purpose | Entry point |
|---|---|---|
| [`academic-prose`](tools/academic/academic-prose/) | Bilingual Vietnamese/English academic writing, translation, revision, humanization & fidelity auditing | `tools/academic/academic-prose/SKILL.md` |
| [`academic-document-production`](tools/academic/academic-document-production/) | Page/word budget compliance, journal template verification, DOCX tracked-view & LaTeX pre-submission checks | `tools/academic/academic-document-production/SKILL.md` |
| [`latex-diff-and-revision-audit`](tools/academic/latex-diff-and-revision-audit/) | Additions-only yellow-highlight diff PDFs (`latexdiff` + `lualatex` + `lua-ul`), AST prompt sync & Vietnamese prose lint | `tools/academic/latex-diff-and-revision-audit/SKILL.md` |
| [`vietnamese-classical-literature-research`](tools/academic/vietnamese-classical-literature-research/) | Hán-Nôm glossary, epigraphy & classical literature evidence tables | `tools/academic/vietnamese-classical-literature-research/SKILL.md` |
| [`van-hoc-de-cuong-luan-van`](tools/academic/van-hoc-de-cuong-luan-van/) | Literature thesis proposal architecture & structural validation | `tools/academic/van-hoc-de-cuong-luan-van/SKILL.md` |

### 3. Presentations & Spreadsheets (`tools/presentations/`)

| Tool | Purpose | Entry point |
|---|---|---|
| [`ppt-master-officecli`](tools/presentations/ppt-master-officecli/) | PowerPoint generation/redesign with PPT Master plus read-only OfficeCLI QA | `tools/presentations/ppt-master-officecli/SKILL.md` |
| [`product-application-slide-deck`](tools/presentations/product-application-slide-deck/) | 15-slide applied-product decks with speaker video scripts & bounds validation | `tools/presentations/product-application-slide-deck/SKILL.md` |
| [`vietnamese-classroom-slide-production`](tools/presentations/vietnamese-classroom-slide-production/) | High-school lesson decks end-to-end with visual OCR & geometry gates | `tools/presentations/vietnamese-classroom-slide-production/SKILL.md` |
| [`latex-slide-template`](tools/presentations/latex-slide-template/) | Academic Beamer slide template with structured navigation & modular assets | `tools/presentations/latex-slide-template/README.md` |
| [`clb-slide-builder`](tools/presentations/clb-slide-builder/) | Simple JSON-to-PPTX lesson deck generator | `tools/presentations/clb-slide-builder/README.md` |
| [`google-sheets-formatting`](tools/presentations/google-sheets-formatting/) | Google Sheets API formatting, typed formulas, validation & screenshot read-back | `tools/presentations/google-sheets-formatting/SKILL.md` |

### 4. Engineering & Agent Workflows (`tools/engineering/`)

| Tool | Purpose | Entry point |
|---|---|---|
| [`github-pr-workflow`](tools/engineering/github-pr-workflow/) | GitHub PR lifecycle with evidence gates, conventional commits & CI checks | `tools/engineering/github-pr-workflow/SKILL.md` |
| [`code-review-gates`](tools/engineering/code-review-gates/) | Risk-tiered code review gates, round caps & noise measurement | `tools/engineering/code-review-gates/SKILL.md` |
| [`evidence-first-research`](tools/engineering/evidence-first-research/) | Divergent ideation, live literature gap-scan & claim-to-source verification | `tools/engineering/evidence-first-research/SKILL.md` |
| [`evidence-verified-auditing`](tools/engineering/evidence-verified-auditing/) | Bulk code/data scan verification against independent oracles | `tools/engineering/evidence-verified-auditing/SKILL.md` |
| [`system-one-work-loop`](tools/engineering/system-one-work-loop/) | Autonomous multi-step loop with System-One gating | `tools/engineering/system-one-work-loop/SKILL.md` |
| [`jev-decision-benchmark`](tools/engineering/jev-decision-benchmark/) | Evidence-first harness benchmarking System-One models against LLMs | `tools/engineering/jev-decision-benchmark/README.md` |
| [`jev-routing-relay-ops`](tools/engineering/jev-routing-relay-ops/) | Model/effort routing behind a local multi-account relay | `tools/engineering/jev-routing-relay-ops/SKILL.md` |

### 5. Web & Browser Automation (`tools/web/`)

| Tool | Purpose | Entry point |
|---|---|---|
| [`ui-ux-pro-max`](tools/web/ui-ux-pro-max/) | UI/UX design intelligence, color systems & data validation | `tools/web/ui-ux-pro-max/SKILL.md` |
| [`web-toolkit`](tools/web/web-toolkit/) | Dependency-free proxy pool, timing jitter & page-state automation modules | `tools/web/web-toolkit/SKILL.md` |
| [`jev-form-driver`](tools/web/jev-form-driver/) | Form automation splitting orchestration code from System-One field selection | `tools/web/jev-form-driver/SKILL.md` |

## Validation

Run locally from the repository root:

```bash
python3 tools/video-editing/scripts/public_hygiene_check.py
python3 -m unittest discover -s tools/video-editing/tests -v
python3 tools/academic/academic-prose/scripts/validate_skill.py
python3 -m unittest discover -s tools/academic/academic-prose/tests -v
python3 -m unittest discover -s tools/engineering/code-review-gates/tests -v
```

## License

Original integration code is MIT licensed. Each package retains its own license and third-party notices within its directory.
