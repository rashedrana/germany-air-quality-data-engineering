# Power BI Package: Germany Air Quality

Everything needed to rebuild the web dashboard in Power BI Desktop on
a Windows PC, by drag and drop and copy and paste. No .pbix is
committed. The package is the recipe and the CSVs in `data/` are the
ingredients.

| File | What it is |
|---|---|
| `model_diagram.md` | Star schema diagram, verified row counts, relationships to create |
| `DAX_measures.md` | Copy and paste DAX measures, question to measure map, 2025 check figures |
| `layout_spec.md` | Four page layout mirroring the web dashboard panel for panel |
| `data/` | Dimensions in full plus dashboard grain fact aggregates as CSV |

Start with `model_diagram.md`, load the six CSVs, create the
relationships, paste the measures, run the 2025 checks in
`DAX_measures.md`, then build pages from `layout_spec.md`. The
business questions and verified answers are in `../QUESTIONS.md`.

Data: Umweltbundesamt Luftdaten API v4, official station measurements,
2016 to 2025. Gold warehouse 5,215,840 fact rows behind the
aggregates. The full daily facts stay in the DuckDB warehouse because
5.2 million rows of CSV would be a worse artefact. The aggregates
here are the exact grain the dashboard visuals use, and
`scripts/build_stage5.py` in the project root regenerates them with
the totals asserted. Missing measurements are absent rows, never
zero. Station rankings require at least 300 reported days.
