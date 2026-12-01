# PR #138 precision follow-up evidence

Author: CORE-SOL-2 / ses_dcd6bcd03ffeekSKpyIw8HHldF. Not an independent sign-off.

Before: fe46adf21c284ff158222f398005d339da316740.
After: 0f3305f4dac86427f3d442a3076a191a18600810.

Shared numeric sort key correction only: retain original finite int/float keys rather than casting to float. Date instant conversion, text first-seen order and stable equal-value ties are unchanged. No payload/string/schema/dependency change.

## Numeric evidence

- New regression red: 22 failed / 6 passed / 91 deselected, 0.83 s, exit 1.
- Unchanged REV-63 regression red: 2 failed, 0.37 s, exit 1.
- Complete current order file plus unchanged reviewer regression: 121 passed, 7.44 s, exit 0.
- Positive and negative adjacent integers beyond 2**53; mixed finite ints/floats; stable equal numeric ties; paired values; original numeric types; source retention; D035 count; scatter/bubble remaining input order.
- `precision-summary.json` independently compares literal expected pairs against four engines' public native payloads, line/area, light/dark: 16 old failures, 16 corrected. Full public native specs remain locally in `out/CORE/sol2/precision-{before,after}/public-native.json`.

## Static inspection, all eight images opened in the sheet

- Blue line markers show values 10, 20 and 30; area extends toward zero. Same ordinary blue palette on white or dark navy backgrounds.
- Title, x/y tick labels and axis names remain visible; no clipping or new layout change.
- These enormous adjacent x coordinates collapse to effectively one pixel in the native static backend at this axis range, before and after. The screenshot is not proof of exact order, nor a promise of arbitrary-precision display coordinates. The exact integer order/value pairing is proved by public native payloads and tests.
- Author inspection only: visual queue remains Q1S-SOL-2; no Q1S PASS claimed. New browser screenshots not run.
