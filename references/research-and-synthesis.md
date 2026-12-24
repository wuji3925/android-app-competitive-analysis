# Product Research And Experience Synthesis

Use these optional lenses for step A research design or [step B](comparison.md) analysis. For B, only use materials pinned in the input packages. Do not browse, contact anyone or operate a device. Keep observed facts, user-impact interpretation, likely causes, and recommendations separate.

## Contents

- Research brief, modes, and source triangulation
- User/task model and task journeys
- Experience, visual, and content review lenses
- Atomic findings, severity, confidence, and root causes
- Competitive synthesis and recommendations
- Decision-ready output

## Research Brief

For deep exploration, record the decision brief in the project or its research notes.

| Field | Content |
|---|---|
| Decision to support | What decision this analysis should improve |
| Product positioning | What value the app appears to promise |
| Primary users | Segment, role, experience level, access state |
| Context | Where, when, device/network, urgency, social/privacy setting |
| Jobs/tasks | What users are trying to accomplish and why |
| Success signals | Observable task completion, clarity, confidence, efficiency, recovery |
| Research questions | 3-7 answerable questions |
| Hypotheses | Expected strengths, weaknesses, differentiators; label as assumptions |
| Scope/exclusions | Roles, regions, states, sensitive actions, data not available |
| Comparison basis | Equivalent task, state, role, version, device conditions |

Prefer questions that lead to decisions, such as:

- Can a new user understand the value and reach the primary task without prior knowledge?
- Where does the user hesitate, lose context, or lack confidence before commitment?
- Does the app close the task after submission, including status, recovery, and support?
- Which competitor pattern solves the same user problem better, and is it transferable?

Avoid vague questions such as “Is the app good?”

## Analysis Modes

Choose one primary mode and record it in the brief:

| Mode | Primary outcome |
|---|---|
| Full teardown | Converged feature coverage, primary journeys, findings, and opportunities |
| Task audit | Deep evidence for one job across entry, completion, recovery, and follow-up |
| Comparative benchmark | Equivalent-task comparison with transferable patterns and tradeoffs |
| Version review | Feature/experience delta, implemented optimizations, regressions, and evolution inventories |
| Visual/content review | Multimodal hierarchy, component/state, copy, trust, and accessibility-risk findings |
| Quick diagnosis | Small evidence set, highest-signal findings, explicit not-covered scope |

`Full teardown` remains the default for whole-app competitive analysis. A focused mode does not justify claims about untested areas.

## Source Triangulation

Use multiple sources when available and keep their authority distinct:

| Source | Appropriate use |
|---|---|
| Device behavior and captured evidence | What the tested app/version/account actually did |
| System/package evidence | Version, package, permissions, activity, installation facts |
| Official store listing/release notes/help/policies | Intended positioning, declared changes, documented rules |
| Public reviews/forums/social posts | Discovery of possible pain points or vocabulary, not prevalence or verified behavior |
| Analyst inference | Hypothesis or interpretation that requires explicit confidence/validation |

Record source, URL/file, publication or capture date, app version when known, and access limitations. Return release-note claims to step A for safe verification. Never infer frequency, market share, satisfaction, or “users generally think” from a few public comments.

## User And Task Model

For each primary user segment, record:

- Trigger and motivation.
- Desired outcome, not merely the button they want to tap.
- Knowledge and confidence level.
- Constraints: time, attention, permissions, money, connectivity, safety, privacy.
- Alternatives and switching cost.
- Failure consequence.

Prioritize 1-3 primary jobs. Secondary roles and edge cases remain in the coverage ledger, but should not dilute the main experience narrative.

## Task Journey

Document each journey with the following fields.

| Stage | User goal/question | Entry/action | UI response | Friction/delight | Emotion signal | Evidence | Finding ID |
|---|---|---|---|---|---|---|---|

Use these stages when relevant:

1. Trigger/context.
2. Entry/discovery.
3. Comprehension and option comparison.
4. Decision and commitment.
5. Input/action.
6. Waiting/system processing.
7. Outcome and status understanding.
8. Error recovery/support.
9. Follow-up, retention, or repeat use.

Infer emotion conservatively from observable signals such as uncertainty-inducing copy, repeated confirmation, reassuring feedback, or unresolved status. Do not claim a real user's emotion was measured.

## Experience Review Lenses

Apply relevant lenses to each primary task and important page/state:

| Lens | Inspect |
|---|---|
| Value and relevance | Is the value proposition clear for this user/context? |
| Discoverability | Can users find the entry and recognize what it does? |
| Comprehension | Labels, concepts, instructions, price/rules, status meaning |
| Effort and efficiency | Steps, repeated input, memory burden, unnecessary choices |
| Feedback and control | Immediate response, progress, cancellation, undo, back behavior |
| Error prevention/recovery | Validation, safe defaults, recovery path, retained input |
| Trust and privacy | Source, price, commitments, permissions, data use, risk explanation |
| Consistency | Navigation, components, terminology, behavior across states |
| Accessibility | Contrast cues, text scaling risk, target size, focus/order cues, alternatives |
| Performance perception | Loading feedback, skeletons, latency tolerance, continuity |
| Emotional progression | Confidence, urgency, reassurance, confusion, loss of control |

Do not claim standards compliance without measurement or an accessibility audit. Phrase screenshot-based accessibility findings as heuristic risks and record what was or was not measured.

## Multimodal Visual And Content Review

Do not treat UI XML as a substitute for seeing the interface. Inspect screenshots or recordings for:

- First-attention target and whether it matches the page's main task.
- Information hierarchy: title, key facts, primary/secondary actions, supporting detail.
- Density, grouping, alignment, whitespace, scannability, and visual competition.
- Primary CTA prominence and separation from risky/destructive actions.
- State visibility: selected, disabled, loading, success, failure, empty, permission denied.
- Overlay, keyboard, bottom-sheet, system-bar, and small-screen occlusion.
- Long labels, dynamic values, localization, text wrapping, and truncation.
- Image usefulness: does media reveal the actual product/place/state or merely decorate?
- Content voice: specificity, actionability, consistency, reassurance, pressure, ambiguity.

For comparisons, place equivalent states side by side in the evidence index or a comparison section. Match task, role, content type, and state before judging hierarchy. If only one screenshot exists, limit conclusions to that state.

Use OCR as fallback for text absent from UI XML, but visually verify important strings. Do not invent exact color values, spacing, target sizes, durations, or contrast ratios unless measured.

## Atomic Findings

Create `体验发现清单.md`. Use one row per distinct issue, strength, or pattern:

| 发现编号 | 功能编号 | 用户/任务 | 阶段 | 类型 | 观察事实 | 用户/业务影响 | 严重度 | 置信度 | 可能根因 | 证据 | 建议方向 | 责任侧 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|

Finding types: `亮点`, `问题`, `差异`, `机会`, `版本变化`, `待验证`.

Write each finding in four layers:

1. Observation: what happened or is visibly present.
2. Impact: why it matters for a named user/task.
3. Interpretation: likely cause or product implication, labeled as inference.
4. Direction: proposed change or transferable principle.

Avoid generic statements such as “体验较差”, “页面美观”, or “可以优化”.

## Severity And Confidence

Severity describes observed/potential impact:

| Level | Meaning |
|---|---|
| S4 Critical | Safety, privacy, legal, irreversible loss, or core task impossible |
| S3 High | Core task fails or major users are likely to abandon/make a harmful error |
| S2 Medium | Task completes with meaningful confusion, delay, rework, or trust loss |
| S1 Low | Local friction, clarity, consistency, or polish issue with limited task impact |
| S0 Note | Neutral fact, positive pattern, or observation without a problem claim |

Confidence describes evidence strength:

| Level | Meaning |
|---|---|
| High | Reproduced behavior with direct screenshot/UI/system evidence |
| Medium | One observed instance or strong before/after evidence with limited states |
| Low | Static cue, incomplete path, role mismatch, or inference requiring validation |

Severity is not roadmap priority. Priority also considers frequency, strategic value, reach, effort, dependencies, and risk. Do not invent usage frequency or business impact without data; mark them unknown or use explicit assumptions.

## Root Causes And Themes

After atomic findings, cluster repeated symptoms into themes such as:

- Information architecture does not follow the primary job.
- Business rules appear too late.
- Status language reflects internal systems rather than user questions.
- Conversion pressure weakens trust.
- Cross-module ownership creates inconsistent terminology or recovery.

Only call something a root cause when multiple observations support it. Otherwise use “possible cause”. Link every theme back to finding IDs.

## Competitive Synthesis

Compare equivalent tasks rather than isolated screens. For each notable competitor pattern classify:

- `Transfer`: user problem, positioning, dependencies, and risks closely match; the principle can transfer.
- `Adapt`: useful principle, but interaction/content/operations must change for the target product.
- `Avoid`: conflicts with target users, trust, brand, regulation, capability, or creates new cost/risk.

Record pattern, solved user problem, evidence, prerequisites, tradeoffs, target-product fit, and classification. Prefer transferring principles over copying layouts.

## Opportunity And Recommendation Format

Turn findings into opportunity statements before solutions:

```text
For <user> in <context>, improve <task/outcome> by addressing <evidenced barrier>,
so that <observable success signal> improves.
```

Then propose recommendations with:

- Affected page/path and finding IDs.
- User problem and observed evidence.
- Design/product/content/operations/engineering direction.
- Expected behavior and key states, including error/recovery.
- Dependencies and risks.
- Proposed success signal or metric.
- Priority and confidence.

Offer multiple approaches only when they represent meaningful tradeoffs. Do not prescribe a UI component before explaining the user problem.

## Decision-Ready Output

Structure the deep report for layered reading:

1. Executive summary: positioning, primary job, coverage, up to three decision-relevant findings, top opportunities.
2. Research brief and limitations.
3. IA and feature inventories.
4. Primary task journeys.
5. Atomic findings and evidence.
6. Competitive patterns and transferability.
7. Opportunity themes and recommendations.
8. Version evolution when applicable.
9. Evidence gallery, coverage ledger, and user continuation list.

Keep facts reusable: feature inventories and finding tables should remain understandable without reading the entire narrative report.

Tailor the top layer to the audience while preserving shared evidence:

- Leadership/strategy: positioning, primary job, differentiation, major risks, opportunity themes.
- Product/design: journeys, atomic findings, states, tradeoffs, recommendations.
- Content/operations: terminology, guidance, campaigns, service closure, moderation/support implications.
- Engineering/QA: reproducible paths, state conditions, failure/recovery, performance and evidence files.
