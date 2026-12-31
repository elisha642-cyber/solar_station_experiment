# Solar station: Preliminary Design Review (PDR)

> **Rev A, the original scope.** After the first data the project was re-scoped from the
> charger to the panels themselves (model vs real, and heat). See [the main README](../../README.md).

**[solar-station-PDR.pdf](solar-station-PDR.pdf)**: 19 slides, December 2026.

The question, hypotheses (from the LTspice model), requirements R1–R9, success
metrics, architecture (panels A/B/C + reference), I-V tracer, sensors and pin map,
data pipeline and raw data format, decisions, calibration, test plan, risks,
schedule, bill of materials and the items for review.

## Source
`source/` holds the slides as HTML (`slides/<id>.html`, order in `deck.json`,
styles in `deck.css`). The live, editable deck is a private claude.ai artifact.
To rebuild the PDF after editing the slides (needs Node + Playwright):

    node source/build_pdf.js source solar-station-PDR.pdf

## Related
- Model: [sim/](../../sim/)
- Calibration (first results 2026-12-16): [calibration/](../../calibration/)
- Plan and notes: [the main README](../../README.md)
