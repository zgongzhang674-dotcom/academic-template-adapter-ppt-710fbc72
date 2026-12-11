# Real-template adaptation and recovery

This guide addresses faults reproduced with actual university templates. It does not prescribe a universal layout, palette, font size or scientific answer. Read the actual task and supplied template first.

## Inheritance and initial inspection

`deck.py inspect template.pptx --summary --out template.json` lists actual layouts, placeholders, inherited geometry, primary paragraph styles, theme color values and master color maps without dumping sample paragraphs. Full `inspect` remains necessary for an existing deck's content, objects and notes. An `obj`/picture/chart layout placeholder can inherit the master's `body`; its own XML need not contain a rectangle. Primary font size may come from master `txStyles`. Mixed runs, list levels, transforms, font availability and export appearance still require review.

Use actual `idx`, layout part and source object names. Replacing all content by slide-sized screenshots is not template migration. Preserve scientific pictures as originals and native data/diagrams as editable objects.

## Explicit migration controls

These optional slide-level fields apply to cross-template or different-layout migration using `from_deck`/`from_slide`. They affect non-placeholder content only; target title/body placeholders keep target typography. Default migration preserves native content and uniformly scales its geometry to the target canvas, which may require subsequent corrections.

```json
{
  "from_deck":"/input/starting.pptx",
  "from_slide":3,
  "layout":"ppt/slideLayouts/slideLayout3.xml",
  "placeholder_map":{"0":"0"},
  "content_rect_pt":[38,132,612,310],
  "content_font_scale":0.75,
  "min_content_font_pt":14,
  "scheme_color_map":{"accent1":"accent3"},
  "adaptation_reason":"Measured body rails on this 720x540 template; actual palette and render reviewed. Keep native diagram labels whole and arrows visible."
}
```

These particular numbers illustrate the separately supplied UW 4:3 test template, **not defaults for an unseen case**. Measure the actual template; use its permitted typography. Normal prose generally needs a larger tier than short labels or citations. If the fixed page count cannot accommodate required content legibly, report the conflict instead of hiding it.

- `content_rect_pt`: finite `[left,top,width,height]` inside the actual target canvas. Fits the bounding box of non-placeholder scientific content uniformly into that rectangle. It includes source captions and annotations; inspect the result. Pictures are not stretched. Group-internal typography and unusual rotated geometry are outside the validated cases.
- `content_font_scale`: explicit 0.5–2 multiplier for existing native font sizes. `min_content_font_pt` is required; the helper accepts finite 10–72 pt bounds for different page sizes, which is input validation, not a readability guarantee. The floor prevents reducing a font below the declared tier; an already smaller citation is not silently enlarged. Chart fonts are adapted too; inherited placeholder fonts are untouched. No automatic shrink-to-fit is added.
- `scheme_color_map`: actual theme token → actual theme token, applied to non-placeholder vector text/fills/lines and chart formatting. `lt1` can be gold, not white. Recoloring one series can accidentally make it identical to another: inspect the legend and all categories, and keep labels/units and order explicit. Embedded research image pixels and chart data remain unchanged. Chart XML is copied before restyling so a shared chart on another page is not mutated.
- `adaptation_reason`: required for all these controls; saved with the transformation. A color/font deviation must be allowed by the case. Otherwise preserve the template and report a limitation.

For a short native node label, an explicit text operation can remove excessive inherited padding before shrinking or moving it:

```json
{"op":"text","target":{"name":"relu1"},"paragraphs":["ReLU"],"insets_pt":[2,2,2,2],"reason":"Keep the unchanged label on one line; retain the audited node geometry."}
```

Bounds and text inset controls are not an automatic solver. Review at the actual export size. If a node moves, rebuild/update its fixed vector routes and audit endpoint geometry again.

## Exported logos and footers

Inspect the complete rendered output, not only a few visible previews. If a repeated logo/footer appears absent, verify the actual PDF and image region before changing valid package structure. In local evaluation, a preview interpretation suggested missing decorations, but pixel hashes across all six original pages proved they were identical and complete. A temporary shape-ID experiment was withdrawn; it is not part of the released implementation or claimed as an improvement. Keep a record of rejected diagnoses as well as confirmed faults.

## Actual sources and reproduction

Official template pages: [UCCS presentations](https://brand.uccs.edu/downloads/presentation-templates), [UW presentations](https://www.washington.edu/brand/templates/presentations/). This is an interoperability study; no university affiliation or endorsement is implied. Download separately and respect their use conditions; these files are not redistributed in this Skill.

- Save [UCCS 2025 wide](https://brand.uccs.edu/sites/default/files/2025-10/UCCS_Wide_Screen_Template_2025.pptx) as `uccs-wide.pptx`.
- Save [UW A 16:9](https://cdn.uw.edu/wp-content/uploads/sites/230/2023/10/02131207/PPT_Template_16x9-A_2023.pptx) as `uw-wide.pptx`.
- Save [UW A 4:3](https://cdn.uw.edu/wp-content/uploads/sites/230/2023/10/02131208/PPT_Template_Std-A_2023.pptx) as `uw-standard.pptx`.

First create the separately sourced six-page public-paper demo as described in README. Then:

```bash
python examples/template_demo.py --demo /app/work/paper-demo --templates /app/work/public-templates --out /app/work/template-study --refine
python tests/template_adaptation.py --demo /app/work/paper-demo --templates /app/work/public-templates --candidate /app/work/template-study --out /app/work/template-checks
```

Omit `--refine` for the initial migration. Optional `--skill /path/to/earlier-skill` selects a baseline engine; keep the same source deck/plan, target templates and renderer for comparisons. The example is explicitly specific to the illustrative public ResNet demo. For any other paper use an original source-grounded plan; do not reuse its scientific answers.

Authoritative references read for these changes: [Microsoft slide master structure and txStyles](https://learn.microsoft.com/en-us/office/open-xml/presentation/working-with-slide-masters), [python-pptx placeholder inheritance](https://python-pptx.readthedocs.io/en/stable/user/placeholders-understanding.html), [layout placeholder type inheritance](https://python-pptx.readthedocs.io/en/latest/dev/analysis/placeholders/layout-placeholders.html), [Manchester presentation brand constraints](https://www.staffnet.manchester.ac.uk/brand/visual-identity/guidelines/presentations/), and [W3C non-text contrast guidance](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html). These informed implementation and visual review; they do not certify this deck's accessibility or predict its official score.
