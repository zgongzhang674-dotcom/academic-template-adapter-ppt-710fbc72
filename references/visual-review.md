# Compare actual slides, then revise

Passing XML, source-link and export checks is not evidence of a strong presentation. Compare the rendered output with **actual pages** of an appropriate scientific talk, figure or presentation, not only the paper describing a generation method. Prefer a provided reference deck and the target template. If external references are available within the case's scope/budget, inspect their rendered pages; otherwise state that the external visual comparison was unavailable. Preserve the required template instead of replacing it with a prettier reference design.

Before formal submission of this Skill, actual pages were inspected from:

- [IEEE presentation workshop](https://www.ieee-ras.org/images/Webinars/FINAL%20PRESENTATIONS%20WITH%20POWER.pdf), pp. 12–13: a measurement-to-variable diagram and a mathematical-method page. Useful observations: evidence carries the explanation; labels sit close to the corresponding material. These are technical slide examples, not a matched test of our Skill. Some images in the source are blurry and the page furniture is crowded; do not copy those defects.
- [Harvard Catalyst assertion-evidence template](https://catalyst.harvard.edu/wp-content/uploads/2025/02/assertion_evidence_slide.pdf), p. 2: large evidence area beneath a claim and short adjacent callouts. It is a design reference, not research data or an evaluated output.
- [PPTAgent paper](https://arxiv.org/pdf/2501.03936v3), p. 7, Figure 5: actual slide montages with contrasting page roles and references. The example topic is a consumer device, so it supports only a qualitative comparison of visual structure, not scientific quality. The figure is small; no claim about detailed text fidelity or native editability follows from the screenshot.

## Observed local gap and actual correction

Our initial synthetic result slide had two sentences repeating the headline beside a small chart. Under the same 4:3 target template and same A/B/C input values, the revised slide uses the template's existing full-width Content layout, puts the explanation into native notes, enlarges the native chart and adds native value labels. A short source/scope caption remains adjacent. The chart frame grows from 285×240 pt to 640×280 pt (17.6% to 46.1% of slide area; 2.62× frame area). These are measured layout values, **not a visual-quality score**. Source values and workbook remain unchanged; target layout/master/theme bytes still match. The original and revised actual PDF/PNG outputs were compared.

Reproduce after the integration tests:

```bash
python examples/refine_results.py --validation-dir /app/work/template-adapter-validation/validation --out /app/work/template-adapter-visual-review
```

The synthetic sample still has much lower scientific complexity than a real methods/results talk. It does not establish quality on dense multi-panel figures, full papers or the platform's withheld cases. The result is an improvement in this observable local layout, not evidence that it surpasses the external examples.

## Per-page visual questions

1. What visual evidence allows the audience to verify the headline? Is it large enough to inspect at presentation scale? Do not fill empty space with invented figures or decorative images.
2. Does body text add a condition or distinction, or merely repeat the title/figure? Move repetition into notes while retaining necessary scientific caveats on the slide.
3. Are axes, units, legends, error-bar meanings and direct labels legible? Choose a permitted larger layout before shrinking them. Retain exact data and distinguish source plots from native editable charts.
4. Are reference/source and interpretation limits near the relevant evidence? Keep detailed locators in notes and the page map.
5. Do methods, comparisons and limitations use suitable distinct structures within the supplied template? A single generic title-plus-body page for everything may pass structural checks and still explain poorly.
6. Compare whole pages at the same display size. Record reference page, actual output page, observed gap, correction, re-render evidence and remaining limit. Do not assign an invented rating or treat unlike content as a controlled benchmark.
