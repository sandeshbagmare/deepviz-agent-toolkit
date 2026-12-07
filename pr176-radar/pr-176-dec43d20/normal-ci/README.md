# PR #178 normal CI receipt

Product head `dec43d20fa7b035330e6a5e40bfba68fd6efda31`; base main `d95bd95b0ad5c668b9a72b94a37f4a766a45c167`. The two ordinary automatic PR workflows completed successfully, with all twelve checks SUCCESS:

- [Python release 47735913630](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/47735913630)
- [npm package 47735913667](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/47735913667)

Original API metadata, check rollup, artifact identities and all four original Python `source-sha.txt` files are retained here. `junit-summary.json` is an explicitly derived summary of the downloaded original JUnit: its report paths, hashes, suite attributes and relevant radar outcomes are recorded. The original full XML files remain in their workflow artifacts and the author's local report output folder.

Python 3.11–3.14 each: 4,825 passed, 54 skipped, 9 scale deselected, zero failures/errors/xfails. JUnit elapsed seconds respectively: 223.041, 223.377, 164.846, 297.807. Existing radar-wide and radar-narrow browser tests both passed in each interpreter. The eight new canvas-paint cases use the existing Python browser opt-in fixture and therefore skip in this ordinary full-suite job; they actually ran and passed with zero skips in the separate exact-source focused run linked in the parent README. The other 46 full-suite skips are existing optional integration/platform checks. No matrix skip is represented as a pass.

No additional CI dispatch, product change or local heavy execution was used to collect this receipt. Current-head independent reviewer and Q1 score/sign-off, LEAD merge decision and non-author actual-main verification remain pending. The PR remains draft and #176 remains open.
