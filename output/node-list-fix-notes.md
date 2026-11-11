# Node List verification — 2026-10-13

The blank list was caused by `VectorTab` reading only `vector_space.nodes`. When the embedding runtime is unavailable or projection fails, the API correctly returns no semantic nodes, even when detector findings and retrieved documents exist.

`frontend/src/services/evidenceNodes.js` now derives the list from the actual current case text, every returned problem and every returned retrieved document. Recorded projection fields are attached only to matching result identities; no coordinates, scores or semantic distances are invented. Missing semantic measurements are displayed as `—`. Zero and negative retrieval scores and document ID `0` are preserved. Explicit mismatching document IDs cannot inherit another document's distance through its rank. Selecting a list item outside a truncated measured projection shows the missing-projection state instead of selecting another map node.

`frontend/src/App.jsx` displays actual detector/retrieval scores, complete selected-result text, coding notes and matched keywords; group, collapse/expand and selection controls remain available without embeddings. The status banner wraps long case IDs so the result page fits narrow screens. The semantic map remains unavailable when no measured semantic nodes exist. The previous unscaled score bar was removed: it made missing/zero/negative values positive and saturated document scores greater than one. Real numeric readings remain, with explicit guidance that detector and retrieval scores use different scales.

## Verification

- Reproduced the old empty/truncated-list behavior as failing regression tests before implementation. Additional stale-ID and missing-projection-selection regressions failed before correction.
- `node --test src/services/*.test.mjs`: **25 passed**, including **6 Node List tests**.
- `npx eslint src/App.jsx src/services/evidenceNodes.js`: passed.
- `npm run build`: passed. Final bundle at this verification: `dist/assets/index-D3-MDqyO.js`.
- `git diff --check -- src/App.jsx src/services/evidenceNodes.js src/services/evidenceNodes.test.mjs`: passed.
- Browser session `node-list-audit` submitted a real local API analysis with `h2l-bm25`, L2 off and Top 5. Case `CASE_b5f5f1562e1745598135997b8a6b11f9`, embedding unavailable: **10 list entries = 1 case + 4 findings + 5 retrieved documents**. All four detector scores and all five document scores/snippets matched API data. Local coding detail and absent semantic distance were verified.
- Group view, collapse all and expand all preserve all ten entries.
- Page widths **320, 375, 414, 768 and 1200 px** had no horizontal overflow.
- Screenshots: `output/playwright/node-list-desktop.png` and `output/playwright/node-list-mobile.png`.

Browser console contained four HTTP 502 messages for runtime/evaluation status during the concurrent backend restart. No Node List JavaScript exception was observed. Dense/embedding runtime was intentionally unavailable; measured-scene identity/selection behavior was verified by regression tests rather than claiming a real embedding run.
