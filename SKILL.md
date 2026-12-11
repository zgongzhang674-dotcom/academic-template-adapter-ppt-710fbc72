---
name: academic-template-adapter
description: Adapt scientific papers or an existing academic presentation to an actual PPTX template, retaining master/layout/placeholder inheritance, editable objects, page-level evidence and real rendered previews. Use for academic template migration, layout constraints, figure fitting and whole-deck consistency.
---

# Academic Template Adapter

Turn actual research materials into an editable presentation governed by the supplied template. The main contribution is a verifiable chain from each claim and original object to its source and to the actual target slide/layout/master/theme, followed by a complete rendered review.

## Execution contract and priorities

Read `/input/case.json`, the actual `task.md` and `environment/resources.yaml` (locate if necessary). Do not infer the paper's subject from its filename or a domain label. Original case requirements override this guide's defaults. Preserve the original `output_contract` field names, types and `case_id`; examples below are not a replacement schema.

Work under `/app/work`; final real PPTX, PDF/PNG, evidence and `result.json` belong under `/app/output`. The skill is installed at `/skills/weekly-skill`; use scripts relative to that actual location. Never overwrite input files. Do not access another model service or require a private API key. No formal case answers are included here.

Budget: 64 model requests / 900 seconds. Save an honest partial checkpoint immediately. Aim for 0–120s input/template/source reading, 120–300s evidence and full-deck plan, 300–540s complete editable draft, 540–780s actual render/review/fixes, remaining time final contract and artifacts. These are planning guides, not timers that justify skipping necessary work. Avoid spending the entire budget perfecting the cover.

## 1. Inventory actual input and create a checkpoint

```bash
python /skills/weekly-skill/scripts/runtime.py start --case /input/case.json --out /app/output
python /skills/weekly-skill/scripts/deck.py inspect /actual/template.pptx --out /app/work/template.json
```

Read the inventory plus the actual case. Find the audience, presentation time, exact total slide count, language, editable requirements, supplied starting deck, mandatory figures and limits. Inspect **every** starting slide and enough template slides to distinguish cover, title/body, multiple figures, conclusion and references. If an existing deck must be adapted, use it; do not silently recreate its content from a summary. Preserve original objects, numerical precision, notes and required slides unless the task authorizes changes.

Render the template/starting deck when needed using the renderer listed in resources or `runtime.py render`. Inspect fonts, page size, body area, logo, footers, background, title/section positions and theme colors. Use exact layout part names from inventory. Placeholder `idx` values are dictionary keys, not array positions, and may be non-contiguous. A white slide with copied colors is not template inheritance.

## 2. Read sources and construct the talk

For PDFs, `runtime.py extract paper.pdf --out /app/work/source` preserves page boundaries. Actually read relevant full pages, results tables, captions, methods, limitations and supplementary material required by the case. Render sparse/scanned pages and OCR if available; flag uncertain OCR, especially minus signs, exponents, units and decimal points. Do not pretend a filename or an extracted abstract is the full paper.

Make `/app/work/plan.json` following [references/interface.md](references/interface.md). Its `sources` identify actual files, PDF page/section/figure/table/slide or line range, with a short quote/value if useful. Its slides cover all six dimensions: scientific storyline, page structure, figure citations, speaking logic, template constraints and render verification. For each factual claim link source IDs, retain conditions/uncertainty, and put an evidence-supported explanation and transition in notes. Claims are not automatically verified just because an ID exists.

Use one main point per slide. Scientific narratives normally connect question → gap → method → key evidence → limits → conclusion; adapt to the fixed task and audience. Distinguish association from causation, relative percent from percentage points, sample size from number of repetitions, author-reported results from your calculation. Write no invented statistics, error bars or comparisons. A neutral topic title is appropriate if evidence does not support a finding. Fixed slide count includes the cover if the case says total; never add slides merely to make text fit.

## 3. Map content to the actual template

Prefer existing layout placeholders; use `from_slide` to clone a designed template page or `from_deck` + `from_slide` for a supplied starting slide. For cross-template migration, explicitly map source placeholder indices to target indices. Non-placeholder scientific objects and their media/chart/workbook relationships are preserved. Target master/layout/theme parts stay unchanged. Template sample text must be replaced or explicitly removed.

Use the supplied font/color/spacing hierarchy first. Shorten wording without changing facts, move detail into notes, reorganize panels, or use another permitted template layout before choosing a smaller **documented, readable** font tier. Do not use automatic shrink-to-fit to hide overflow. Added textboxes require a reason and explicit bounds; keep them within measured template rails, with theme font/color references. A blank/missing template or missing layout is a limitation, never an excuse to claim exact inheritance.

Research figures use full-content **contain** scaling; the helper preserves aspect ratio. Inspect axes, tick labels, units, legend and all panel labels. For a PDF figure, crop the original full figure region with `runtime.py crop`, retain its PDF page/bbox/dpi and inspect the result. Cropped source figures remain images; do not claim they are editable data charts. Preserve existing native charts/tables; create native tables from supplied exact values. If native chart/diagram creation is required, use a real available authoring tool and audit the final package; a screenshot is not an equivalent editable chart. Never derive missing data from plot pixels without permission and an explicit uncertainty record.

## 4. Build the complete draft and validate real output

```bash
python /skills/weekly-skill/scripts/deck.py build --template /actual/template.pptx --plan /app/work/plan.json --out /app/output/presentation.pptx
python /skills/weekly-skill/scripts/deck.py audit /app/output/presentation.pptx --template /actual/template.pptx --plan /app/work/plan.json --out /app/output/structure.json
python /skills/weekly-skill/scripts/runtime.py render /app/output/presentation.pptx --out /app/output/render
```

Read both reports. Structure checks include actual relationship targets, unchanged template part hashes, placeholder correspondence, round-trip text, slide bounds and image aspect ratio. Text-overflow estimates are triage, **not proof of fit**. Complex group geometry, multi-run typography and charts require rendered inspection. Review actual PDF/PNG for **every slide**, including later pages, and compare source figures with placed figures. Check visible title/body/footer content, figure numbering, readability, contrast, omissions, collisions, scientific qualifiers, notes, citations and exact page count. Inspect editable objects in the saved package or available editor; a successful export does not certify editable chart data.

Record requested vs matched fonts and PDF embedded fonts. Do not globally replace a required font without noting the exact substitution and changed pages. If a permitted fallback is necessary, patch a copy deliberately, document the template deviation, render again and mark strict template compliance partial. Record modifications and unresolved issues per page in `review.json` using the generated `review.pending.json` as a scaffold; only mark reviews actually performed. After fixes, re-render and review every changed page and any page affected by a shared style change.

For visual quality, follow [references/visual-review.md](references/visual-review.md): compare actual rendered pages with an appropriate scientific presentation/figure reference, using the supplied reference first. Record concrete differences in evidence size, hierarchy, labels, redundancy and page variety. Methods literature alone is not a visual benchmark. Improve within the original template and content constraints, rerender, then state remaining differences honestly. Do not claim superiority from unmatched topics or substitute a decorative design for the required template.

## 5. Finalize without overstating completion

Fill `/app/output/result.json` with **all original contract fields** and actual deliverable paths, `case_id`, honest status, sources, uncertainties and change records. Include or link `evidence.json`, `changes.json`, `structure.json`, the actual render report, per-slide review and a copy of the final plan for reproduction. Retain source identities/hashes and software versions; copy inputs only if permitted/needed by the case. Check filenames and paths exist, then:

```bash
python /skills/weekly-skill/scripts/runtime.py check-result --case /input/case.json --result /app/output/result.json
```

Use complete only after source, template, editability, full-deck visual review and requested exports pass. Distinguish `missing_input`, `unverifiable` scientific claims, and `export_failed` software errors within the case's allowed status vocabulary. On timeout/failure keep the best editable deck and evidence already saved, identify affected pages and incomplete requirements. Never produce a fake PDF/PNG preview, fabricated software state, benchmark gain, judge score or success claim. The platform supplies the official three cases and baseline comparison; this package's examples are synthetic interface demonstrations only.

Read [references/interface.md](references/interface.md) for operations and recovery; [references/quality.md](references/quality.md) for review criteria. The example generator and README give a complete local smoke run, not prepared scientific answers.
