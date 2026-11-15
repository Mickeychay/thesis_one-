# H2L Clinical Research Workspace — Design System

This system applies to the live React application in `frontend/`. The visual language is a quiet clinical workspace with a dedicated, immersive space for analytical graphics.

## Product structure

Four primary destinations use one navigation and one consistent shell:

1. **Case workspace:** case context → analysis and retrieval → professional review and export.
2. **Explainability:** language context, processing pipeline, and evidence relationships.
3. **Research evidence:** recorded benchmarks, provenance, freshness, and current-case observations.
4. **Visual analytics:** interactive exploration of recorded measurements and current-case results.

Keep ordinary tasks concise. Put technical parameters in a clearly labelled disclosure. Keep source details available without displaying local filesystem paths in primary reading areas. Recorded research results and live case results must remain distinct.

## Tokens and typography

`frontend/src/styles/workspace.css` defines primitive colors, semantic surface roles, and shell/component tokens. Existing Tailwind tokens support detailed clinical result panels. The visualization components own scoped `--ea-*` and `--ve-*` tokens.

| Role | Light value | Usage |
|---|---|---|
| Ink | `#102735` | Primary text and sidebar |
| Muted text | `#5d6e78` | Supporting descriptions |
| Accent | `#087f78` | Primary actions and selected state |
| Soft accent | `#dff2ee` | Positive/selected contextual surfaces |
| Canvas | `#f5f7f8` | Application background |
| Surface | `#ffffff` | Reading and input panels |

Dark mode overrides semantic roles; it does not invert data colors. Use color to communicate state or data, and accompany it with text, symbols, or shape.

Use the locally bundled **Noto Sans Thai** in weights 400–700. Do not depend on a remote font service. Page titles are 22–31 px; body text is 13–16 px; numerical values use tabular figures. Small metadata must remain supplementary. Never shrink a chart to the point that its labels become unreadable.

Use a 4 px spacing base, 16–28 px panel padding, 12 px major panel rounding, and restrained tonal layering. Dividers are secondary; prefer space and background changes. Reserve saturated error colors for actual errors and safety-related findings.

## Responsive shell and interaction

- Desktop: 264 px navy navigation and a 78 px top bar; content can grow to 1680 px.
- Below 1024 px: modal navigation drawer with initial focus, focus containment, Escape dismissal, and focus restoration.
- Mobile: 16 px page gutters, stacked actions, and 16 px case input text.
- The skip link focuses the main region while retaining the active route.
- Explainability tabs support Arrow Left/Right, Home/End, active tab focus, and bookmarkable routes.
- Every interactive control has a visible focus state. Ordinary metric tiles are noninteractive unless they perform an action.
- Respect reduced-motion preferences. Do not use animation as a prerequisite for reading results.

## Analytical graphics

The Evidence Atlas is intentionally more expansive than the surrounding UI. Its navy stage uses a shared measurement inspector, direct labels, explicit scales, a keyboard-accessible system legend, and a table of the same measured values.

- **Parallel coordinates:** compare several bounded metrics on matching 0–1 axes; missing observations break the line.
- **Paired dumbbell:** show recorded Baseline/H2L differences on a common scale. This is descriptive comparison, not a significance test.
- **Raincloud distribution:** show real case observations, quartiles, median, and explicitly labelled KDE density. Do not present KDE as a confidence interval.
- **Pareto frontier:** compare recorded quality and latency with stated units and explicit dominance rules.
- Retain heatmaps, detailed metric exploration, CSV export, and access to the legacy report.
- Use horizontal scrolling for a graph that cannot retain readable labels on a narrow screen. The document itself must not overflow horizontally.
- Never create observations, fill missing measurements with zero, mix Top-K cutoffs, or manufacture uncertainty. Values without a measurement are `—`.

## Honest status and provenance

Runtime readiness and research artifact freshness are different states. A working model does not make an old benchmark current. Keep stale/missing artifact warnings visible, and record actual fallback/degradation in case responses.

The current authentication flow is explicitly a **local demonstration**, not a production identity or external OAuth service. Do not imply that its session protects the FastAPI endpoints. Keep this limitation visible at sign-in and in the audit report.

## Verification

Use frontend lint/build, numerical adapter tests, API contract/regression tests, real HTTP strategy/Top-K checks, and rendered browser workflows. Verify both desktop and mobile, actual graph labels and selection states, keyboard navigation, errors, and downloads. Record evidence and remaining limitations in `docs/WEB_SYSTEM_AUDIT.md`.
