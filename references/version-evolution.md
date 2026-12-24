# 版本、局部补证与路径查询

## 两层索引

```text
LIB/APP_KEY/
  index.html          按稳定 ID 搜索历次名称、版本和身份
  catalog.json        批次、历史指针与共享原图索引
  media/              同一 App 内按 SHA-256 复用原件
  versions/VERSION/RUN_ID/
    index.html        该批页面、业务、路径、覆盖和版本变化
    manifest.json     环境、范围、摘要与文件清单
    kb.json           结构化事实和引用
    index.sqlite      离线查询库，保留前后关系和待办
    changes.json      与上版的差异和关联复测项
    coverage.json     待办、受阻、分母和抽样说明
    pages.csv         页面、区域、直接上级、状态、业务和证据
    features.csv      行业项与品牌能力
    cases.csv         实见内容、深度、终态、流程与证据
    routes.csv        每条动作、前后态、计步和反馈
    evidence.csv      帧的来路、文件、时间与摘要
    gaps.csv          缺口和下一步
    SHA256SUMS
```

先确认版本、角色和目标。优先用 `find --brief --limit 1` 看命中的区域、证据、来路和下一层，检查是否截断或重名。用 `route --observed` 取实走极值和连续截图编号，用 `route --brief` 另查图上推导和搜索下界。完整路线细节按需展开。不能执行命令时，查 `manifest.json` 和 `pages.csv`，业务问题查 `features.csv`、`cases.csv`，按需定位 `pages.jsonl,features.jsonl,edges.jsonl` 或 `kb.json`。无图输出省略 JSONL，查 CSV 和 kb.json 即可。不要一次塞入全部截图。

大库可只读查询 `index.sqlite`，不必整包加载。`edges.cost` 为空表示不能判定操作数。无图输出也省略 SQLite。例，按已验证旅程关联页面查试驾报告。

```sql
SELECT p.id, p.name, p.module, p.regions
FROM page_features f JOIN pages p ON p.id = f.page
WHERE f.feature = 'TEST_DRIVE_REPORT';
```

## 更新操作

1. 先用 `history "$LIB/$KEY" 关键词` 找同 App、同平台、同角色最近可信的基线，用 `verify` 核实。记录版本、灰度、地区、车辆、登录和业务记录等变化。不能拿另一种身份的可见性当作改版。
2. 当前工作区未封存且条件相同，用 `recover` 与 `next` 继续。旧包已经冻结，或 App 更新、身份变化，用新工作区、新 `--run-id`，在 `start` 加 `--base "$OLD_BOOK"`。本地基线应在同一资料库；历史 `preview` 可作为外部基线，保留旧包摘要。本轮不重新添加旧功能、旧截图或未复核的旧成功记录。
3. 优先复核变化入口、其父栏目、上下游终点和高风险边界，回看原路径及备用来路。定点补证用 `--only`；全量升级仍要盘点未提及模块并抽查稳定锚点。旧页面未复核会进入回访记录。只有实测材料才能算本版证据，旧版同号 E 编号不得直接引用。
4. 再次 `freeze "$RUN" "$LIB"`。相同输入重复封包复用原修订。改动已冻结修订会拒绝覆盖。原图按字节去重，多个观察保留各自 ID。`catalog.json` 将不同批次的同一页面或业务归到同一编号。入口名称变化后仍能按旧名查历史。目录按归档先后排列，不能把最后导入的历史样本当成最新版。
5. 核对 `changes.json` 的 `added` 本轮新见、`changed` 记录变化、`unchanged` 复核字段一致、`unverified` 未复核和 `different_context` 条件不同。`recheck` 列出受影响业务。页面指纹取名称、栏目、结构上级、区域、状态、已观察控件和出边。功能指纹取稳定编号、目标、层级和证明类别。时间、画面字节和动态内容不作为结构改变依据。采集深浅也会影响差异，重要 UI、文案、可用性仍需复看原图。

保留旧 ID 的改名、迁移和同目标设计调整。分拆时主继承者沿用，独立能力分配新 ID。合并或替代保留历史指向。上版有、本版未见只记待确认。下线须有确切依据。宣称优化或退化必须同时给出来源版本、目标版本、前后图、观察差异、可见收益或损失与条件限制。尚待验证的改造方案留在 B。旧项目的功能演进总表与各版本清单可按相同字段继续维护。

## 旧项目回放

已有 `品牌/evidence/批次/manifest.csv` 时，先用 `python3 -B scripts/study.py audit-archive "$PROJECT"` 核对导入、平铺采集和分层图库清单。早期采集若只保留索引，按同一品牌 README 中唯一对应的版本修订找原件。编号在批次内唯一。汇总分别显示引用条数与不同字节内容数，遇到未知列、越界、重复、未登记、原件缺失或摘要不符时停止并指出清单。此检查不推断产品功能。

保留原始截图、报告、快照和相对路径，输出到新目录。早期 `schema 1` 的单包台账可直接读取，历史多图库按精确路径、帧 ID 和摘要关联。可选 `--coverage` 专用于含 `ID,本轮,来源,候选,观察,核查目标,未覆盖及复测条件,证据` 的复核表。沿用项只展示来源与旧编号。其他历史材料按[导入协议](operations.md)登记。未知来源、缺步、小程序或其他载体单列。

```sh
python3 -B scripts/study.py preview "$PACKAGE_DIR/r05/snapshot.json" --media-root "$PACKAGE_DIR" \
  --coverage "$PACKAGE_DIR/r05/coverage.csv" --app-key HIMA \
  --branches "$PACKAGE_DIR/r05/branches.csv" --historical "$PACKAGE_DIR/r05/historical.csv" \
  --prior-label "HIMA-20261215/r06" \
  --condition "绑车账号，另含独立模拟器启动样本" --out "$WORK/replay"
python3 -B scripts/study.py verify "$WORK/replay" --media-root "$PACKAGE_DIR"
```

可选 `--branches` 读取本批的 ID、名称、结果、证据，按独立分支登记。`--historical` 读取模块、功能、证据、观察及边界，必须带 `--prior-label` 标明原始修订。两表不改变行业分母，旧编号只在指定来源内有效。

## 最短与最长

- 明确起点，优先使用 `--from S:完整状态ID`。页面查询包含该页所有状态，业务查询只取直接核验的目标状态。无起点时只用已登记起点。无连续证据或目标缺证返回原因。不要从分类树或文件顺序猜步数。
- 一次有意的点击、切换、滑动或返回计 1。等待、自动跳转、只读观察计 0。未知操作和断点不计入可计算路径。实走路径须逐帧连续，以最近一次起点到首次到达目标计算。同批样本分别给出最短与最长。实走可包含绕行，不代表流程规定必须绕行。
- 图上最短按用户操作成本求解。图上最长限定首次到达前不重复状态，无环图用拓扑顺序计算，有环图在 `--budget` 预算内搜索。默认展开 50,000 条边。`longest_exact=false` 表示只找到下界，不能说它就是最长。逐边有证据但跨轨迹拼接的路径仍要实走复核。画面、CLI 与实际材料不一致时先检查起终点和状态，不发布错误结论。
