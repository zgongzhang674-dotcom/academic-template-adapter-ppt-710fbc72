# Local pre-submission evaluation

Date: 2026-12-11, Asia/Shanghai. Version: 1.0.0. These are **synthetic local integration checks**, not official cases, a hidden gold standard, or a base-Agent/Skill-Agent comparison.

Environment observed: Ubuntu 24.04 under WSL, Python 3.12.3, LibreOffice 24.2.7.2, Poppler CLI, fontconfig; Nimbus Sans and Noto Sans CJK SC matched the fixture's requested families. Core scripts use the standard library; the provided Skill frontmatter validator also passed using the installed PyYAML environment.

## Reproduction

Install the documented rendering tools, then run:

```bash
python -B tests/integration.py --out /app/work/template-adapter-validation
```

The test generator creates original synthetic sources, two real PPTX templates, source/target decks, a native chart with its embedded XLSX data, and real PDF/PNG output in that work directory. Nothing generated is an official answer. The test retains `validation/checks.json`, plans, input fixtures, structure reports, exports and exact render logs. The main five-slide wide deck and five-slide 4:3 migrated deck are the review set. Examples have non-contiguous placeholder IDs 0, 7 and 19.

## Observed results

| Check group | Actual result |
| --- | --- |
| Template/content/evidence round trip | 5 slides; unchanged target layout/master/theme bytes on every slide; native editable table and native notes present; text operations preserved |
| Real wide and 4:3 exports | Each produced a real 5-page PDF and 5 PNG previews; saved slide text matched PDF text in object bounds |
| Deterministic generation | Rebuilding identical template/plan yielded byte-identical PPTX |
| Cross-template objects | Native chart XML and embedded workbook bytes preserved; target canvas 720×540 pt; table grid dimensions now follow frame dimensions |
| Repeated source-slide cloning | Separate notes parts; original notes retained and newly added notes not mixed between clones |
| Missing inputs | Missing layout, image, source ID and placeholder rejected with explicit errors |
| Geometry comparison | Two deliberately injected defects (distorted image, off-slide body) detected; both absent in corrected candidate |
| Font absence | A deliberately nonexistent font was reported with its actual fallback |
| Renderer absence | No fake PDF; explicit partial/error report; editable deck retained |
| Original result contract | Unresolved required fields rejected; populated original fields and existing artifacts passed |

Fourteen integration checks passed. Direct visual inspection covered all 10 pages of the main wide/migrated decks, including the last Chinese slide, visible table headers/values, full image labels, zero-based native chart scale, title/body boundaries and consistent footer. One conservative estimated-text-overflow warning on the narrow second-slide title was inspected: actual rendered title fit without clipping. It remains a heuristic warning rather than a hidden font reduction.

## Defects found and corrected before submission

1. Package-level XML prefixes caused LibreOffice to reject the first draft despite well-formed XML. A controlled comparison isolated the issue; relationships/content-types now serialize with compatible default namespaces.
2. A wrong native-table graphicData URI produced an invisible table. Corrected the URI and added PPTX-to-PDF text checks. The visible final table and its numerical cells were inspected.
3. Merely resizing a native table frame did not resize its internal column/row grid during 16:9→4:3 migration. Resizing now synchronizes grid/frame extents; audit checks their agreement, and the repaired render fits within the slide.
4. Whole-page PDF reading order interleaved chart-axis labels with wrapped body text. Text comparison now uses object bounds to avoid this false mismatch. Text comparison still requires visual review for complex typography/groups.
5. The repeat-run test initially reused a previously filled checkpoint. The runtime correctly preserved it; the test now creates an isolated new contract checkpoint.

## Comparison and remaining limits

PPTAgent motivates reference-page editing; DeepPresenter motivates observed rendering before revision; Paper2Slides motivates stage checkpoints. This package adds a lightweight template relationship/part-hash proof, native table/frame checks, source mapping and honest per-page render state for the supplied-template task. Published systems were not rerun under matched model/budget conditions; no numerical claim of superiority is made.

Technical validity is not scientific accuracy or presentation quality. This evaluation does not establish correctness on the withheld three cases, performance of the official DeepSeek Harness, time saved versus a base Agent, or Microsoft PowerPoint animation compatibility. PDF metadata may vary between renders; deterministic equality was checked for PPTX, not claimed for PDFs. New complex charts, equations, Strict OOXML and vendor-specific extensions may require the case's available authoring tools and explicit partial status if they cannot be verified.

Conclusion: the demonstrated template-adaptation and export path has no unresolved critical defect in the local review set and is suitable for one formal evaluation. Official scores must be queried from the platform after submission.

## Actual external visual comparison

An additional review inspected IEEE technical-slide examples (PDF pp. 12–13), Harvard Catalyst's assertion-evidence example (p. 2), and the actual slide montage in PPTAgent Figure 5 (paper p. 7). The local result slide was weaker in evidence prominence and had redundant explanatory prose. A same-source, same-template revision enlarges the native chart, adds native values and relocates duplicate explanations to notes. See references/visual-review.md for sources, exact observed gaps, reproduction and remaining limitations. This is a visual artifact comparison, not an upstream model rerun or a fabricated quality score.
