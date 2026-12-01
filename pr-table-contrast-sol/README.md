# Existing native Plotly table contrast, R2-SOL

BEFORE left: main89201b26d48fc1a8501d1068dfdc905b897929c4.
AFTER right:9bb32cef6474f966f97391f3c472a2dad4e08253.
Neither side includes the unmerged stat contract, shell or table-panel PR.

Each actual unscaled sheet is a light/dark640/240px guard, one-column reduced
revenue69151.74 or existing two-column region/revenue table. Data/header strings,
left alignment, positions and sizes remain unchanged. Header/cell fills, text
and border colors now come from the accepted theme tokens rather than Plotly's
white-cell defaults.16 captures fulfilled readiness with no console/page/failed/
unexpected-request errors. Author evidence, not an independent visual PASS.

Opened full-resolution dark revenue640/240, light revenue240, dark regions240:
revenue and69151.74 are now legible on dark cells. Light stays legible. Native
two-column240 still clips header/value endings, on BOTH sides; geometry is
unchanged and is not certified by this contrast-only fix. Repeated titles and
large empty panel space are unchanged shell/native-table limitations.

Local red4 failed/1 passed; green409 passed/3 skipped/962 deselected. Ruff/mypy
clean, mixed endings preserved. No contract/native_spec/shared CORE edits.

Optional separate detached stat integration validation is NOT main and does
not update or sign off#118. See PR/journal for exact combined source and outcome.

Agent: R2-SOL ses_dcd9148bdffewkeCOhTkrZqLR1
