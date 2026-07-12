# Interruption And Resume Protocol

Use this protocol whenever an analysis may span agent contexts or is resumed after device shutdown, token exhaustion, terminal loss, ADB disconnect, app crash, user pause, or another interruption. Persist enough state on disk that a new agent with no conversation history can continue safely.

Do not automatically resume when tools or the device become available. Resume only after the user asks to continue the interrupted analysis.

## Checkpoint Files

Keep these in `evidence/<session-id>/`:

- `resume-state.json`: machine-readable source of truth for session and next action.
- `断点续体验.md`: concise human-readable handoff for a new agent or the user.
- `coverage-ledger.csv`: authoritative item-level coverage and status.
- `manifest.csv`: authoritative evidence inventory.

Write `resume-state.json` through a temporary file and atomic rename when the platform permits it. Keep the previous valid state as `resume-state.previous.json` until the new JSON parses successfully. Never leave a partially written checkpoint as the only copy.

## Checkpoint Cadence

Persist a checkpoint:

1. After session initialization and discovery-pass completion.
2. After adding or changing any coverage-ledger row.
3. Before entering a sensitive or long multi-step flow.
4. After capturing evidence and before navigating away.
5. After cancellation, cleanup, crash recovery, login, permission, or role change.
6. Before report generation and after final completion.

Checkpoint the last known safe state, not merely the current transient animation/dialog. If interruption is detected before a planned checkpoint, recover as much state as possible from the ledger, manifest, latest evidence timestamps, device UI, and package state; mark reconstructed fields as inferred.

## Resume State Schema

Use valid JSON with this minimum shape:

```json
{
  "schema_version": 1,
  "session_status": "in_progress",
  "checkpoint_at": "2026-07-13T15:30:00+08:00",
  "interruption_reason": null,
  "app": {
    "name": "Example App",
    "package": "com.example.app",
    "version_name": "8.2.0",
    "version_code": "8200"
  },
  "environment": {
    "device_serial": "redacted-or-stable-alias",
    "device_model": "Example Phone",
    "os_version": "15",
    "account_state": "logged-in member",
    "industry_profile": "ecommerce"
  },
  "progress": {
    "discovery_pass": 2,
    "discovery_converged": false,
    "completed_items": 31,
    "total_discovered_items": 47,
    "last_completed_item_id": "SEA-03-empty",
    "current_item_id": null,
    "next_item_id": "DET-01-default"
  },
  "resume": {
    "stable_entry_path": "首页 > 搜索 > 商品详情",
    "expected_page_cues": ["商品标题", "立即购买"],
    "next_safe_action": "Capture default detail state, then inspect specifications",
    "cleanup_required": false,
    "cleanup_note": null
  },
  "files": {
    "coverage_ledger": "coverage-ledger.csv",
    "manifest": "manifest.csv",
    "handoff": "断点续体验.md"
  }
}
```

Use a stable alias or redacted serial when a device identifier could be sensitive. Do not store credentials, auth tokens, phone numbers, addresses, order IDs, payment details, or private content.

Allowed `session_status` values:

- `in_progress`: actively running with unfinished rows.
- `interrupted`: stopped unexpectedly or paused with a resumable next item.
- `needs_user`: continuation requires user login/intervention before other queued items can proceed.
- `complete`: all completion gates in `single-run-completion.md` passed.
- `superseded`: environment drift requires a linked continuation session.

## Human-Readable Handoff

Update `断点续体验.md` with:

```markdown
# 断点续体验

- 会话状态：interrupted
- 最近检查点：2026-07-13 15:30 +08:00
- 中断原因：设备关机（若未知则写未知）
- 已闭环：31/47
- 最近完成：SEA-03 空搜索结果
- 下一项：DET-01 商品详情默认态
- 稳定入口：首页 > 搜索 > 商品详情
- 页面识别：应看到“商品标题”和“立即购买”
- 下一安全动作：截图默认态，然后展开规格信息
- 待清理：无
- 必读文件：coverage-ledger.csv、manifest.csv、用户补充体验清单.md
```

Keep this file short. Detailed history belongs in the ledger and test record.

## Resume Procedure

When the user asks to continue:

1. Locate the requested app directory. If unspecified, list incomplete sessions (`in_progress`, `interrupted`, or `needs_user`) and select the newest only when unambiguous.
2. Read `断点续体验.md`, parse `resume-state.json`, then inspect the ledger and manifest. If JSON is corrupt, use `resume-state.previous.json` and reconcile with file timestamps.
3. Run device/app preflight and compare package, version, device, OS, account/role state, and selected profile with the checkpoint.
4. Inspect the current screen. Never assume the phone remained on the saved page.
5. Resolve drift:
   - Same environment: keep the same session and continue.
   - App relaunched or page lost: navigate from a stable root using `stable_entry_path`; do not replay old screen coordinates blindly.
   - Account logged out: test/record the gate, ask for user login only if needed, then resume without storing credentials.
   - App version, package, materially different role, or test scope changed: mark the old session `superseded`, create a linked continuation session, copy only unfinished ledger rows, and keep old evidence immutable.
6. Complete any recorded safe cleanup before proceeding.
7. Revalidate the last completed row only when evidence is missing or environment drift makes its result unreliable. Otherwise start from `next_item_id`.
8. Announce a concise resume summary: matched session, environment check, completed/remaining counts, next feature, and any drift.
9. Continue the normal coverage loop and checkpoint cadence until completion or another interruption.

Do not create a fresh feature inventory, renumber feature IDs, overwrite prior evidence, or repeat all completed flows merely because the conversation context was lost.

## Interruption Handling

When an interruption is anticipated, such as low token budget, user-requested pause, low battery, or unstable ADB:

1. Stop at the nearest stable reversible page.
2. Finish or roll back the current ledger row safely.
3. Save any uncatalogued evidence and update the manifest.
4. Mark the current/next item and interruption reason.
5. Set `session_status` to `interrupted` or `needs_user`.
6. Atomically write both checkpoint files.

For abrupt interruption, the next run reconstructs from the latest valid checkpoint. Treat any UI action after that checkpoint as unknown until verified; do not infer that a sensitive action succeeded or failed.

## Completion And Retention

On completion:

- Set `session_status` to `complete`, clear `current_item_id`, and set `next_item_id` to null.
- Record final terminal-status counts and discovery convergence.
- Keep checkpoint files as an audit/resume history; do not delete them.
- Link the completed session from the app-level README.
