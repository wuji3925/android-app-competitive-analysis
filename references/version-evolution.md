# Version Evolution Analysis

Use this protocol for every app update analysis. Maintain two complementary inventories with the same stable feature IDs:

1. `功能清单_演进总表.md`: long-lived app evolution view, updated after every analyzed version.
2. `versions/<version>/功能清单.md`: clean snapshot of functions in one version.

The version snapshot answers “what does this version contain?” The evolution inventory answers “how did this app become what it is?” Neither should require readers to reconstruct basic facts from narrative reports.

## Directory Model

```text
<App名称>/
  功能清单_演进总表.md
  版本变更记录.md
  versions/
    v8.1.0/
      功能清单.md
    v8.2.0/
      功能清单.md
  evidence/
    <session-id>/
```

Normalize version directory names, but preserve the exact displayed `versionName` and `versionCode` in each inventory header. If the version is unknown, use `unknown-version` and do not merge it with a later confirmed version without review.

## Version-Specific Inventory

At `versions/<version>/功能清单.md`, include:

1. Version metadata: version name/code, release channel, analysis date, device/OS, account/role, region, test scope, evidence session links, and comparison baseline.
2. Version summary: total visible functions and coverage counts.
3. The inventory table:

| 功能编号 | 一级分类 | 二级分类 | 功能点 | 当前入口 | 状态/角色条件 | 本版本状态 | 基线版本 | 变化类型 | 本版变化/已验证优化点 | 覆盖状态 | 证据等级 | 证据 | 功能说明 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|

Allowed `本版本状态` values:

- `存在`: observed in this version.
- `新增`: first observed in this version.
- `调整`: still present but behavior, UI, path, rule, or scope changed.
- `不可见待确认`: existed previously but cannot be verified under the current role/config.

For incremental reviews, add one coverage/provenance value when relevant:

- `本版已实测`: reproduced in the target version with current evidence.
- `本版已抽检`: sampled in the target version; historical detail remains applicable within the sampled scope.
- `沿用历史描述-本版未复验`: carried from the named source version and not claimed as current-version evidence.

Do not include previously removed functions as if they still exist. The snapshot should remain easy to scan for the current version. Put historical removals in the evolution inventory.

For a first-time analysis with no reliable baseline, write `无可靠基线` and do not invent a change type. For update analysis, every `新增` or `调整` row must identify the compared baseline and summarize the observed change. Use `已验证优化点` wording only when the optimization evidence rule below is satisfied.

Even when detailed retesting focuses on changed/new features, the version snapshot must retain all known functions. Carry forward unchanged descriptions only with source-version provenance and one of the coverage values above.

## Evolution Inventory

At app root `功能清单_演进总表.md`, include a version timeline followed by the complete feature history.

Version timeline:

| 版本 | 分析日期 | 基线版本 | 新增 | 已优化 | 其他调整 | 下线/替代 | 待确认 | 版本清单 | 证据批次 |
|---|---|---|---:|---:|---:|---:|---:|---|---|

Feature evolution table:

| 功能编号 | 一级分类 | 功能点 | 当前状态 | 首次出现版本 | 最近变化版本 | 最近变化类型 | 已验证优化点 | 版本演进轨迹 | 当前入口 | 最新证据 |
|---|---|---|---|---|---|---|---|---|---|---|

Allowed `当前状态` values:

- `在用`
- `下线`
- `合并至 <feature-id>`
- `被 <feature-id> 替代`
- `当前版本不可见待确认`

Allowed change types:

- `新增`: new user-facing function.
- `优化`: existing function demonstrably improves efficiency, clarity, capability, stability, trust, or task completion.
- `调整`: changed without sufficient evidence of net improvement.
- `退化`: behavior or experience demonstrably worsened.
- `迁移`: entry/path moved while the same function remains.
- `重命名`: label changed without material functional change.
- `合并`: function folded into another stable feature.
- `替代`: a new function replaces the old one.
- `下线`: no longer available, supported by evidence.
- `未变化`: verified equivalent in the new version.
- `待确认`: cannot distinguish removal from role/config/gray-release invisibility.

Write `版本演进轨迹` as compact chronological entries, for example:

```text
v7.9.0 新增；v8.1.0 入口迁移至首页搜索；v8.2.0 优化筛选并保留条件；v8.4.0 合并至 SEA-05
```

Keep rows for downline, merged, and replaced functions. Never reuse their IDs.

## Update Analysis Workflow

1. Confirm current version name/code and release channel from system evidence and, when available, in-app/store release notes.
2. Select the nearest reliable analyzed version as baseline. Record when no reliable baseline exists.
3. Read the prior version inventory, app evolution inventory, prior evidence, and prior change record.
4. Create a new evidence session and current version inventory. Reuse stable feature IDs before assigning new ones.
5. Compare all prior rows and all newly discovered rows. Do not inspect only release-note claims.
6. Assign each feature a change type and current status. Treat role/config invisibility as `待确认`, not deletion.
7. For every claimed optimization, capture before/after evidence or cite reliable prior evidence and record:
   - Source version and target version.
   - Previous behavior/path/state.
   - New behavior/path/state.
   - Observable improvement and affected user task.
   - Evidence for both sides.
   - Scope limitation or pending validation.
8. Update the version-specific inventory first, then merge all changes into the evolution inventory.
9. Update `版本变更记录.md` with narrative findings, but keep the evolution inventory self-contained.
10. Verify counts in the version timeline match feature-table change types.

## Optimization Evidence Rule

Do not equate every update with optimization.

Use `优化` only when evidence supports a positive change, for example fewer steps, clearer feedback, added capability, improved recovery, reduced ambiguity, faster response, stronger safety, or better task closure. If the result is mixed or intent is visible but benefit is unverified, use `调整` and explain the uncertainty.

Keep these concepts separate:

- `已验证优化点`: what the app actually improved between versions.
- `体验问题`: remaining or newly introduced problem.
- `优化建议`: analyst proposal for a future version.

Never put an analyst recommendation into the evolution table as if the app already implemented it.

## Stable-ID Rules Across Versions

- Rename or move: retain the same ID.
- UI redesign with the same user goal and lifecycle: usually retain the same ID.
- Split one function into independent capabilities: retain the old ID for the primary successor and allocate new IDs for newly independent capabilities; document the split.
- Merge functions: retain all historical rows and point merged IDs to the surviving ID.
- Replacement with materially different task logic: allocate a new ID and mark the old ID as replaced.
- Removal: retain the row forever with last available version and removal evidence.

## Delivery Check

- Current version snapshot contains only current/observable functions plus clearly marked unverified prior functions.
- Evolution timeline includes every analyzed version.
- Every changed feature records source and target versions.
- Every optimization has before/after evidence and an observable benefit.
- Removed, merged, and replaced features remain searchable by original ID.
- Reading only `功能清单_演进总表.md` reveals the app's feature evolution and links to each version snapshot.
