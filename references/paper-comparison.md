# Actual same-paper comparison and second revision

Version 1 was formally scored **68/100, partial** (attempt 155614). The platform returned a general request for greater completeness and rigor; detailed logs were permission-restricted. The following are observed local defects and corrections, **not known official deductions**.

## Concrete references inspected

- [He et al., CVPR 2016 paper](https://openaccess.thecvf.com/content_cvpr_2016/papers/He_Deep_Residual_Learning_CVPR_2016_paper.pdf): Fig. 2/§3.2 (PDF pp. 2–3), Fig. 4 and Table 2 (p. 5), Table 6 (p. 7), analysis (p. 8).
- [Kaiming He's CVPR oral slides](https://people.csail.mit.edu/kaiming/cvpr16resnet/cvpr2016_deep_residual_learning_kaiminghe.pdf): actual PDF p. 13 method diagram, p. 17 training curves and p. 18 result bars. The author homepage links this deck as CVPR oral slides. These rendered pages were opened, not inferred from titles.
- Earlier independent design sources remain in research.md and visual-review.md: Harvard assertion-evidence, IEEE technical-slide examples, PPTAgent/DeepPresenter/Paper2Slides. The new comparison adds actual scientific content and matched source material to that earlier method/design review.

## First optimization → actual comparison → second optimization

The first revision added native chart/workbook creation, editable scientific diagrams, source-row/condition bindings and numerical preflight. A six-page deck was then actually generated from the public paper and rendered through LibreOffice. Comparing that output with the original paper and author slides revealed:

| Object/page | Concrete gap | Second revision and observed check |
| --- | --- | --- |
| Method diagram vs author p.13 | Renderer rewrote the shortcut through modules; branch label detached from actual route | Native fixed-route vector arrows; rerendered branch now bypasses both weight layers and rejoins at addition before the final activation; saved node/endpoint metadata audited |
| Original Fig.4 vs author p.17 | Local pair of plots lacked explicit panel headings | Added plain/residual headings without changing source pixels; retained source line encoding and center-crop condition |
| Table2 native bars vs author p.18 | Long local headline competed with chart; numerical comparison required scanning title and bars | Shorter headline and a nearby difference annotation; exact workbook values retained, direct labels and zero baseline preserved |
| Limits table vs paper Table6 | Mean ± SD could be mistaken for a confidence interval | Explicit SD, five-run statement, best-run value and unreported uncertainty; retained unequal parameter counts |
| Conclusion | Generic reporting advice displaced the study's actual takeaways | Replaced it with source-grounded optimization, mechanism and generalization conclusions |

The method graph and Fig.4 comparisons share the same paper content. The author's p.18 bars use a different metric/experiment, so that comparison concerns visual structure only; numerical correctness was checked against the exact Table2. The required demo template differs from the author deck, so this is not a controlled aesthetic rating or a model rerun. We did not copy the author's truncated bar-axis baseline.

Local evidence: real six-page PPTX/PDF/PNG; target template parts unchanged; two native chart series with workbook/cache agreement; seven audited arrow routes; literal source rows, conditions and decimal arithmetic checked. Original integration tests and additional controlled faults are reported in VALIDATION.md. A temporary example-coordinate error was detected by saved-PPTX/PDF text comparison and fixed before final review.

## Remaining gaps

The original author's report includes progressive builds, more experimental context and a complete research talk; a six-page constrained demonstration does not reproduce all of that. Source-plot fine lines retain the original contrast. Dense multi-panel material, complex equation editing, animations, arbitrary chart types and Microsoft PowerPoint playback are not certified. Fixed vector routes need updating after moving nodes. No scientific training was repeated and no official v2 gain is claimed before platform evaluation.
