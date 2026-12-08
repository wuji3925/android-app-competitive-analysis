---
name: android-app-competitive-analysis
description: "Use this platform-neutral Agent Skill to connect to and operate an Android phone or emulator for evidence-backed mobile app competitive analysis: research framing, coverage-driven walkthroughs, multimodal screenshot/UI analysis, feature maps, task journeys, UX findings, cross-app and cross-version comparisons, product opportunities, optimization recommendations, and knowledge-base updates. It maintains version and evolution inventories, distinguishes observation from inference, safely recovers at sensitive boundaries, and persists checkpoints for resume after interruption. Works with Codex, Claude Code, ChatGPT, and other tool-using agents, with human-assisted fallback. Applies broadly to consumer and business Android apps, including first-time analysis, app-update analysis, and longitudinal product evolution."
---

# Android App Competitive Analysis

## Purpose

Use an Android phone or emulator as a reusable app-research workbench. Drive the target app through ADB, screenshots, UI dumps, recordings, and careful exploration; then convert the evidence into a structured feature map, UX findings, competitive comparison, and actionable recommendations.

This skill follows the portable `SKILL.md` convention. Do not assume a specific agent product, tool name, or UI. Treat shell execution, image inspection, file reading/writing, and user interaction as capabilities that may have different names on each platform.

Default to a **general app analysis workflow**. Add an industry profile only after identifying the app type. Automotive, ecommerce, content/community, finance, local services, and enterprise apps all share the same evidence and documentation workflow; they differ in the specialized paths to inspect.

## Automotive project entry

For work in the automotive research project, select the task from [its project index](projects/automotive/README.md) before using the general preflight, task template or completion checklist below. If running from a standalone copy of the automotive workspace, use its local `README.md` and `汽车App竞品分析需求架构.md`.

- Task A studies one app and can finish independently. Apply device preflight and the walkthrough protocols to live collection. For a historical import, document provenance, visible content and missing conditions; freeze the scoped package with its coverage status.
- Task B reads the selected package revisions offline. Return evidence gaps to A and compare supported dimensions. Use the project deliverables and coverage definitions. The generic device capability modes describe collection conditions only.

## Operating Principles

1. **Evidence first**: label conclusions as tested, system evidence, strong inference, pending validation, or not covered.
2. **Systematic coverage**: combine breadth-first navigation mapping with task-focused deep dives.
3. **Reusable classification**: keep fields, categories, and naming stable across comparable apps.
4. **Actionable recommendations**: tie every suggestion to a page, path, interaction, copy, hierarchy, flow rule, or state feedback.
5. **Privacy and safety**: do not submit payments, orders, reports, real service requests, profile changes, financial trades, vehicle controls, medical/government applications, or any other high-risk action. Do not expose private data such as phone numbers, ID numbers, plates, VINs, addresses, order numbers, health records, or assets.
6. **Traceable archive**: use one stable feature ID across the feature inventory, evidence filenames, gallery, reports, and comparisons. Keep every app in its own directory and every test run in a dated session directory.
7. **Single-run closure**: keep discovering and executing features until every discovered item reaches an explicit terminal status. A sensitive or unavailable step must not stop unrelated exploration.
8. **Durable resumability**: persist execution state outside the conversation. After an interruption, resume only when the user requests it, validate environment drift, and continue from the first unfinished ledger item without repeating completed work.
9. **Version-visible evolution**: maintain both an app-level evolution inventory and a version-specific inventory. Reuse stable feature IDs so either the current version or the app's history can be understood without reconstructing it from reports.
10. **Question-led research**: define users, tasks, hypotheses, and decision needs before exploration. Collect evidence to answer research questions, not merely to accumulate screenshots.
11. **Experience synthesis**: analyze functional truth, task usability, visual/content quality, trust, accessibility, and emotional progression; convert atomic findings into prioritized product opportunities without overstating inference.

## Runtime Requirements And Capability Check

Before operating the app, determine which execution level is available:

| Level | Required capabilities | Allowed claim |
|---|---|---|
| A: agent-operated | Shell access, working ADB, authorized device/emulator, screenshot/UI dump collection, image or XML inspection, file output | Full device-based analysis within tested scope |
| B: human-assisted | User can run ADB or operate the phone and return screenshots, recordings, XML, or command output | Evidence-backed analysis of supplied evidence; clearly mark human-operated steps |
| C: static-only | App-store material, APK metadata/static files, existing screenshots, documents, or prior evidence only | Static review or desk research; never call it a real-device experience test |

Minimum conditions for Level A:

- A host computer with Android Platform Tools installed and `adb` available on `PATH`.
- One Android phone with USB debugging enabled and the host authorized, or a booted emulator visible in `adb devices`.
- The target app installed, launchable, and legally available for the intended analysis.
- A test account and role when the relevant flow requires login; never request secrets in plain text when the platform offers a secure input method.
- Permission to run shell commands, save evidence files, and inspect screenshots or UI XML.
- Enough free storage and a stable USB/network connection for screenshots, UI dumps, and recordings.

Helpful but optional capabilities:

- Image understanding for visual hierarchy, layout, and state review.
- XML parsing/search for `uiautomator` dumps.
- OCR when UI XML is incomplete, including WebView, canvas, game, map, or video surfaces.
- Screen mirroring/manual control for flows that coordinate poorly with coordinate taps.
- Network throttling, log access, or static APK inspection when explicitly authorized.

Run a preflight before analysis:

```bash
command -v adb
adb version
adb devices -l
adb shell getprop ro.product.model
adb shell getprop ro.build.version.release
adb shell wm size
```

If a condition fails, diagnose it briefly, choose the highest valid execution level, and record the limitation. Do not invent unavailable tool results. Read `references/agent-compatibility.md` when installing or adapting this skill for a specific agent platform.

## Start By Choosing The Work Mode

Inspect the current project before creating files:

- If `竞品分析/README.md` exists, read it and follow the existing directory, naming, and completed-app table.
- If `_单App拆解模板.md` exists, follow its archive structure. If the template is industry-specific and the current app belongs to another domain, preserve the structure but adapt the section names to the current app profile.
- If there is no existing project structure, create one root directory per app under `竞品知识库/<App名称>/`; never mix evidence from different apps in one directory.
- If the user only asks for a quick diagnosis, still provide evidence paths and not-covered notes.

Read `references/evidence-archive.md` before creating app directories or capturing evidence. Follow its required directory tree, feature-ID rules, phone-album path, and visual index format. Existing project conventions may rename top-level documents, but must preserve the same traceability and per-app separation.

Read `references/single-run-completion.md` before the breadth scan. Use its coverage queue, discovery-convergence rule, sensitive-boundary recovery protocol, and completion gate. The default objective is to finish the broadest safely reachable analysis in one run, not to stop after documenting a few representative flows.

Read `references/resume-protocol.md` before starting or resuming a session. If the user asks to continue an interrupted analysis, locate the latest incomplete session for that app and follow the resume protocol before creating any new queue or evidence batch.

Read `references/version-evolution.md` whenever the app already has a prior analyzed version, the installed version changed, or the user requests update analysis. Maintain both required inventories and distinguish evidence-backed product optimizations from analyst recommendations.

Read `references/research-and-synthesis.md` for every deep analysis or comparison. Use its research brief, task-journey model, multimodal review lenses, finding schema, severity/confidence scales, and opportunity synthesis. For a quick diagnosis, use a reduced brief but keep the same evidence discipline.

Read `references/task-prompt-template.md` when interpreting a structured task request or preparing a reusable launch prompt. Normalize the request into its intake fields, resolve discoverable unknowns during preflight, and preserve the current workflow, evidence naming, dual inventories, and resume rules rather than relying on obsolete stage numbers or directory conventions.

Collect or infer these before analysis:

| Item | Preferred source |
|---|---|
| App name and package | User, launcher, `adb shell pm list packages`, APK metadata |
| Version and channel | `dumpsys package`, in-app About page, app store listing |
| Device and OS | `getprop`, `wm size`, screenshot dimensions |
| Account and role state | UI observation: logged out, logged in, new user, returning user, member, merchant, creator, owner, admin |
| Industry profile | Pick one primary profile and at most 1-2 secondary profiles |
| Risk boundary | List actions to inspect but not submit |
| Output location | Existing project first, then user-provided path, then default knowledge base |
| Decision to support | Product strategy, redesign, parity check, roadmap, version review, or another explicit decision |
| Target users and jobs | Primary segment, context, motivation, desired outcome, and major constraints |
| Research questions | 3-7 questions the analysis must answer |
| Success signals | Observable evidence of task completion, confidence, efficiency, trust, or recovery |
| Analysis mode | Full teardown, task audit, comparative benchmark, version review, visual/content review, or quick diagnosis |
| Test type | First full analysis, same-version continuation, or new-version review |
| UI extraction status | `uiautomator`/control-tree availability, screenshot/image inspection, OCR fallback |
| Focus modules | Modules requiring deeper coverage without reducing baseline scope unless explicitly requested |
| Coverage contract | Full/sampled scope, required states/roles, exception and boundary samples |
| Knowledge-base root | Existing shared root and canonical app directory name |
| Required deliverables | Files and comparison indexes that must be updated on disk |

Default to `Full teardown` when the user asks to analyze or deconstruct the whole app. Narrow the scope only when the user requests a focused mode or access limitations require it. Only ask the user when package, credentials, risk boundary, required manual action, or output location cannot be discovered safely.

Do not require a separately enabled third-party accessibility service merely to claim UI-tree access. Test the actual extraction path with `uiautomator dump`; if the dump is missing, sparse, stale, or dominated by WebView/canvas content, record UI extraction as limited and combine screenshots, OCR, recordings, and human-assisted observation. Never report full control-tree coverage from the user's stated permission alone.

## ADB Evidence Workflow

Validate the connection:

```bash
adb devices
adb shell wm size
adb shell getprop ro.product.model
adb shell getprop ro.build.version.release
adb shell pm list packages | rg -i "<keyword>"
adb shell dumpsys package <package> | rg -n "versionName|versionCode|firstInstallTime|lastUpdateTime"
```

Use these operations as needed:

```bash
adb shell monkey -p <package> 1
adb shell input tap <x> <y>
adb shell input swipe <x1> <y1> <x2> <y2> <duration_ms>
adb shell input text "<text>"
adb shell input keyevent BACK
adb shell mkdir -p "/sdcard/Pictures/AppCompetitiveAnalysis/<app-slug>/<session-id>"
adb shell screencap -p "/sdcard/Pictures/AppCompetitiveAnalysis/<app-slug>/<session-id>/<feature-id>_<seq>_<page>_<state>.png"
adb pull "/sdcard/Pictures/AppCompetitiveAnalysis/<app-slug>/<session-id>/<feature-id>_<seq>_<page>_<state>.png" "<app_dir>/evidence/<session-id>/screenshots/"
adb shell am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d "file:///sdcard/Pictures/AppCompetitiveAnalysis/<app-slug>/<session-id>/<feature-id>_<seq>_<page>_<state>.png"
adb shell uiautomator dump /sdcard/window.xml
adb pull /sdcard/window.xml "<app_dir>/evidence/<session-id>/ui-dumps/<feature-id>_<seq>_<page>_<state>.xml"
adb shell screenrecord /sdcard/<name>.mp4
adb pull /sdcard/<name>.mp4 "<app_dir>/evidence/<session-id>/recordings/<feature-id>_<seq>_<flow>.mp4"
```

Evidence naming:

- Assign feature IDs before or during the breadth scan. Use the same ID in the version inventory, evolution inventory, and every related artifact, such as `SEA-03_02_搜索结果_空状态.png` and `SEA-03_02_搜索结果_空状态.xml`.
- Pair screenshots and UI dumps with the same feature ID, sequence, page, and state.
- Keep capture depth in inventory metadata or the evidence index; do not split evidence into ambiguous `deep-*` directories.
- Name files by page/state, not by private data.
- Save device screenshots under `/sdcard/Pictures/AppCompetitiveAnalysis/<app-slug>/<session-id>/` and trigger media scanning so the session appears as an organized album/folder in gallery apps that honor Android media folders.
- If a screenshot contains private data, delete, crop, or redact it; keep only the mechanism conclusion in the document.

Evidence labels:

| Label | Use when |
|---|---|
| Tested | Completed on device/emulator with screenshot or UI dump |
| System evidence | Proven by `dumpsys`, package info, logs, routes, or static APK evidence |
| Strong inference | Clear UI/module/copy signal exists, but the full action was not completed |
| Pending validation | Requires account role, remote config, permission, real submission, or external service |
| Not covered | Stopped for payment, privacy, finance, healthcare, government, safety, risk-control, or missing login reasons |

## Industry Profiles

Read `references/industry-profiles.md` after choosing the app type, or whenever the user asks for a domain-specific comparison. Use only the relevant profile(s); do not mechanically apply every industry checklist.

## Six-Stage Workflow

### Stage 0: Preparation And Boundaries

Record app name, package, version, device, OS, date, account/role state, selected industry profile, screenshot/recording permission, network/permission test scope, and high-risk actions that will not be submitted.

Normalize the task intake: resolve version/package/device facts through ADB when unknown; confirm the canonical app directory; record test type, focus modules, coverage contract, UI extraction result, account-state matrix, risk boundaries, knowledge-base root, and required deliverables. Preserve unresolved placeholders as explicit `待确认`, not literal folder names.

Create `研究简报.md` using `references/research-and-synthesis.md`. Record the decision to support, known audience, primary jobs/tasks, competitor hypotheses, research questions, success signals, scope, and assumptions. When the user has not specified these, infer a practical draft from app positioning and visible evidence, label it as an assumption, and continue instead of blocking routine exploration.

Create or reuse the app directory, create a session ID such as `20260713_v8.2.0_logged-in`, and initialize a feature codebook. Reuse an existing feature ID for the same function across versions; allocate a new ID only for a genuinely new function.

Initialize `coverage-ledger.csv` and `用户补充体验清单.md` from `references/single-run-completion.md`. Add every discovered feature, state variant, role gate, and sensitive boundary to the ledger as soon as it appears. Do not rely on memory or a narrative report as the execution queue.

Initialize `resume-state.json` and `断点续体验.md` from `references/resume-protocol.md`. Checkpoint after each ledger-row update, before entering a sensitive/multi-step flow, after recovering to a stable page, and before final report generation. Store no passwords, tokens, personal identifiers, payment data, or private screen text in checkpoint files.

If only static APK analysis or no-device analysis is possible, state that limitation and do not describe the result as real user experience.

### Stage 1: Breadth-First IA Scan

Traverse all primary entry points:

- Cold start, splash ads, popups, permissions, login gates, onboarding.
- Bottom tabs, top tabs, drawers, sidebars, floating actions, search, messages, scan, support, profile.
- Home modules, recommendation blocks, campaign placements, primary CTAs, personalized entries.
- Key `Profile/Me/Settings` second-level pages: account, security, privacy, notifications, permissions, about, help, feedback.
- Capture at least the first screen of each primary page; capture key scroll states for long pages.
- Produce a text IA tree with levels, main tasks, and key CTAs.
- Separate product navigation from user-task structure: map which entries support acquisition, activation, core value, retention/service, monetization, trust/safety, and account management.
- Update the research brief when exploration disproves the initial positioning, user, or task hypothesis.
- Perform at least two discovery passes: the first maps all visible primary/secondary entries; the second revisits changed tabs, profile/settings, scroll tails, overlays, and newly exposed entries. Continue discovery until a complete pass adds no new feature IDs or entry paths, or record the external condition that prevents convergence.
- After each pass, merge new entries into the coverage ledger and prioritize untested items. Do not begin final reporting while untriaged entries remain.

### Stage 2: General Core-Task Deep Dive

For each feature/module, record: feature name, entry path, steps, state condition, observed behavior, latency/failure, evidence file, evidence label, initial judgment, and not-covered reason.

For each primary task, maintain `任务旅程.md`: trigger/context, entry, comprehension, decision, action, waiting, outcome, recovery, and follow-up. At each stage record user question, UI response, friction/delight, emotion signal, and evidence. Measure steps or time only when actually counted; do not manufacture precision.

Cover these for most apps:

- Startup and onboarding.
- Account, identity, login/logout, account security, account deletion entry.
- Home, navigation, information hierarchy, return logic.
- Search, discovery, filters, sorting, recommendations, empty results.
- The 1-3 most important user tasks from entry to the final safe step before submission.
- Detail/conversion pages: information structure, CTAs, favorite/share, related recommendations, pre-submit confirmation.
- Status lifecycle: orders, tasks, content, applications, reservations, tickets, workflows.
- Messages and notifications: system, transactional/service, private message, marketing push, landing page.
- Support: FAQ, live support, phone, feedback, tickets, complaints/reports.
- Commercialization and benefits: membership, points, discounts, subscriptions, ads, paywalls, benefit explanation.
- Settings and privacy: notifications, permissions, privacy policy, personalization toggles, data management.
- Error states: permission denial, empty states, loading failure, interrupted flow, duplicate submission, weak/offline network.

Inspect screenshots and UI evidence with the lenses in `references/research-and-synthesis.md`: discoverability, comprehension, effort, feedback/control, consistency, visual hierarchy, content/copy, trust/privacy, accessibility, performance perception, and emotional progression. UI XML proves structure and text; screenshots/recordings prove visual hierarchy and dynamic feedback. Use both when available.

Process the coverage ledger to exhaustion. After each feature attempt, set one terminal status: `Tested`, `Boundary reached`, `Blocked by dependency`, or `Not applicable`. `Pending` and `Discovered` are working states and cannot remain at delivery without an explicit blocker and user handoff.

Write a durable checkpoint before switching to the next ledger row. The checkpoint must name the completed item, next item, stable resume path, expected page cues, evidence already saved, and any cleanup/recovery still required. Do not depend on conversation history for continuation.

When a flow reaches payment, order submission, publishing, identity submission, vehicle control, emergency service, destructive modification, or another sensitive action, follow the sensitive-boundary protocol in `references/single-run-completion.md`: capture the last safe screen, record the exact action not taken and step number, cancel/back out, verify whether any draft/order/state change was created, restore a stable entry point, and continue with the next ledger item. Do not stop the whole run or repeatedly ask for permission when the safe default is to cancel.

### Stage 3: Profile-Specific Deep Dive

Use `references/industry-profiles.md` and inspect only the profile(s) that match the app. Examples:

- Ecommerce apps: product, cart, promotion, address, payment-precheck, order, logistics, after-sales.
- Content/community apps: feeds, creation, interaction, creator center, moderation and reporting.
- Local service apps: location, POI, store filters, booking, packages, check-in, cancellation.
- Travel/delivery/map apps: origin/destination, route, ETA, dispatch, tracking, cancellation, safety.
- Finance apps: KYC, risk disclosure, assets, bills, confirmation, contract, sensitive-operation protection.
- Automotive apps: vehicle models, test drive, dealer/advisor, order delivery, vehicle-control entry, charging/maintenance, roadside assistance, owner community, service messages.

### Stage 4: State And Boundary Checks

Explicitly check or explain why you cannot check:

- Logged out vs logged in.
- New user vs returning user.
- Ordinary user vs member/merchant/creator/admin/owner or other roles.
- Data-present vs empty states.
- Permission accepted vs denied.
- Normal network vs network failure.
- Back button, app backgrounding, lock screen, and relaunch during a flow.
- City, store, category, vehicle model, course, institution, organization, or role differences where relevant. Mark full coverage vs sample coverage.

For a full teardown, cover logged-out and available logged-in states by default. If login or a role is unavailable, test the gate, record the dependency, continue all reachable work, and add the missing state to the user continuation list. Cover at least one safely reproducible exception or boundary example for each relevant core task category; do not force destructive, paid, private, or externally impactful actions to satisfy a quota.

Treat a different state or role as a separate ledger row when it materially changes entries, information, or actions. Sample representative content within one state, but do not claim full role/region/config coverage when only one sample was available.

### Stage 5: Feature Inventories And Single-App Document

Build the version-specific inventory before writing conclusions. Feature ID is the primary key for evidence and documents:

| 功能编号 | 一级分类 | 二级分类 | 功能点 | 入口路径 | 状态条件 | 覆盖状态 | 证据等级 | 证据文件 | 一句话描述 |
|---|---|---|---|---|---|---|---|---|---|

Write it to `versions/<version>/功能清单.md`. It must describe only the functions present or observable in that version and clearly mark account/role/sample limitations.

Also maintain `功能清单_演进总表.md` at the app root. For every stable feature ID record current status, first-seen version, latest-change version, latest change type, latest evidence-backed optimization, and compact version history. Removed, merged, or replaced functions remain in the evolution inventory; never delete or recycle their IDs. Follow `references/version-evolution.md` for both schemas and update rules.

Default top-level categories:

- 启动与引导
- 账号身份
- 首页导航
- 搜索发现
- 核心业务流程
- 详情与转化
- 状态生命周期
- 消息触达
- 客服帮助
- 商业化与权益
- 设置隐私
- 异常与性能

Add domain categories from the selected industry profile. For example, automotive apps may add `潜客购车`, `订单交付`, `车主车控`, `补能维保`, `社区内容`, `商城权益`; ecommerce apps may add `商品`, `购物车`, `订单物流`, `售后`.

Suggested single-app document:

1. Basic info: app, package, version, device, OS, date, account/role state, profile, boundaries.
2. One-sentence positioning.
3. IA and full feature map.
4. Core flows named by profile, such as `搜索-详情-下单前确认`, `发布-互动-消息`, or `车型-试驾-顾问`.
5. Key page-by-page teardown.
6. State, permission, error, and interaction rules.
7. Experience conclusions: highlights, problems, and implications for the target product.
8. Screenshot index: sequence, page/state, file, observation.
9. Completion summary: discovered/tested/boundary/blocked/not-applicable counts, coverage denominator, and remaining user-only steps.
10. Research answers: answer each research question with evidence, confidence, and remaining uncertainty.

Maintain `体验发现清单.md` with atomic findings using stable finding IDs such as `FND-001`. Each finding must reference feature ID(s), user/task, observed fact, impact, severity, confidence, evidence, likely cause, and recommendation direction. Do not bury new factual findings only in prose.

The app-level `README.md` must be the visual entry point: include basic metadata, links to every generated document, session list, feature coverage summary, and an embedded screenshot gallery grouped by feature ID. Use relative image links so the archive remains visible after moving or publishing the directory.

Append the completed Final Self-Check to `测试记录.md`, with every item checked or paired with a concrete not-covered reason and user handoff. The app README must link all required deliverables and identify missing/partial files; do not treat a conversational summary as delivery.

If the project has an existing template, use it, but adapt industry-specific sections to the current app.

### Stage 6: Comparison, Recommendations, And Archive

Do not compare apps as simple yes/no checklists. Use stable dimensions:

- Product positioning.
- Information architecture.
- Path efficiency.
- Task closure.
- Information presentation.
- Trust and safety.
- Personalization and operations.
- Performance and stability.
- Differentiation and transferable patterns.
- Primary-job completion and state recovery.
- Visual hierarchy, content clarity, accessibility, and emotional confidence.

Functional comparison table:

| 功能点 | App A 表现 | App B 表现 | 差距/亮点 | 对目标产品的启发 | 优先级 | 证据 |
|---|---|---|---|---|---|---|

Recommendations must include page/path, observed issue, evidence, proposed change, implementation direction, expected impact, dependencies/pending validation, and priority:

- P0: affects core conversion, safety, privacy, or legal/compliance trust.
- P1: affects high-frequency efficiency or key service experience.
- P2: affects perception, content operations, or long-term polish.

Keep severity, confidence, and roadmap priority separate. A severe issue may have low confidence; a low-severity pattern may still be a strategic differentiator. Use `references/research-and-synthesis.md` to score findings and classify competitor patterns as `Transfer`, `Adapt`, or `Avoid` based on target-user fit, product positioning, dependencies, and risk.

Finish with a synthesis rather than a screenshot summary:

- Product positioning and primary job.
- End-to-end journey strengths and breakdowns.
- 3-7 highest-signal findings with severity/confidence.
- Root-cause themes across multiple pages or features.
- Competitive patterns worth transferring, adapting, or avoiding.
- Opportunity areas and concrete recommendations by product/design/content/operations/engineering owner.
- Suggested success signals or measurements, clearly marked as proposed metrics when no analytics data exists.

For an existing project, update:

- `竞品分析/<App名称>/README.md`
- `竞品分析/<App名称>/深度体验分析.md`
- `竞品分析/<App名称>/研究简报.md`, `任务旅程.md`, and `体验发现清单.md`.
- `竞品分析/<App名称>/功能清单_演进总表.md` and feature codebook.
- `竞品分析/<App名称>/versions/<version>/功能清单.md` for the analyzed version.
- `竞品分析/<App名称>/evidence/<session-id>/` and its evidence index/gallery.
- `竞品分析/<App名称>/evidence/<session-id>/coverage-ledger.csv` and `用户补充体验清单.md`.
- `竞品分析/<App名称>/evidence/<session-id>/resume-state.json` and `断点续体验.md` until the session is complete.
- `竞品分析/README.md` completed-app table.
- `竞品分析/竞品横向对比.md`
- `竞品分析/深度洞察与机会点.md` when the new evidence changes strategic conclusions.

For repeat analysis of the same app:

- Do not create a parallel `App_版本号` directory.
- Keep one app root; create or update `versions/<version>/功能清单.md` and diff it against the nearest reliable prior version inventory.
- Update `功能清单_演进总表.md` for added, optimized, regressed, moved, renamed, merged, replaced, removed, unchanged, or unverified features.
- Record the exact source and target versions for each change. Call a change an optimization only when before/after evidence supports a user or business benefit; keep analyst recommendations in analysis documents, not in the optimization field.
- Preserve old screenshots and UI dumps; use new sequence or version prefixes.
- Preserve stable feature IDs and create a new session directory instead of mixing new evidence into an old session.
- Update version, date, device, account/role state, and full-vs-incremental test scope at the top.

## Final Self-Check

- [ ] Package, version, device, OS, date, account/role state, industry profile, and boundaries are recorded.
- [ ] All primary entries and key settings/profile second-level entries were inspected.
- [ ] General core tasks and relevant profile-specific tasks were covered.
- [ ] Not-covered features include reasons.
- [ ] Screenshots and UI dumps are paired and reproducible by path.
- [ ] Every artifact uses a feature ID that exists in the feature inventory.
- [ ] Each app and analysis session has its own logical directory; no cross-app evidence is mixed.
- [ ] Phone screenshots are stored in the app/session gallery folder and media scanning was attempted or the limitation is recorded.
- [ ] The app README and session evidence index provide working relative links and a visual screenshot gallery.
- [ ] Private data is removed, cropped, or redacted.
- [ ] Feature inventory fields stay consistent with existing competitors.
- [ ] Key judgments have evidence labels.
- [ ] Recommendations have path, issue, evidence, change, impact, priority, and dependencies.
- [ ] Existing project index, comparisons, and strategic insight files are updated when applicable.
- [ ] Limitations are explicitly marked as pending validation or not covered rather than presented as facts.
- [ ] Execution level (A/B/C), unavailable capabilities, and human-assisted steps are recorded.
- [ ] A full discovery pass completed without finding a new entry, or the convergence blocker is documented.
- [ ] No ledger row remains merely `Discovered` or `Pending`; every row has a terminal status and evidence or blocker.
- [ ] Sensitive boundaries record the exact return step, cancellation/recovery result, and next safe starting point.
- [ ] `用户补充体验清单.md` gives the user reproducible steps and a recording template for every user-only continuation.
- [ ] The latest checkpoint matches the ledger, names the next unfinished item, contains no secrets/private data, and is marked `complete` only after all completion gates pass.
- [ ] The analyzed version has a complete `versions/<version>/功能清单.md`, and the app-level evolution inventory reflects every evidenced change with source/target versions.
- [ ] Removed/merged/replaced functions remain traceable by stable ID, and product optimizations are not confused with analyst recommendations.
- [ ] Research questions are answered or explicitly unresolved; target users, tasks, assumptions, and decision context are visible.
- [ ] Primary journeys include comprehension, action, outcome, recovery, and emotional/visual/content observations rather than only page paths.
- [ ] Every key finding separates observation, impact, inference/root cause, severity, confidence, and recommendation.
- [ ] Cross-app judgments compare equivalent users/tasks/states or disclose mismatches; transferable patterns are not copied without fit analysis.
- [ ] Task intake fields, required deliverables, focus modules, UI extraction result, knowledge-base root, and account-state coverage are recorded.
- [ ] The complete self-check, including every exception, is appended to `测试记录.md`; the app README links every delivered file and marks partial/missing outputs.
