# Evidence And Archive Specification

Read this file before creating output directories, assigning filenames, or capturing screenshots. The goal is one traceable chain from feature inventory to evidence to conclusions.

## Required App Directory

Use one directory per app. Prefer the display name for readability; add the package name only when two apps share a name.

```text
竞品知识库/
  <App名称>/
    README.md
    功能清单_演进总表.md
    研究简报.md
    任务旅程.md
    体验发现清单.md
    深度体验分析.md
    测试记录.md
    对比评价与建议.md
    版本变更记录.md
    versions/
      <version>/
        功能清单.md
    evidence/
      <session-id>/
        README.md
        manifest.csv
        coverage-ledger.csv
        用户补充体验清单.md
        resume-state.json
        resume-state.previous.json
        断点续体验.md
        screenshots/
        ui-dumps/
        recordings/
        logs/
```

If a project already uses `竞品分析/` or different document names, retain that convention while preserving one app directory and the `evidence/<session-id>/` boundary.

Use `<session-id>` = `<YYYYMMDD>_<version>_<account-state>`, normalized for filesystem safety. Examples:

- `20260713_v8.2.0_logged-out`
- `20260713_v8.2.0_member`
- `20260713_unknown-version_guest`

Never put evidence for two apps or two sessions in the same leaf directory.

## Feature IDs

Assign a stable ID to every inventory row. Recommended format:

```text
<category-code>-<two-digit-number>
```

Default category codes:

| Category | Code |
|---|---|
| 启动与引导 | ONB |
| 账号身份 | ACC |
| 首页导航 | NAV |
| 搜索发现 | SEA |
| 核心业务流程 | CORE |
| 详情与转化 | DET |
| 状态生命周期 | LIFE |
| 消息触达 | MSG |
| 客服帮助 | SUP |
| 商业化与权益 | COM |
| 设置隐私 | SET |
| 异常与性能 | ERR |

Industry profiles may define clear codes such as `CAR`, `ORD`, `PAY`, or `SOC`. Document custom codes in both `功能清单_演进总表.md` and each version-specific `功能清单.md`.

Rules:

- One feature ID represents one stable user-facing function, not one screenshot.
- Reuse the ID across sessions and app versions when the function remains conceptually the same.
- Add a new ID for a genuinely new function. Mark removed functions in the inventory; do not recycle their IDs.
- Put the ID in inventory rows, test records, evidence files, report headings/findings, comparison evidence, and recommendations.

## Artifact Naming

Use ASCII separators and concise Chinese or English semantics:

```text
<feature-id>_<sequence>_<page-or-flow>_<state>.<ext>
```

Examples:

```text
SEA-03_01_搜索首页_默认.png
SEA-03_01_搜索首页_默认.xml
SEA-03_02_搜索结果_空状态.png
CORE-02_01_下单流程_提交前.mp4
ERR-01_01_首页_断网.log
```

Use two-digit sequences within each feature. Avoid spaces, timestamps inside filenames, private values, device-generated names such as `Screenshot_2026...`, and labels such as `final` or `new`.

## Phone Gallery Archive

Store analysis screenshots on the Android device under:

```text
/sdcard/Pictures/AppCompetitiveAnalysis/<app-slug>/<session-id>/
```

This keeps them separate from personal screenshots and lets Android media providers group them by app/session folder. Use an ASCII `app-slug` derived from package name when the shell or device handles non-ASCII paths poorly.

Capture, pull, and index each screenshot:

```bash
REMOTE_DIR="/sdcard/Pictures/AppCompetitiveAnalysis/<app-slug>/<session-id>"
NAME="<feature-id>_<sequence>_<page>_<state>.png"
adb shell mkdir -p "$REMOTE_DIR"
adb shell screencap -p "$REMOTE_DIR/$NAME"
adb pull "$REMOTE_DIR/$NAME" "<app-dir>/evidence/<session-id>/screenshots/$NAME"
adb shell am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d "file://$REMOTE_DIR/$NAME"
```

After the first capture, verify the file exists with `adb shell ls -l` and, when practical, ask the user or use device UI inspection to confirm it appears in the gallery. Gallery apps vary by OEM; if nested folders are flattened or ignored, record that limitation and keep the device filesystem path as the source of truth.

Do not leave sensitive captures in the phone gallery. Delete the remote original after creating a redacted safe copy, then trigger media scanning for the deleted path.

## Manifest And Visual Index

Maintain `evidence/<session-id>/manifest.csv` with one row per artifact:

```text
feature_id,sequence,type,page_or_flow,state,relative_path,evidence_label,captured_at,notes
```

Maintain `coverage-ledger.csv` as the execution source of truth and `用户补充体验清单.md` for sensitive or dependency-blocked continuations. Follow `references/single-run-completion.md` for their schemas and completion rules.

Maintain `resume-state.json` and `断点续体验.md` throughout the session so work survives context or device interruption. Follow `references/resume-protocol.md`; keep prior evidence immutable when environment drift requires a continuation session.

Maintain `evidence/<session-id>/README.md` as the visual session index. Include:

1. Session metadata and test boundary.
2. Links to the feature inventory and test record.
3. Coverage summary by feature ID and terminal status, with links to the coverage ledger, user continuation list, and latest resume handoff.
4. Evidence table with feature ID, page/state, evidence label, and relative file link.
5. Embedded screenshots grouped by feature ID using relative Markdown image links.

Example:

```markdown
### SEA-03 搜索结果

| 状态 | 截图 | UI dump | 结论 |
|---|---|---|---|
| 空状态 | [原图](screenshots/SEA-03_02_搜索结果_空状态.png) | [XML](ui-dumps/SEA-03_02_搜索结果_空状态.xml) | 提供改词建议 |

![SEA-03 搜索结果空状态](screenshots/SEA-03_02_搜索结果_空状态.png)
```

The app-level `README.md` links the research brief, journeys, finding inventory, evolution inventory, every version inventory, all documents and sessions, summarizes current coverage, and embeds a curated set of representative screenshots. Keep full galleries at session level to avoid an unreadably large app homepage.

Before delivery, verify relative links resolve, every screenshot opens, filenames match manifest rows, and every manifest feature ID exists in both the analyzed version inventory and app evolution inventory.
