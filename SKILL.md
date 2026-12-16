---
name: android-app-competitive-analysis
description: "Explore Android apps on a device, resume walkthroughs, build evidence-backed feature and state maps from screenshots, audit coverage, or compare app experiences and versions offline. Includes automotive discovery and decision support. 适用于安卓 App 全景探索、竞品分析、历史材料建档与定点补证。"
---

# Android App Competitive Analysis

## Purpose

Map what an Android app lets people do using a permitted device, a supplied evidence archive or fixed research packages. Use only the evidence sources needed for the requested outcome.

This skill follows the portable `SKILL.md` convention. Do not assume a specific agent product, tool name, or UI. Treat shell execution, image inspection, file reading/writing, and user interaction as capabilities that may have different names on each platform.

Default to a **general app analysis workflow**. Add an industry profile only after identifying the app type. Automotive, ecommerce, content/community, finance, local services, and enterprise apps all share the same evidence and documentation workflow; they differ in the specialized paths to inspect.

## Automotive project entry

For work in the automotive research project, select the task from [its project index](projects/automotive/README.md) before using the general preflight, task template or completion checklist below. If running from a standalone copy of the automotive workspace, use its local `README.md` and `汽车App竞品分析需求架构.md`.

- Task A studies one app and can finish independently. Apply device preflight and the walkthrough protocols to live collection. For a historical import, document provenance, visible content and missing conditions; freeze the scoped package with its coverage status.
- Task B reads the selected package revisions offline. Return evidence gaps to A and compare supported dimensions. Use the project deliverables and coverage definitions. The generic device capability modes describe collection conditions only.

## Operating Principles

Choose the requested outcome first. Keep comparisons and decisions separate from the underlying observations.


Use the narrowest matching route. A full competitive study can combine these outcomes. A request for discovery, import, or evidence collection ends after that work.

1. **Discover and document one app.** Follow [App Discovery](references/discovery.md) for a live survey, scoped task, evidence import, or gap repair. For automotive discovery use the [industry candidates](references/automotive/functions.json) and [personas, states and journeys](references/automotive/scenarios.json). Initialize a private run or resume its existing queue. Treat every candidate as unconfirmed until observed. Combine actual navigation with reverse searches. Inspect hidden controls, run safe journeys, check relevant role/state variants, then independently review for omissions. Use the [offline helper](scripts/discovery.py) to audit the snapshot and generate a review browser. Never infer a path from screenshot order.
2. **Analyze.** For UX analysis, version comparison or cross-app comparison, use [research and synthesis](references/research-and-synthesis.md). Match user goal, object, outcome, role, state, platform, date and version. Keep product names alongside standard IDs. Classify each comparison as direct, limited to named dimensions, or unsupported. Compare strategy hypotheses, scope, structure, interaction layout and visual presentation where evidence permits. Separate observed facts, inferred impact and open questions. Cite the input revision and evidence IDs for each finding.
3. **Decide.** When recommendations are requested, use the designated primary app and decision question. If either is essential and missing, complete supported comparisons first and ask for the missing context. Give alternatives, trade-offs, priority, effort dependencies and a validation measure tied to each finding. Reassess choices when the primary app changes. Never assume a particular brand or invent uplift.

For automotive B, pin the supplied package revisions and work offline. Return missing conditions, feature, target and evidence requirements to A as a gap list. Do not touch the phone or change the inputs. If only raw material exists, label the missing package and do only the authorized preparation. Preserve the project's editable deck, comparison matrix and retest requirements. For an import, skip device setup. Device capability levels A/B/C only describe how evidence was acquired.

## Screenshot contract

For every new live screenshot, follow [the archive contract](references/evidence-archive.md) and use [screens.py](scripts/screens.py). On the owner's authorized account preserve the full App screen byte-for-byte. Only a confirmed floating message notification may be covered. Prefer recapture once it disappears. Do not hide App content, crop, resize or apply blanket privacy masks. Pause during secret input. Publication scope is separate. Never silently substitute a masked image for the research master. Record section, task, feature, branch, step, page, state, structural parent, actual previous capture and action at capture time. Check the linked map before delivery. Keep legacy IDs and frozen artifacts intact.

## Fieldwork and existing projects

- Use the active project's index and archive conventions. For live Android work, read [device prerequisites and ADB examples](references/walkthrough.md) and [evidence archive](references/evidence-archive.md). Verify the selected device, app, role and actual UI extraction. Distinguish agent-operated, human-assisted, and static evidence. Do not extrapolate to a different platform or version.
- Before any action, confirm the intended target and side effects. Only allow authorized read-only navigation and reversible local previews. Unknown actions stop. Hand identity, permissions and external writes to a human. Never submit a real order, payment, service request, publication, trade, medical/government application or vehicle command for research. Pause recording for sensitive input. Keep credentials out of artifacts and private originals out of shared outputs.
- For general full teardowns use [walkthrough procedures and self-check](references/walkthrough.md), [industry profiles](references/industry-profiles.md) and [coverage ledger](references/single-run-completion.md). For a quick diagnosis, cite the evidence and limits without requiring a full run. For interrupted work, [verify the checkpoint](references/resume-protocol.md) before retrying. Keep blocked branches separate and continue unrelated work.
- For updates follow [version evolution](references/version-evolution.md). Preserve earlier snapshots, stable feature IDs, per-version inventory and app-level history. Never overwrite frozen packages. For reusable prompts see [task templates](references/task-prompt-template.md). For another runtime see [agent compatibility](references/agent-compatibility.md).

## Final Self-Check

Apply only the selected scope's delivery contract. Verify relative links, evidence IDs, provenance, revisions, privacy, missing conditions and actionable next steps. Report numerators and denominators separately for disposition and verification. An empty queue cannot prove exhaustive coverage. Record actual validation and exceptions. General device studies append the detailed walkthrough checklist to the test record. Discovery uses its own two-review gate. Keep the project’s original metrics alongside the six operational diagnostics.
