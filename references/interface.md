# Interface and recovery

Version 3 adds actual-template inheritance corrections, compact palette/style inspection, explicit cross-canvas reflow and native style adaptation. See [template-adaptation.md](template-adaptation.md). Version 2's source-bound native charts, editable vector diagrams and scientific preflight remain in [scientific-objects.md](scientific-objects.md).

All paths in plans are explicit paths on the execution host. Coordinates are **points**, `[left, top, width, height]`, origin upper left (1 point = 12700 EMU). PDF crop bbox instead uses `[x0,y0,x1,y1]` in PDF page points. `from_slide` is 1-based presentation order, not a slide filename number. `layout` is an exact inspected name or part; ambiguous names fail. Existing package media/chart/workbook relationships are copied recursively without evaluating embedded content.

## Plan example (schematic, not an official answer)

```json
{
  "case_id": "synthetic-example",
  "slide_count": 1,
  "sources": [{"id":"S1", "file":"/app/work/example/source.md", "section":"Results", "quote":"A=10; B=12; C=11"}],
  "slides": [{
    "layout":"ppt/slideLayouts/slideLayout2.xml",
    "purpose":"Show the supplied comparison and its scope",
    "claims":[{"text":"B is 2 units above A in the synthetic example", "source_ids":["S1"]}],
    "operations":[
      {"op":"text","target":{"ph":0},"paragraphs":["B exceeds A by 2 units"]},
      {"op":"text","target":{"ph":7},"paragraphs":["A = 10; B = 12; C = 11 units","Synthetic demonstration; no research inference"]}
    ],
    "notes":"Explain the units. These are illustrative values, not measured research results.",
    "uncertainty":["Synthetic input; no sampling uncertainty was provided"]
  }]
}
```

Actual template slots vary. Inspect before creating the real plan. `claims[].source_ids` must exist; sources require an existing `file` plus at least one locator (`page`, `section`, `figure`, `table`, `lines`, `slide`, `locator`). Runtime hashes are added. The helper checks existence/links, not whether a scientific statement is supported; compare claims/quotes/numbers to original evidence yourself. Navigation slides may use `kind: "navigation"` with no factual claims.

### Slide starting modes

- Omit `from_slide`: create actual slide placeholders from the selected target layout, with inherited geometry and style. Non-placeholder master/layout decorations remain inherited.
- `from_slide: N`: clone the Nth supplied **template** slide, preserving its objects and relationships, then apply operations. Use when design is carried by slide-local objects.
- `from_deck: "/input/starting.pptx", from_slide: N`: copy an actual starting slide into the target package. Set `placeholder_map: {"source_idx":"target_idx"}`. Unmapped ambiguous placeholders fail. Without a map, a unique same-type target can be used. Same-name layouts are never assumed equivalent.

Cross-template migration removes a source slide background by default so the target layout/master can show. Set `preserve_source_background: true` only if required by the brief. Source non-placeholder objects scale uniformly with the canvas; this is an initial placement, not a guarantee that the target body grid fits. Position them explicitly with `move` after inspection. Text placeholders have their local geometry and face/size/color overrides reset by default to inherit the target; bold/italic/superscripts survive. `reset_placeholder_style: false` preserves source overrides where required, but must be recorded as a template deviation. Source paragraph indentation/bullets and unusual list styles can require explicit review/edit. Missing placeholders must not be silently mapped to unrelated slots.

`append_notes` defaults true, retaining existing notes and adding new explanation/sources. Set false only when replacing notes is requested. Source equations, charts, grouped objects and media are copied as native objects; animation-specific behavior, ActiveX/macros and Strict OOXML are outside the helper's validated scope. Convert a copy using an available renderer if needed, disclose differences, and preserve the original.

### Operations

Selectors are `{"ph":7}`, `{"id":42}` or `{"name":"Unique name"}`. They must identify exactly one top-level shape. For an object nested in a group, preserve the group or use an available editor; do not flatten a scientific diagram just to satisfy the helper.

| `op` | Required fields | Behavior |
| --- | --- | --- |
| `text` | target, paragraphs | Replaces text in a native text shape; inherited theme/style retained. Optional font_size and insets_pt [left,top,right,bottom] are explicit recorded overrides in points. Insets must be finite and nonnegative. No automatic shrinking. |
| `textbox` | name, rect_pt, paragraphs, reason | Native fallback textbox. Optional font_size (20), color (theme slot tx1). It does not pretend to be a missing placeholder. |
| `image` | path, target or rect_pt | Actual PNG/JPEG, full-image contain, no distortion. Optional name and alt. For a PDF/SVG, first render/crop through a real tool and keep source metadata. |
| `table` | rows, target or rect_pt | Native editable table; rectangular exact values. Optional font_size (18), name and positive column_weights. No computed/invented values. |
| `move` | target, rect_pt | Explicit placement; pictures/groups are contained proportionally. For native charts/tables, sets the container. |
| `delete` | target, reason | Explicit removal logged. Do not remove scientific content to evade overflow. |

`paragraphs` accepts a string, a list of strings, or paragraphs as `{"runs":[{"text":"x","italic":true},{"text":"2","baseline":30000}]}`. This allows mixed scientific typography. Replacing whole text necessarily replaces its old run structure; use runs for symbols/superscripts that matter. Arbitrary shape transforms and content synthesis remain Agent work. No automatic scientific summarizer is hidden in these helpers.

### Outputs and meaningful errors

`build` saves the PPTX plus evidence.json, changes.json and review.pending.json. `audit` returns code 2 on structural errors; warning estimates need render review. `render` saves a PDF, one PNG per actual page, extracted render text, font matching information and exact command logs. It uses isolated temporary profiles and never counts stale PDFs/PNGs as fresh output. A successful command returns `rendered_not_visually_reviewed`, deliberately not `complete`.

| Failure | Recovery |
| --- | --- |
| Missing template/input/figure | Search actual provided inputs/resource manifest; preserve partial output and identify the missing resource. Do not substitute an invented paper, figure or template. |
| Missing/ambiguous layout | Inspect names/parts; choose a permitted equivalent. For missing role, use closest real layout + explicit fallback shape and record the deviation. |
| Long text/overflow | Rephrase with factual checks, move details to notes, choose permitted panel arrangement; preserve exact slide count and required content. Use explicit documented font tiers only. |
| Missing font | Check fc-match/renderer fonts; use an allowed installed equivalent, record original→fallback and affected pages, rerender. If exact font mandatory, report partial. |
| Missing Office renderer | Try the actual alternative listed in environment/resources.yaml. Keep PPTX/evidence and mark export_failed. A mock PDF is prohibited. |
| Unsupported edit operation | Use available real Office/OOXML tooling on a copy, then run the same structure, evidence and render checks. Do not misrepresent editability. |
| Original output_contract not recognized | Read and satisfy it directly. The checkpoint's detected fields can be incomplete; do not use it as authority. |

Dependencies: core `deck.py` is Python 3.10+ standard library. `runtime.py render/extract` requires LibreOffice/soffice + Poppler (pdfinfo, pdftotext, pdftoppm; pdffonts for font evidence), and fontconfig when installed. Optional `crop`: PyMuPDF; optional original JSON Schema validation: jsonschema. Prefer provided tools, inspect versions. On a permitted Debian/Ubuntu host: `apt-get install libreoffice-impress poppler-utils fontconfig fonts-noto-cjk`; optional Python: `python -m pip install PyMuPDF jsonschema`. Installation is not a substitute for checking available runtime and remaining budget. No network or API key is required by core build/audit.

Source copying preserves ZIP parts but cannot certify all vendor extensions. Reject malformed packages and missing relationships. Before finalizing, open through the actual renderer, inspect all pages, and inspect native notes and chart/workbook objects. Repeat a build from unchanged inputs and compare hashes when reproducibility matters.
