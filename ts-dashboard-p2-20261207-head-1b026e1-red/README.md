# PR #181 approved P2 correction — current RED source

Source: `1b026e18978dc1b789784f9bcc2b633c0d2f1383`; base/main: `c92a234a26903309825411188eb37cb21182b456`.

**BLOCKED, not a green candidate.** Ordinary npm run [47864382126](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/47864382126) fails `npm test` on Node 22 and 24: each reports 696 tests, 691 pass, 5 fail including parent cases, 0 skipped. The two distinct product failures are ECharts 320px/light and dark: `South remains visible`. The current originals visibly show North/East/West but omit South beneath its bar. The visibility assertion is unchanged.

All 18 new-source original PNGs were downloaded from artifact `npm-package-node-24`, ID `16081370267`, API digest `sha256:f8ae63704d4e5bdc49ccb1eac0d01fb3e45e2a208642308d24e1a3e55f00a027`. Each original was opened individually, its SHA256 checked against `observations.json`, and its actual PNG IHDR read. These published PNGs are the CI harness's proportional <=1600px/<=300KB copies. Local processing copied bytes only. The actual original paths, dimensions, hashes, sizes, source/built/import/runtime identities and painted title boxes are in [capture-metadata.json](capture-metadata.json); originals and HTML remain in the Action artifact. Use originals for QA, not these proportional publication copies.

Observed: six 1920px dashboards have a centered 1100px header/grid block from x410 to1510; D-008 axes visibly read Region / Max of orders and Month / Sum of revenue; bar maxima 44/46/51/59, line sums 11039/11682/12247 and counts24→11 remain. The four narrow ECharts pie category/value labels remain readable. There is zero page/console error, failed/external request or document overflow in the 18 capture records. These facts do not override the missing South tick or establish visual acceptance. The two failing narrow cases stop before the new title subtest; their title boxes are metadata, not a claimed product-test pass.

P2 BEFORE is source `80b0d4c2911cdf5e10cd92d6a0117baa8cc48d5f`, npm run `47794703666`; its 18 originals were opened and hash/IHDR-checked again. Publication copies are pinned to evidence commit `4367c75a240866ac9441b7642b91a538dc1b802a`, directory `ts-dashboard-release-port-20261207-head-80b0d4c`.

There is no new packed tarball or completed browser/package/declaration gate: those ordinary npm steps were skipped after the test failure. Local product commands were NOT RUN under the free-RAM guard. Author inspections are not independent R3/Q1 sign-off. No severity is waived, no issue is closed, and nothing is delivered to main.

The author stopped further product edits after three failed fix attempts under systematic-debugging; LEAD receives the precise current blocker and preserved source for the next debugging decision. The old R3/Q1 reports on80b0d4c remain historical; fresh reports are pending.
