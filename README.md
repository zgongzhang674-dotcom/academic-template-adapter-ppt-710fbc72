# Academic Template Adapter

Version 3.0.0. A portable Agent skill for academic PPTX template adaptation with real inheritance, editable scientific objects, source-bound numbers and full-deck render review. See SKILL.md for the workflow, references/interface.md for core operations and references/scientific-objects.md for native charts, diagrams and preflight. Original code is MIT licensed; upstream methods are credited in references/research.md.

## Minimal runnable example

This is an explicitly **synthetic interface example**, not one of the three official cases, a research result, a benchmark or a prepared answer. It generates its binary fixtures at runtime; the submitted package contains text only.

From the skill directory, with Python 3.10+, LibreOffice and Poppler installed:

```bash
python examples/make_example.py --out /app/work/example
python scripts/runtime.py start --case /app/work/example/case.json --out /app/output/example
python scripts/deck.py inspect /app/work/example/template.pptx --out /app/work/example/template-inventory.json
python scripts/deck.py build --template /app/work/example/template.pptx --plan /app/work/example/plan.json --out /app/output/example/presentation.pptx
python scripts/deck.py audit /app/output/example/presentation.pptx --template /app/work/example/template.pptx --plan /app/work/example/plan.json --out /app/output/example/structure.json
python scripts/runtime.py render /app/output/example/presentation.pptx --out /app/output/example/render
```

Expected **example** output: a five-slide editable PPTX; real PDF and five PNG previews if the renderer is installed; page-level evidence, native notes, changes and a pending review scaffold. `built_not_reviewed` and `rendered_not_visually_reviewed` deliberately require the Agent to inspect the sources and rendered pages. Edit/fill result.json to match the actual example contract after inspection; `runtime.py check-result` reports unresolved fields until that happens.

The example works in any writable output directory; replace paths explicitly. Core package manipulation uses no third-party Python dependency. Installation details, versions inspected at runtime, optional PDF cropping and font substitutions are documented in the interface. No personal files, API keys, remote model endpoint or private template is required.

## Boundaries

The deterministic helper does not decide which scientific claims are true. The Agent must read the original full materials, select evidence, resolve the exact output contract and review every actual rendered page. The package keeps native input charts and embedded workbooks, and can create native tables; it does not implement a universal new-chart, equation or animation authoring engine. Use the real environment's authoring tool for unsupported required features, then audit/render/review. Strict OOXML, macros, complex animation and nested-group editing are not certified. LibreOffice output is not proof of testing in Microsoft PowerPoint.

Version 3 repairs real master-body geometry and text-style inheritance, reports actual palettes with compact inspection, and adds explicit body reflow, font tiers, theme-token adaptation and text insets. See references/template-adaptation.md for the interface and reproducible study using actual UCCS/UW templates. Local validation findings are in VALIDATION.md. Official case comparison and scores come only from the Playground platform.

Version 2 adds native grouped-column charts with embedded editable XLSX data, native vector diagrams with audited routes, exact source-row/condition bindings, decimal arithmetic checks and case-specific count/time/evidence constraints. A real public-paper demonstration can be generated with `python examples/paper_demo.py --paper /path/to/resnet-paper.pdf --out /app/work/paper-demo --refine`. Then run `python tests/scientific.py --demo /app/work/paper-demo --out /app/work/paper-demo-checks`. The paper is supplied separately; no third-party PDF or prepared official output is redistributed. See references/paper-comparison.md for actual comparison with the author’s CVPR presentation.

Actual external slide comparisons and a reproducible same-template visual revision are documented in references/visual-review.md. After the integration checks, run `python examples/refine_results.py --validation-dir /app/work/template-adapter-validation/validation --out /app/work/template-adapter-visual-review` and inspect the generated PDF/PNGs before marking any visual review complete.
