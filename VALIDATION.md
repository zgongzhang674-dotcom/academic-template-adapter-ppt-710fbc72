# Local evaluation: version 3.0.0

Reviewed 2026-12-12, Asia/Shanghai. Official v1: 68/100 (155614). Official v2: 62.3333/100 (155824). Both final, partial, execution completed, harbor_errors=0. Detailed scoring logs were not accessible. None of the local diagnoses below is asserted to be an official deduction. No v3 score, base-Agent gain or hidden-case success is claimed.

## Matched materials and reproduction

Ubuntu 24.04/WSL, Python 3.12.3, LibreOffice 24.2.7.2, Poppler, fontconfig and PyMuPDF. The same six-page source deck and plan were fed to v1, v2 and v3 for each target: official UCCS 2025 16:9, UW A 16:9 and UW A 4:3. The public ResNet paper, scientific content, audience framing, six pages and planned 300-second talk were held fixed. Final v3 deliberately improves wording/placement/color within those constraints; this compares an improved workflow, not just an isolated engine change. Human talk duration and full Agent latency were not measured.

```bash
python -B tests/integration.py --out /app/work/regression
python -B examples/paper_demo.py --paper /path/to/resnet-paper.pdf --out /app/work/paper-demo --refine
python -B tests/scientific.py --demo /app/work/paper-demo --out /app/work/paper-checks
python -B examples/template_demo.py --demo /app/work/paper-demo --templates /app/work/public-templates --out /app/work/template-study --refine
python -B tests/template_adaptation.py --demo /app/work/paper-demo --templates /app/work/public-templates --candidate /app/work/template-study --out /app/work/template-checks
```

Actual template download names/links and conditions are in references/template-adaptation.md; the original paper/talk sources are in references/paper-comparison.md. No third-party binaries or official answers are bundled. Use the same generated source deck/plan for all engine comparisons. The final local comparison used the preserved v2 public-paper source, independently checked by the v3 scientific suite. The new helper's regenerated public-paper source also passed all 12 scientific checks.

## Actual findings

| Check or observed defect | Before | Final v3 evidence |
| --- | --- | --- |
| UCCS layout content idx1 inherited from master body | v2 returned no rectangle; original-figure insertion failed | Correct geometry and 28 pt Arial Black primary body style read; actual original figure inserted, rendered and reviewed |
| UW 4:3 fixed route metadata | v2 reported seven endpoint/route mismatches after geometric migration | Metadata transformed with the same scale/offset; seven saved native routes agree |
| UW 4:3 text | Both earlier engines had two extracted-text mismatches, and visible ReLU/Parameters breaks | No render-text mismatches; explicit body placement/font tiers, unchanged ReLU text with smaller margins, widened exact-difference annotation |
| UW dark-theme arrows and residual bars | accent1 purple poorly visible on purple background | Actual accent3 white chosen; labels/legend and all numeric values preserved |
| Target template integrity | Must preserve actual inheritance | All six pages of each output reference unchanged target layout/master/theme bytes |
| Scientific objects | Must remain editable and correct | Native chart with two series/embedded XLSX, native table and seven editable vector routes; original workbook and research-image bytes retained |
| Reproducibility | Must use actual saved files | All three target decks reproduced byte-identically; render report hashes match inspected PPTX files |
| Regression and failures | Required source/template/contract/runtime errors | 14 integration + 12 scientific + 10 actual-template checks passed, including malformed palette/font/reflow/insets and chart copy-on-write |

The route-metadata fault did not prove the old arrows visually moved to wrong nodes: it was stale audit metadata, and is reported as such. Layout fit estimates still warn about some short labels/captions. Those warnings remain in the reports and were resolved by actual inspection, not by suppressing the detector or claiming estimates are visual proof.

Selected flat sRGB contrasts against the UW purple background were 1.483:1 for the old purple accent, 15.432:1 for white and 10.487:1 for gold. These values explain the selected arrow/bar change; they are not a full-slide WCAG certification. White and gold series still need their legend and fixed pair order. Original fine research-plot lines were preserved rather than redrawn without data.

One build+audit+render run per final six-page deck took UCCS 9.499 s, UW wide 8.740 s and UW standard 7.338 s. Corresponding v2 runs were 8.252/6.695/7.080 s: no speedup is claimed. These machine-command times exclude research, Agent calls and visual review. Compact inventories reduced the inspected JSON from 30,221 to 10,977 bytes (UW wide) and 27,577 to 9,856 (UW standard); the UCCS change was smaller (50,099 to 40,373). Reduced text size is not a measured Agent efficiency gain.

## Actual paper/slide comparison and revision

All 18 final template-study pages were visually inspected, including the last pages. The paper's Fig.2/§3.2 and author talk p.13 establish the shortcut, two weight layers and addition before final ReLU. Compared with its clean black contours, the first UW adaptation had weak dark contours and broken short labels. White native routes, visible addition and adjusted text insets now give a readable matching information flow without changing scientific objects.

Author talk p.18 provides a real result-slide reference: large bars, direct values, adjacent interpretation and explicit protocol. The local result uses Table2 top-1 validation error, while that author page uses top-5: this is a qualitative composition comparison, not numerical equivalence or an aesthetic score. Local bars retain 27.94, 27.88, 28.54, 25.03 and the correctly signed 3.51 percentage-point reduction, with ImageNet validation/10-crop/option A and unreported confidence intervals visible. The final headline and annotation are shorter and fit; chart data were not changed.

Fig.4's axes, full legends and both panels remain intact. Thin training versus bold center-crop validation is explained; this protocol is not confused with Table2. Table6/§4.2 identifies 110-layer 1.7M parameters and 6.61±0.16 SD over five runs, best 6.43, versus 1202-layer 19.4M and 7.93 with unreported uncertainty. Parameter counts differ, so the slide does not claim an isolated causal depth effect. The conclusion states the actual optimization result and generalization limit.

## Limits and submission judgment

Arial resolved to Nimbus Sans; UW Encode Sans Normal Black/Open Sans to DejaVu Sans in this environment. Exact-family fidelity is not certified, and the reports retain each substitution. All versions used this same environment. The source UW template itself has a text-box overflow under fallback fonts, which is reported rather than hidden. Microsoft PowerPoint playback, arbitrary chart types, complex groups/equations, animations and Strict OOXML remain outside validated scope. The six-page study cannot match the complete author's talk or its progressive exposition.

A preview interpretation incorrectly suggested absent template decorations. Pixel hashes of the actual original and final page regions, plus independent PDF inspection, disproved it. Temporary object-ID changes were removed; no such gain is claimed. The final 18 PNGs are byte-identical to the candidate before that experiment. The lesson is to corroborate preview anomalies against actual files before altering working content.

There is reproducible, task-relevant improvement in real-template geometry/style interpretation and visible cross-format readability, with no unresolved critical defect in this reviewed local set. This supports one final formal evaluation, not a predicted score or a guarantee on the unseen cases. Font substitutions and unsupported features remain explicit limitations.
