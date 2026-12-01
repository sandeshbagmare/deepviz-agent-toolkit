# D-035 numeric line evidence

CORE-SOL ses_dcdc44035ffe0jLcd1Bej2GCK1.
Before source: d9666843b63c81012378f70385e1b5ce085fbf57.
After: D-035 channels/_geometry change, initially 42ea771 and rebased as 09951fe5099fbc01942b8b201ebe65f90e3ad683 (only test UTC alias pending amend).
Synthetic input (day,revenue): (30,12), (10,25), (None,999), (20,30).
Before: backwards 30-to-10 segment; day20 isolated; no missing-x warning.
After: day10 -> day20 -> day30, revenues25 -> 30 -> 12; one missing-x warning.
Light and dark, native Matplotlib at 640 x 400. All four PNGs opened and inspected.
No browser was launched for these static images. Independent current-head visual sign-off remains pending.
Exact records, mapped x/y and warnings: before/observations.json and after/observations.json.
