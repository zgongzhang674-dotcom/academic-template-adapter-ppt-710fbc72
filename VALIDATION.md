# Local pre-submission evaluation, version 2.0.0

Reviewed 2026-12-11, Asia/Shanghai. This is a local integration and actual-artifact evaluation, not the official three-case benchmark or a base-Agent/Skill-Agent comparison. Version 1 received 68/100, partial (155614); detailed logs were inaccessible. No v2 official improvement is claimed before scoring.

## Reproduction

Observed environment: Ubuntu 24.04 under WSL, Python 3.12.3, LibreOffice 24.2.7.2, Poppler, fontconfig and PyMuPDF. Core authoring uses the standard library. Nimbus Sans and Noto Sans CJK SC matched the requested families.

```bash
python -B tests/integration.py --out /app/work/regression
python -B examples/paper_demo.py --paper /path/to/resnet-paper.pdf --out /app/work/paper-demo --refine
python -B tests/scientific.py --demo /app/work/paper-demo --out /app/work/paper-checks
```

Supply the original [CVPR 2016 paper](https://openaccess.thecvf.com/content_cvpr_2016/papers/He_Deep_Residual_Learning_CVPR_2016_paper.pdf) separately. The example reads the actual supplied PDF, retains a hash and page references, crops Fig.4, and writes its plan, editable PPTX, structure/evidence/change records and real PDF/PNGs. No external PDF or binary answer is bundled. Local public-paper outputs are illustrative, never formal cases.

## Observed evidence

| Scope | Result |
| --- | --- |
| Original regression suite | 14/14 passed: template inheritance, wide/4:3 real exports, native chart/workbook migration, table grid/frame consistency, notes isolation, deterministic PPTX, missing inputs/fonts/renderer and original output contract |
| Additional scientific suite | 12/12 passed: exact table rows and calculation; incorrect page, numeric substring, arithmetic/unit, category mapping, test protocol and case constraints; edited workbook/cache mismatch; dangling arrow reference; deterministic new scientific objects |
| Actual public-paper deck | Six pages, planned 300 seconds, all six rendered PNGs inspected; actual delivery time was not measured |
| Source numbers | Table2 values 27.94, 27.88, 28.54, 25.03; matched ImageNet validation, 10-crop, option A; 28.54−25.03=3.51 percentage points |
| Native saved objects | Two chart series with workbook/cache agreement; editable table and nodes; seven audited vector-arrow routes; target template parts unchanged |
| Real render | Six-page PDF and six PNGs; no saved-PPTX/PDF text mismatch; source figure axes/legends and all slide footers visible |
| Science review | Thin training vs bold center-crop validation curves distinguished; addition precedes final ReLU; Table6 mean±SD/five runs/best value distinguished from unreported uncertainty and unequal model sizes |

These tests intentionally inject faults and verify appropriate rejection. Their count is not a measure of scientific coverage or slide quality. Text extraction and source bindings do not establish causal interpretation or statistical validity. PPTX byte equality was checked; PDF metadata equality is not claimed.

## Actual comparison and repairs

The initial v2 draft was compared to original author slides (PDF pp.13, 17, 18) and paper figures/tables. Details and source links are in references/paper-comparison.md. The matched paper allows checking method semantics and plotted source data; differing templates and the author's different p.18 metric prevent a controlled aesthetic score.

Observed repairs: LibreOffice rerouted the shortcut through modules, so routed arrows now use native fixed vector paths and preserve audited node/port metadata; explicit panel labels identify plain/residual plots; a shorter result headline and nearby numerical difference reduce scanning; SD, five runs and missing uncertainty are explicit; the conclusion now states the paper's findings and limits. A temporary text-box coordinate error was caught by actual PDF text comparison and corrected. Final rendered paths bypass both weight layers and rejoin at addition before the final activation.

Prior v1 fixes remain covered by regression: package namespace serialization, native table graphic URI, table grid resizing during aspect-ratio migration and per-object PDF text checking. The earlier actual IEEE/Harvard/PPTAgent page comparison remains in references/visual-review.md; the new comparison does not replace it with method-only discussion.

## Remaining limits and submission judgment

All six final paper-demo pages were manually reviewed after rendering. The author's talk has progressive builds and broader experimental context; this six-page constrained demonstration is less complete. Original fine source-plot lines have limited contrast. Fixed routes must be updated when nodes move. Complex chart types, animations, equations, Strict OOXML and Microsoft PowerPoint playback are not certified. Unsupported workbook structures are reported as unchecked rather than certified equal.

The candidate has reproducible new capabilities and repaired observed defects, with no unresolved critical defect in the reviewed local set. This supports one formal evaluation, not a predicted score. Official gains, runtime compliance on the hidden inputs and generalization remain to be measured by the platform.
