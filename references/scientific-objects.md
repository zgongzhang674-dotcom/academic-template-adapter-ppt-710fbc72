# Native scientific objects and source checks (v2)

Use the actual supplied template and explicit point coordinates. These helpers do not choose scientific claims. Preserve an original plot as an image when underlying values are unavailable; do not estimate a training curve from pixels to create data.

## Native grouped-column charts

A `chart` operation needs `rect_pt`, `categories`, `series`, and `source_ids`. Each series has `name`, exact numeric `values` and theme `color` such as `accent1`. Optional fields: `axis_title`, `axis_min`, `axis_max`, `axis_major_unit`, `axis_format`, `label_format`, `font_size`, `gap_width`. Defaults include zero in the baseline, show direct values and add a legend for multiple series. A positive truncated baseline requires `truncated_axis_reason`.

```json
{"op":"chart","name":"Measured error","rect_pt":[60,140,800,290],
 "categories":["A","B"],"series":[{"name":"Measured","values":["10.20","9.80"],"color":"accent1"}],
 "axis_title":"Error (%)","axis_min":0,"axis_max":12,"font_size":18,
 "label_format":"0.00","source_ids":["actual-table"]}
```

These numbers are interface examples. The editor writes native chart XML, cached data, a real embedded XLSX workbook, formulas and editable labels. Audit reads saved workbook values and compares them with chart caches. Creation supports clustered vertical bars, at most eight series; prefer fewer for readability. Preserve source charts or use an available authoring tool for unsupported forms. No error bars are invented.

For source checks, declare `sources[].data` rows with `id`, `value`, `category`, `series`, exact `row_text`, and `context` naming dataset, split, protocol, metric and unit. Series `value_ids` bind data points to these rows; set the same `context` on the chart. `science.py` checks actual source text, complete numeric tokens, category/series/value bindings and conditions. Literal rows do not prove column meaning: inspect the original table and caption.

## Editable scientific schematics

Use `{"op":"diagram","source_ids":["actual-method"],"nodes":[...],"edges":[...]}`. Nodes require unique `id`, `text`, `rect_pt`; `kind` may be `rect`, `roundRect`, `ellipse` or `text`. Optional theme-based `fill`, `line_color`, `text_color`, plus `font_size`, `line_width`.

Edges require node IDs `from` and `to`. Ports `from_port`/`to_port` are `left`, `right`, `top`, `bottom` (defaults right/left). Optional `via` is a list of `[x,y]` route points. Optional `color`, `width`, `dash`, `name` control appearance. Straight arrows are native connectors; routed arrows are native vector freeforms. Shape descriptions retain node IDs and route points; audit checks actual saved geometry against node anchors.

Observed export failure: LibreOffice rewrote custom connector paths, changing apparent information flow. Routed arrows now use freeforms whose actual render was checked. These fixed routes do not automatically reconnect after dragging a node in an editor; update/rebuild routes or adjust the arrows explicitly. The diagram remains editable vector content. Inspect every branch, start, end, direction and label after rendering; XML validity did not detect the original routing defect.

## Science-related preflight

```bash
python /skills/weekly-skill/scripts/science.py --plan /app/work/plan.json --out /app/work/science-check.json
```

Optional plan `constraints`: `slide_count`, `talk_seconds`, `required_roles`, `required_source_ids`, `require_object_sources`, `require_chart_value_ids`. Copy constraints from the actual case; do not invent mandatory roles. Slide `duration_seconds` is a planned allocation, not measured delivery time. Sources use actual `file`, 1-based PDF `page`, locator and optional `expected_sha256`, `excerpt`, `data`. PDF checks use installed `pdftotext`; unavailable extraction is pending and requires actual page/OCR inspection.

`calculations` bind two record IDs in `inputs`, with `id`, `operation`, `result`, `unit`, optional `tolerance`. Supported operations: `percentage_points_delta` (input %, output `percentage points`), `relative_percent_reduction` (output `% relative`) and `difference` (same source units). Conditions must agree. `claims[].value_ids` may reference source records or checked calculations. Keep best runs, means ± SD, confidence intervals and unreported uncertainty distinct.

`mechanical_checks_passed` certifies declared fields, literal rows and arithmetic only. It is not a scientific-quality score. Review source meaning and all rendered pages before completing the original result contract.

## Public-paper example

Supply the actual [CVPR 2016 ResNet paper](https://openaccess.thecvf.com/content_cvpr_2016/papers/He_Deep_Residual_Learning_CVPR_2016_paper.pdf), then:

```bash
python examples/paper_demo.py --paper /path/to/actual/resnet-paper.pdf --out /app/work/paper-demo --refine
python tests/scientific.py --demo /app/work/paper-demo --out /app/work/paper-demo-checks
```

The renderer and optional PyMuPDF are required for this demo. It creates an original demonstration template and six source-based slides with a crop, native diagram, data chart, table and notes. No training is run. It is not an official case, prepared official answer or Agent-baseline benchmark. Source PDFs are linked, not redistributed. See paper-comparison.md for actual comparisons and limitations.
