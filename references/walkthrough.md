# General Android field checks

Use this optional checklist inside step A. Follow [preflight](agent-compatibility.md), [discovery](discovery.md), [record formats](operations.md) and [screenshot rules](evidence-archive.md). For step B go directly to [offline comparison](comparison.md).

Choose the actual device, package, version, role and safe endpoint. Record only authorized screens, excluding secret entry. If a permission dialog or system notification appears, isolate it and capture a clean frame in the same business state. Use a bridge or ADB only on the selected device. Never infer a safe target from coordinates alone.

## Breadth-First IA Scan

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

## General Core-Task Deep Dive

For each feature/module, record: feature name, entry path, steps, state condition, observed behavior, latency/failure, evidence file, evidence label, initial judgment, and not-covered reason.

For each primary task, document the journey in its record. trigger/context, entry, comprehension, decision, action, waiting, outcome, recovery, and follow-up. At each stage record user question, UI response, friction/delight, emotion signal, and evidence. Measure steps or time only when actually counted; do not manufacture precision.

Cover these for most apps:

- Startup and onboarding.
- Account, identity, login/logout, account security, account deletion entry.
- Home, navigation, information hierarchy, return logic.
- Search, discovery, filters, sorting, recommendations, empty results.
- All applicable core tasks from entry to the final safe step before submission.
- Detail/conversion pages: information structure, CTAs, favorite/share, related recommendations, pre-submit confirmation.
- Status lifecycle: orders, tasks, content, applications, reservations, tickets, workflows.
- Messages and notifications: system, transactional/service, private message, marketing push, landing page.
- Support: FAQ, live support, phone, feedback, tickets, complaints/reports.
- Commercialization and benefits: membership, points, discounts, subscriptions, ads, paywalls, benefit explanation.
- Settings and privacy: notifications, permissions, privacy policy, personalization toggles, data management.
- Error states: permission denial, empty states, loading failure, interrupted flow, duplicate submission, weak/offline network.

Inspect screenshots and UI evidence with the lenses in `references/research-and-synthesis.md`: discoverability, comprehension, effort, feedback/control, consistency, visual hierarchy, content/copy, trust/privacy, accessibility, performance perception, and emotional progression. UI XML can indicate exposed structure and text. Check hierarchy on current frames and dynamic feedback on a sequence. Use both when available.

Write a durable checkpoint before switching to the next ledger row. The checkpoint must name the completed item, next item, stable resume path, expected page cues, evidence already saved, and any cleanup/recovery still required. Do not depend on conversation history for continuation.

When a flow reaches payment, order submission, publishing, identity submission, vehicle control, emergency service, destructive modification, or another sensitive action, follow the [recovery protocol](resume-protocol.md). capture the last safe screen, record the exact action not taken and step number, back out only if safe, verify whether any draft/order/state change was created, restore a stable entry point, and continue with the next ledger item. Do not stop the whole run or repeatedly ask for permission when the safe default is to cancel.

## Profile-Specific Deep Dive

Use `references/industry-profiles.md` and inspect only the profile(s) that match the app. Examples:

- Ecommerce apps: product, cart, promotion, address, payment-precheck, order, logistics, after-sales.
- Content/community apps: feeds, creation, interaction, creator center, moderation and reporting.
- Local service apps: location, POI, store filters, booking, packages, check-in, cancellation.
- Travel/delivery/map apps: origin/destination, route, ETA, dispatch, tracking, cancellation, safety.
- Finance apps: KYC, risk disclosure, assets, bills, confirmation, contract, sensitive-operation protection.
- Automotive apps: vehicle models, test drive, dealer/advisor, order delivery, vehicle-control entry, charging/maintenance, roadside assistance, owner community, service messages.

## State And Boundary Checks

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
