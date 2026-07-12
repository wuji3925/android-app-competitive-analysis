# Single-Run Completion Protocol

Use this protocol to maximize safe functional coverage in one agent run. It cannot guarantee every server-gated, role-gated, regional, time-limited, paid, or high-risk function is executable. It guarantees that every discovered item is either tested or closed with a precise reason and user handoff.

## Completion Model

Use the discovered coverage ledger as the denominator. A run is complete only when:

1. At least one full discovery pass adds no new feature IDs or paths, or a documented external blocker prevents another pass.
2. Every ledger row has one terminal status.
3. Every sensitive boundary has a recorded return point and recovery result.
4. Every user-only continuation appears in `用户补充体验清单.md`.
5. Reports and visual indexes are generated from the final ledger, not from memory.

Terminal statuses:

| Status | Meaning |
|---|---|
| Tested | The intended safe behavior/state was exercised and evidenced |
| Boundary reached | The flow was tested to the last safe step before a sensitive action |
| Blocked by dependency | Login role, region, remote config, hardware, data, time window, or external service prevented access |
| Not applicable | The candidate feature/state does not apply to this app, account, or profile and the reason is recorded |

Working statuses `Discovered`, `Queued`, `In progress`, and `Pending` are not valid final states.

Do not report “100% of the app” unless the denominator and exclusions are explicit. Prefer: `已闭环 84/84 个本次发现项，其中实测 68、敏感边界 9、依赖阻断 7`.

## Coverage Ledger

Create `evidence/<session-id>/coverage-ledger.csv`:

```text
item_id,feature_id,entry_path,scenario,state_or_role,risk_level,status,last_safe_step,blocked_action,recovery_result,evidence,notes
```

Use one row per materially different scenario, state, or role. Example rows may share `SEA-03` but differ by `有结果`, `空结果`, and `未登录`.

Execution loop:

1. Discover visible entries and add rows immediately.
2. Select the highest-value untested row, while batching rows that share an entry path.
3. Navigate from a known stable point and execute to completion or boundary.
4. Capture evidence and update the row before switching context.
5. Recover to a stable point after sensitive, failed, or destructive-looking paths.
6. Continue until no queued row remains.
7. Run another discovery pass and repeat if new rows appear.

After each row update, persist the checkpoint required by `references/resume-protocol.md`. The ledger remains authoritative for item status; the resume state points to the next row and safe navigation path.

Do not abandon lower-priority settings, help, message, privacy, lifecycle, or empty/error-state rows after core flows are complete.

## Discovery Convergence

Pass 1 covers all visible primary and secondary navigation, scroll tails, overlays, onboarding, profile, and settings.

Pass 2 revisits:

- Entries revealed by login, permission, city/content selection, or first-pass interaction.
- Tabs or home modules whose content changed after navigation.
- Long-page tails, overflow menus, contextual menus, and secondary CTAs.
- Detail pages that expose related features, status pages, support, or after-sales paths.
- Notifications/deep links available within the tested account.

If pass 2 finds new entries, add them and perform another pass after testing them. Stop discovery when a complete pass adds no new feature ID/path. Avoid infinite exploration of content items: sample repeated content templates, but enumerate distinct functions and states.

## Sensitive-Boundary Recovery

Apply this automatically when the next action could create cost, obligation, publication, identity exposure, physical control, emergency response, irreversible change, or contact with another person.

1. Identify the boundary before tapping the sensitive CTA.
2. Capture the last safe screen and UI dump.
3. Record:
   - Feature ID and entry path.
   - Completed step numbers.
   - Exact CTA/action not executed.
   - Data already entered or selected, excluding secrets/private values.
   - Expected next state, clearly labeled as inference unless visible.
4. Cancel using the in-app cancel/close action when available; otherwise use system Back once and re-inspect.
5. Verify whether a draft, cart item, reservation, order, message, upload, or state change was created. Clean up only when deletion is clearly safe and non-destructive; otherwise record it.
6. Return to a stable checkpoint such as the feature home, tab root, or app home.
7. Update the ledger to `Boundary reached` and continue the next queued item.

If Back risks submitting, discarding valuable user data, or triggering an unknown action, stop that path and ask the user only for the minimum intervention needed. A boundary in one feature does not block unrelated features.

## Recovery From Ordinary Interruptions

- Popup or permission: record the state, choose the safest reversible option, then test the alternate state only if safely recoverable.
- Login gate: test the logged-out gate, mark role dependency, and continue public features. Ask for login only when it unlocks a substantial portion of the queue.
- Crash/freeze: capture evidence, relaunch, verify state recovery, retry once from the nearest checkpoint, then continue other rows.
- Navigation loss: relaunch or return to app home, use the recorded entry path, and continue from the next untested row.
- Network failure: capture the failure and retry/recover once; do not let one unavailable endpoint end the run.

## User Continuation Handoff

Generate `evidence/<session-id>/用户补充体验清单.md`. Group items by feature ID and risk type. Include only steps the user must personally perform or explicitly authorize.

For each item provide:

```markdown
## PAY-02 支付确认

- 当前覆盖：已到达支付确认页，未点击“确认支付”
- 入口路径：首页 > 商品详情 > 立即购买 > 提交订单 > 支付确认
- 智能体返回点：第 5 步“确认支付”前，点击左上角关闭并确认取消
- 请用户完成：在可接受的测试条件下完成支付，记录支付结果、处理中、失败和取消状态
- 请记录：操作时间、账号角色、步骤、页面文案、结果状态、异常反馈
- 建议证据：支付结果页截图、订单状态截图；截图前隐藏金额、姓名、地址和订单号
- 回填位置：当前版本 `功能清单.md`、`功能清单_演进总表.md` 的 PAY-02、`coverage-ledger.csv` 对应行及本节
```

End the file with a blank observation template the user can fill in. Never instruct the user to perform an unsafe action merely to improve coverage; state the risk and make the continuation optional.
