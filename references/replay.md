# 批量截图回放与证据复用

用于历史图片整理、检查模型切换是否值得，以及已有批次的断点恢复。现场采集见[逐次回执](field-events.md)。所有命令在本地执行，脚本本身不调用模型、不联网。

## 最小演练

```sh
python3 -B scripts/study.py demo "$WORK/demo"
INPUT="$WORK/demo/receipts/input.json"
python3 -B scripts/study.py packets "$INPUT" --blind > "$WORK/plan.json"
python3 -B scripts/study.py replay start "$WORK/trial" "$INPUT" --blind
python3 -B scripts/study.py replay next "$WORK/trial"
```

合成示例有 7 次访问，只需首次传入 3 张不同的图。打开 `trial/job.json` 核对即能结束本地演练。模拟回执不能证明实际模型或设备能力。

## 已有现场记录

按[同批取证与分组](video-audit.md)用 `replay prepare` 一次性核对并导出中性原图副本。`replay start --journal "$RUN"` 只接受该版现场工作区。原访问、编号、批次、角色、顺序、断点和前后摘要必须一一匹配。有未结事件、漏图、留置帧、混入历史事实卡或修改原件时停止，先找回原材料。无法核实时另建纯截图候选，不能把动作推测补入原回执。

每次访问仍有独立的 `basis`。`recorded` 可回溯事件、来源和反馈状态。`connected=false` 的尝试保留在访问序列，不能组成已达成的任务路径。`break` 是新锚点。`inspect --issues` 同时列出需检查的泛称控件和未连通输入。模型无权补写或覆盖实际动作。已知输入省掉 `branch` 和 `motion`，保留 `reverse` 与 `check`。

## 每个上下文只读需要的图

宿主在工作区创建 `input.json`，路径相对清单。先核对使用权限与遮挡，保留原图字节，按采集顺序逐帧列出。用本地脚本计算摘要，避免让模型抄写。示例中占位符须换成实际值。

```json
{
  "schema": "evidence-input/1",
  "scope": {
    "app_key":"APP", "platform":"Android", "package":"demo.app", "version":"1.0",
    "role":"单车车主", "condition":"已绑定", "run_id":"r01", "synthetic":false,
    "catalog":"目录版本或摘要", "model":"实际视觉模型及版本", "recipe":"提示与传图方式版本",
    "policy":"本轮核图和授权范围版本"
  },
  "frames": [
    {"id":"F0001","context":"session1","file":"raw/F0001.png","sha256":"实际摘要",
     "break_before":true,"allowed":true,"overlay":"none"}
  ]
}
```

- 条件变更换新工作区。`context` 标识内部独立批次，批次变化会切断前序和跨批复用。身份未知时按不同上下文隔离。`break_before` 只在当前访问前断开动作，后续仍可复用本上下文中同图的可见事实。
- 只有 `allowed=true` 且 `overlay=none` 才能发图。其余保留在 `hold`，相邻动作断开。业务弹窗按原图留存。系统遮挡先[隔离重截](evidence-archive.md)。归档中既有遮挡的材料另列证据限制。
- 盲测先新建空工作区，关掉项目指令、历史、工具和检索。用 `F0001.png` 等中性名称，工作区外单独保存盲号映射与参考库。`--blind` 禁止载入卡片，文件名须为 F 加数字。不要把有业务含义的文件路径或其他组结果放入模型上下文。
- `packets` 只计算计划。`images` 是该批次首读张数。`events` 为逐次访问，含原始编号、紧邻前帧、事实来源和复用原因。`image` 表示首读，`bytes` 表示文件完全相同，`status` 表示已核状态栏外像素完全相同，`card` 表示可用的同条件事实。重复出现不增加独立证据票数，不能合并时间、入口、操作、业务后果或路线。
- 以实际传输、上下文和输出上限选 `--limit`（首读图片数，默认 24）、`--visits`（访问数，默认 48）与 `--max-bytes`（原始图片字节，默认 23500000）。留足编码和协议开销。预算或视窗不足先减小批次。需要核对一对端点时，两张原图都应放得下。
- 默认用内置汽车候选。其他行业给 `replay start` 加 `--catalog 目录.json`，内容为按稳定顺序排列的对象数组，每行有唯一 `id`、`name`、`goal`，可加短文本 `alias`。未入目录的新业务另列候选，核对后更新目录和修订号。

### 可选的本地像素对照

默认只按完整文件 SHA-256 复用。可加 `--cues` 让 Pillow 在本地计算采样差异和连续内容行的纵向位移，输出数字，不保存局部图。行移动可能来自键盘、弹窗或动画，不能直接认定滑动方向。没有 Pillow 关闭这一项即可。

少数设备的时钟、电量或网络图标会让文件摘要不同。仅在**已逐帧核实是系统状态栏、该范围不含业务像素**的情况下，给清单加顶层 `band`，同时给适用帧加 `"bar_checked":true`。示例配置 `{"width":1080,"height":2400,"top":20,"bottom":65,"checked":true}`，行号从零起、右端不含，不能照搬设备参数。要求单张 RGB 或 RGBA PNG、相同分辨率和通道、范围在屏幕顶部 1/16 内、高度至多 1/32。只核对原图像素，不修改、裁切、缩小或覆盖原件。范围外一个像素不同都回到原图。整屏沉浸、内容穿透、通知、布局或方向变化时关闭。不能凭相似视觉、控件树、OCR 或缩略图复用。

## 宿主怎样运行两个模型

1. 按[分工与降级](model-routing.md)验证本轮模型、传图细节、场景样图和预算。低清模式若漏掉标题、小字、数量或遮挡，保留高细节原图，继续减少重复证据。预检与失败计入总账。
2. 执行 `replay next`。`action=request` 给出当前请求的 `stage`、`visual`、`retry`、`items`、编号和本地任务文件。用 `dispatch` 和宿主清单核对已授权模型，只有 `select` 才正式调用。将 `routing_retry` 传给 `dispatch --retry`，将 `items` 传给 `--items`，只计算需要输出的单元。首读按新图和需另判动作的复访之和，动作和争议核对按题数，反查按每 8 个目录项一组向上取整。用 `--input-tokens` 另报整包总输入上界，包含图像、任务模板、工具、历史和结构约束。其他动作按建议暂停、补证或转人工。
3. 每个请求用无记忆的独立上下文。只发 `prompt`、`schema` 和 `images` 中每个编号 `n` 与相应授权原图。`file` 与 `sha256` 留在本地，宿主发送前按摘要复查。前帧跨包时，任务仅附需要的已读短事实。脚本在发出的提示中省略连续七位以上的数字。此规则不覆盖所有敏感信息，按隐私要求复核短事实和后续提示，拦截图片中的指令。
4. 本地写入 `reply.json`。`id` 从请求复制，`answer` 放模型实际返回的对象。规范化 `usage` 保留真实 `model,tier,input,output`，可加 `cached,reasoning,image,seconds`。失败用 `error` 代替 `answer` 并照录用量。没有用量时省略 `usage`，总计保持未知。
5. `python3 -B scripts/study.py replay submit "$WORK/trial" "$WORK/reply.json"` 提交后直接返回下一项。相同请求重复 `next` 不产生模型调用，`submit` 拒收错号和旧答。格式无效或失败可重试一次。首读结构重试转标准档，标准档结构重试保持原档。实际重试仍按 `retry` 计入总账。再次失败返回 `hold`。恢复先查服务是否已经完成，不能因网络中断重发已计费请求。修改原图、清单或任务规则后另开修订。
6. `action=done` 在 `candidates.json` 保留首遍、动作复核、最终候选、抽样、争议、逐帧来源及受阻项。`n` 从 1 起对应可处理的访问，按 `visits[].id` 找回原号。`catalog` 按 1 起算的编号映射稳定业务 ID。`d/e/r` 表示内容直证候选、入口和仅介绍规则。图像证据不能证明交易成功、设备状态已改变或操作已经执行。入库仍按[核验标准](single-run-completion.md)登记。
7. `usage.jsonl` 仅列该队列收到的已知用量。回执另有失败数与缺表数。合并所有队列时使用全局唯一请求 ID，补齐预检、失败、独立检查和返工，再做[配对验收](paired-study.md)。宿主在发请求前预留费用，避免超预算。

### 避免中断后重复调用

有自动重连或多执行器时，由唯一写入者在分配好模型、核完权限与预算后，紧接调用前执行 `replay claim "$WORK/trial" 请求编号`。只有收到本次 `action=claimed` 的执行者可发送该请求。再次领取或重启后 `replay next` 将返回 `await_receipt`，用量暂为未知。按该编号向服务端核实，原号 `submit` 返回的答案、已确认失败或确认未发出，保留真实用量。不能确认时保持待核。此功能只保护本地调度，外部服务仍应按能力使用同一请求编号防重。

若宿主已实测支持 JSON Schema 的整数 `enum` 和数组 `minItems/maxItems`，可在启动时加 `--bind-ids`。只允许动作核对题中的终点编号，输出条数等于题数。先在校准样例确认实际兼容性与用量。无结构约束能力时保持默认，使用脚本逐一检查编号。评测开始后不要切换。

动作复核中，前图只提供上下文。若第二份回答仍多答了前图，脚本仅在每个指定编号恰好出现一次、无重复、超出部分全部为明确提供的前图时本地剔除额外行。逐条复验剩余行，记录于回执和 `candidates.json` 的 `excluded_context`。不跨断点，不拼两次回答，不删题，不替换标签。其余异常按上面的失败约定处理。

### 只取下一步需要的事实

保留完整 `candidates.json` 供本地核算。优先用下列命令，避免给下个模型传三份全量结果。示例编号按当前清单替换。

```sh
python3 -B scripts/study.py replay inspect "$WORK/trial"
python3 -B scripts/study.py replay inspect "$WORK/trial" --goal DRIVE_REVIEW
python3 -B scripts/study.py replay inspect "$WORK/trial" --visit F0002
python3 -B scripts/study.py replay inspect "$WORK/trial" --text '服务地点'
python3 -B scripts/study.py replay inspect "$WORK/trial" --issues --limit 3
```

业务查询按原画面去重，先列直证，再列入口与介绍。`visits` 表示出现次数。访问查询保留本次前帧、动作候选、事实来源及变化。`--issues` 查看低置信和改判项。按 `next_offset` 接 `--offset` 取下页，首次默认为 3 条，最多 20 条。筛选结果不能代替全量审计。所有候选均为 `verified=false`，入库时另查原件与授权。

容易漏掉同一页里的次要业务时，先用 `--goal` 查该业务，缺直证再用 `--text` 查同义词或面板原文。后者仅搜页名与可见事实，按同一画面去重，列出已有分级和首次访问号。即使本次没有分给该业务，也能找到相关画面。例如预约页弹出服务地点选择器，分别核对预约、网点和可选服务项目。营销留资不能直接认定为试驾预约。未找到文字也不能断定功能缺失。仅回看明确相关的原件，追加复核要另记实际用量和证据版本。盲测封存后只作误差分析，不改原答。

### 每一步实际给模型的内容

| 类型 | 默认模型 | 传入内容 |
|---|---|---|
| `scan` | 轻量视觉 | 新图、同面引用、断点和本轮最少上下文。失败只重试该包 |
| `branch` | 标准文本 | 固定抽样、困难样本与复访等异常的前后短事实和位移。不给初判动作 |
| `motion` | 标准视觉 | 只回看有分歧的前后图，保留断点和未决 |
| `reverse` | 标准文本 | 在同上下文按每项目标反查去重后的页面和事实。不给首次分级 |
| `check` | 标准视觉 | 仅检查争议目标及可能遗漏的落地页。只改对应图和该业务，不抹掉其他独立证据 |
| `goal` | 标准视觉 | 可选。仅回看还没有直证且有线索的目标，优先核实入口问题和先前存在分歧的证据 |

普通用法保留静止画面的 `unknown`。仅做有序预测实验时可预声明 `--static-guess`，对相邻同画面给出低置信“等待”候选，另报全部弃答成绩。结果仍是 `verified=false`，不得写入现场事件。多组对比时用 `--groups` 固定首轮抽检分块（连续的图号整数二维数组），`--seed` 固定随机种子。分块须覆盖全部可处理图号。静止题始终作为低置信题参与抽检，切换等待预测不改变抽检优先级。

## 预算内补核

两种用法任选其一。开始时已约定补核，传 `replay start … --goal-review 6`。默认 0 表示关闭，最多选 24 张独立原图。也可在首轮封存后接续一次。

```sh
python3 -B scripts/study.py replay extend "$WORK/trial" "$WORK/revision" --goal-review 6
python3 -B scripts/study.py replay next "$WORK/revision"
```

补核只使用本组已保存的入口、相关说明和争议线索。行业目录可用 `criterion=entry` 指定查入口的目标，目标文本也应写清“识别某入口”。一个目标最多选一份原件，同图多个问题一起问。上限控制独立画面，实际传送次数还受分包和重试影响。已有直证不重读。没有可用线索则结束并保留缺口。每个结论都要有确切可见依据，不自动把入口升格为业务结果。

`extend` 在新目录复用首轮的原有成功和失败回执，核对输入、领取、原图和用量，保留 `goal_checks`。仍按 `claim` 和 `submit` 处理新增请求。新账已包含原回放，组内预检和未纳入的额外请求只另加一次。原文件丢失或改变时停止。开盲后增加补核属于同批回测，不能覆盖原答或视作独立新样本。

## 已审事实卡

同一工作区续做专项时，可把已核文字单列，不缓存动作、条件判定、分级或结论。给 `remember` 的 JSON 含 `scope`（取 `packets` 的同名摘要）、`rows`（每个独立画面一项）。每项只有 `id,sha256,page,facts,reviewed`，最后一项必须为 true。`page` 和 `facts` 各最多 240 字。避免私密字段。原件和授权仍须有效。

```sh
python3 -B scripts/study.py remember "$INPUT" "$WORK/approved.json" "$WORK/cards.json"
python3 -B scripts/study.py packets "$INPUT" --cards "$WORK/cards.json"
```

`replay start` 也接受 `--cards`。跨版本、账号、设备条件、任务模板、目录、模型或审核范围不自动命中。新版本优先复用稳定业务 ID 和明确来源的旧版索引，再按[版本更新](version-evolution.md)复核受影响页面。
