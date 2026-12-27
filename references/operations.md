# A 的执行接口与记录格式

命令从 Skill 根目录执行，所有文件使用 UTF-8，示例按 POSIX shell 写。Windows 可把 `python3` 替换为支持该版本的 `py -3`，按本地终端处理多行和引号。`WORK`、`RUN`、`LIB`、`BOOK` 是绝对目录，`READY` 是[预检](agent-compatibility.md)生成的 ready.json 文件。所有写入保持单写者，批次数据留在 Skill 目录外。

## 从示例起步

```sh
python3 -B scripts/study.py demo "$WORK/rehearsal"
```

先读 `rehearsal/examples/DEMO_A/` 的 `start.json`、`E1.json`、`E2.json`、`observations.json`。每个文件是完整例子。无 Pillow 时演示图为位置卡，文字记录是合成数据。看 `library/DEMO_A/index.html` 和 `report/management.html`。演示专用预检不得用于研究。

## 创建一份工作区

```sh
python3 -B scripts/study.py start "$RUN" --ready "$READY" --app "$APP" --app-key "$KEY" \
  --package "$PACKAGE" --version "$VERSION" --role "$ROLE" --condition "$CONDITION" \
  --run-id "$REVISION" --profile auto
python3 -B scripts/study.py next "$RUN" --all > "$WORK/initial-audit.json"
python3 -B scripts/study.py next "$RUN" --brief
python3 -B scripts/study.py template "$RUN" "$WORK/plan.json"
```

- `app-key` 固定品牌客户端，`run-id` 固定本次修订，如 `EV-20261224-r01`。用独立目录区分平台、版本、环境、账号角色和业务条件。记录车主身份、在线/离线、记录是否存在、区域等有影响的条件，勿填姓名、车牌、订单号。主体身份和前置条件改变时分批，任务本身的页面状态可在一批内转移。未知值写 `unknown`。真实现场必须核实包和版本。
- 全量汽车 `--profile auto` 自动生成候选、角色、对象状态、旅程。专项如 `--only TEST_DRIVE_REPORT DRIVE_DATA` 保留明确的专题分母。其他行业用 `--profile general`，在检查前添加本行业 `checks`，保留最初范围。更新加 `--base "$OLD_BOOK"`。
- 用 `template` 取出当前计划，核实后再 `apply`。`coverage_plan` 的 `roots` 为全部一级导航、`contexts` 为身份、`states` 为有意义的对象状态、`journeys` 为端到端任务、`revisit` 为上版回访。每行含 `id,name,status,evidence`。引用真实状态或旅程用 `ref`。预设汽车旅程必须显式填写 `ref`，核对当前批次角色、已验身份、最后一帧的业务终点和同一路径中要求的分项。不可仅按同编号匹配。只有允许回退的自定义项才可省略 `ref`。根入口 ID 与模块一致，证据须为该模块一级页面。已验证身份名称与本批角色一致。未取得的其他角色留条件和下一步。

## 现场逐帧记录

新版现场批次在首图之后按[单次事件协议](field-events.md)连续采集。新建的历史导入批次只接收带独立原始操作行号 `log_ref` 的连续动作，如 `r02-row003`。保留本地行号映射供查验。单纯图片用[离线回放](replay.md)生成待核候选。

```sh
python3 -B scripts/study.py snap "$RUN" "$WORK/capture-01" --serial "$SERIAL" --safe
python3 -B scripts/study.py frame "$RUN" "$WORK/capture-01/screen.png" "$WORK/E1.json" \
  --hints "$WORK/capture-01/controls.json"
python3 -B scripts/study.py next "$RUN" --brief
```

`--safe` 由执行者确认当前没有敏感输入。`snap` 要求现场预检、目标设备、前台和版本匹配，读取 PNG 和可用的控件位置。若指定了非默认 ADB 路径，采集时也传 `--adb`。禁止把临时目录直接加入 Git。受控导入已有 PNG 时跳过 snap。`snap` 的 `picture` 给出同批原件提示。已有 PNG 可运行 `python3 -B scripts/study.py seen "$RUN" "$PNG"`。字节相同可复用已核文字，仍要逐帧核对本次状态和动作，保留独立 E 编号。确认[没有系统遮挡](evidence-archive.md)后再提交。

首帧 `E1.json` 示例

```json
{"id":"E1","module":"M1","section":"01-首页","feature":"TEST_DRIVE_REPORT","task":"查看报告","branch":"01-主线","page_id":"P-home","page":"首页","state_id":"S-home","state":"已登录","parent":"-","previous":"-","root":true,"action":"打开首页","kind":"start","time":"2026-01-01T10:00:01+08:00","source":"授权真机","overlay":"none","regions":["顶部搜索","试驾结果卡片"],"controls":[{"id":"C-report","name":"查看试驾报告","risk":"L0"}]}
```

从 E1 查看报告时，先用 `event "$RUN" begin O1 --before E1 --kind open --entry C-report --region 我的报告 --visible 查看报告 --basis document --expected 报告状态`。实际发生后 `event "$RUN" sent O1 --via driver`。再用新目录 `snap` 保存后态，核图后调用 `frame` 并加 `--event O1 --outcome observed`。无反馈、结果不明和中断按单次事件协议分别登记，禁止重放。

实际点击一次后的 `E2.json` 示例，关联事件时可省略 `previous,entry_id,action,kind`

```json
{"id":"E2","module":"M1","section":"01-首页","feature":"TEST_DRIVE_REPORT","task":"查看报告","branch":"01-主线","page_id":"P-report","page":"试驾报告","state_id":"S-report","state":"已生成","parent":"E1","previous":"E1","entry_id":"C-report","action":"点击查看试驾报告","kind":"open","result":"显示本次车型及行程数据","time":"2026-01-01T10:00:08+08:00","source":"授权真机","overlay":"none","regions":["车型","试驾时长","行驶里程"]}
```

- `E1` 等为批次内唯一正整数编号。页面 ID 代表同一语义页面，不因时间、数据实例或来路改变。状态 ID 全批唯一，表示同一页面可重复识别的选中项、条件和结果。`regions` 按阅读顺序列出区域、信息层次和可见字段。
- `parent` 是结构直接上级的一帧。滚动、返回、页内切换保留原上级。根页用 `"-"` 和 `root:true`。多个真实父入口可分别登记，跨页互跳只用路径边。`previous` 只能是紧邻的真实前帧；断步用 `"-"` 和 `kind:"break"`。从已知起点新开一条路线先重截。禁止指回旧图伪造连贯。
- 历史原日志的 `kind` 支持 `start,break,open,tab,local,swipe,scroll,back,wait,redirect,retry,external,inspect`。一条边一个动作。`wait,redirect,inspect` 为零步。`entry_id` 引用前态已登记的控件，缺绑定会留下来源复核项。自动生成的边为 `T-E2`。跨端只记录交接点，其他载体另起包。
- 控件数组列出本帧全部独立入口。`--xml 同帧文件` 和 `--hints 控件文件` 二选一。用 `"bindings":{"5":"C-report"}` 把树位置映射到已核实控件。未匹配的节点进入队列，核对后补语义或有据排除。树缺失时按视觉和人工盘点补录。文字预检失败，或无可用视觉时，每帧需人工核实并注明 `human_reviewed:true`。不要在记录里写秘密字段。
- 文字预检通过但另用视觉助手时，先按[分工和授权](model-routing.md)核实样图、原图权限及模式。助手实际核图后，在帧 JSON 填 `"image_reviewer":"与助手 ready.json 的 model 完全一致的名称"`，给 `frame` 追加 `--visual-ready "$WORK/vision/ready.json"`。两项成对，不更换执行者。现场可用同一执行环境的离线导入助手只读原图。若两者均为现场预检，设备、版本和包名必须一致。
- `next` 是观察建议，绝不授权自动点击。采集前按[恢复协议](resume-protocol.md)记录意图，核验后态后再提交。对于无反馈或重复帧，要说明实际结果，不可把画面不变当作业务成功。

## 用补丁合并观察

```sh
python3 -B scripts/study.py apply "$RUN" "$WORK/observations.json"
python3 -B scripts/study.py template "$RUN" "$WORK/review-P-home.json" --page P-home
python3 -B scripts/study.py next "$RUN" --brief
```

`apply` 只合并本次提供的 ID。一个补丁内提交相关的核查、案例和旅程。先核实当前批次，不要覆盖工作区原始索引。对应上面两帧的最小补丁如下，尚需继续检查其余页面、入口和状态。

```json
{
  "checks":[{"id":"TEST_DRIVE_REPORT","status":"已完整验证","evidence":["E2"]}],
  "functions":[{"id":"F1","feature_id":"report","standard":"TEST_DRIVE_REPORT","name":"本次试驾报告","status":"已完整验证","evidence":["E2"],"state":"S-report","depth":"D3","target":"D3","proof":"journey","flow":"J-report","start_key":"首页","endpoint":"报告正文","goal_met":true,"observation":"显示本次试驾车型、时长和里程"}],
  "flows":[{"id":"J-report","name":"查阅本次报告","status":"已完整验证","start":"S-home","end":"S-report","path":["T-E2"],"evidence":["E1","E2"]}],
  "states":[{"id":"S-report","terminal_reason":"已见报告正文，本轮止于只读内容"}],
  "coverage_plan":{"roots":[{"id":"M1","name":"首页","status":"已完整验证","evidence":["E1"]}]}
}
```

- `checks,functions,flows,states,entries,modules,tasks` 行共有 `id,name,status,evidence`。用[八种状态](discovery-rules.json)。`明确不适用` 需排除依据和证据。`已部分验证、前置条件不足、需人工操作、尚未发现、探索失败` 需 `reason,next`，部分验证还须证据。`尚未发现` 的检查项另加 `searched`，至少两条不同位置，每条如 `{"location":"我的试驾","evidence":"E3"}`。无法搜索时保留条件限制。
- `functions.id` 是当前案例，`feature_id` 是跨版本能力，`standard` 是行业检查 ID。独有功能省略 standard 并填写 `domain,goal`。其他行业跨品牌共用 ID 时显式给 `alignment`，不以名称相似自动配对。目标状态和实测层级见[覆盖策略](discovery.md)。多个同起终点的连续实走旅程可在 `alternatives` 填其他旅程 ID。
- `pages[].review` 按 16 个检查项逐项合并。每项用 `status`（`verified,na,blocked`）、具体 `reason` 和本页 `evidence` 数组。受阻补 `next`。纵横滑动 verified 至少两帧，填 `stop`（`end,repeat,sample`）和 `boundary`。只提交已完成的格子。例 `{"pages":[{"id":"P-home","review":{"垂直滚动":{"status":"verified","reason":"继续下滑出现底栏","evidence":["E1","E4"],"stop":"end","boundary":"可见全部服务与页面底部标识"}}}]}`。
- 平时 `next --brief` 返回计数、检查点、少量待办和受阻项。`checklist` 指向同份返回里的 `checklists`。建计划、复核和封包时用 `next --all` 输出完整队列到本地，不整份放入模型上下文。`reviews` 按[收尾协议](single-run-completion.md)逐轮追加。`next` 与 `apply` 成功只说明记录通过形式校验，仍需检查原图、行为和语义。

## 复读和更正

- 入口文案、所见状态和业务解释分开记录。若稳定编号包含旧解释，保留 `id,name,page`，用 `{"states":[{"id":"S-old","display_name":"入口甲，落地乙","label_reason":"E8 和 E16 落地均为乙。"}]}` 更新检索名。封包后用 `state-labels.csv` 回查原名。入口与结果属于不同画面时不得合并状态或改写操作。
- 复看原图后更正读数时，只向 `corrections` 增补对象。必填 `id,ref,sha256,before,after,reviewer,time,reason`。核对本批次 E 号和完整原图摘要，旧值须与当前生效文字一致，更正后不超过 240 字，时间使用带时区的 ISO 8601。不能用它修改动作、版本、角色或图片。同步检查相关案例、条件、目录和结论，快照改变后重做独立复查。
- 仅有排查线索时保留 D0。看到入口也不必填成功终点。非旅程案例将 `state` 指向最能解释该观察的证据，避免默认取返回后的最后一帧。D3 用连续路径的实际终点。观察到非预期影响时按[停用步骤](field-events.md)另行登记。

## 封包与查询

```sh
python3 -B scripts/study.py next "$RUN" --all > "$WORK/closing-audit.json"
python3 -B scripts/study.py freeze "$RUN" "$LIB"
python3 -B scripts/study.py verify "$BOOK"
python3 -B scripts/study.py find "$BOOK" 试驾报告 --brief --limit 1
python3 -B scripts/study.py route "$BOOK" --from P:首页 --to F:TEST_DRIVE_REPORT --brief
python3 -B scripts/study.py history "$LIB/$KEY" 试驾报告
```

`BOOK` 是 `$LIB/$KEY/versions/$VERSION/$REVISION`。`P:`、`S:` 和 `F:` 是类型标记，后接原样的完整编号或无歧义名称。示例中的状态查询用 `--from S:S-home --to S:S-report`。也可直接写无歧义编号 `--from S-home --to S-report`。

`manifest.json` 的 observations 保留首末帧的记录时间和总数，不能用时间跨度替代实际工时。`cases.csv` 分列关联状态、相关画面与旅程终点。`case-steps.csv` 按案例、旅程、序号复核中间帧和零步等待，含不同备选旅程。`routes.csv` 含未组成旅程的边，不能整表相加。跨批次拼接时要带应用、版本、角色、条件和修订，证据编号只在本次批次内唯一。

可以封存有缺口的阶段快照，不能将其当作全量验收。另见[版本与历史导入](version-evolution.md)、[证据与 GitHub 归档](evidence-archive.md)、[B 的固定输入](comparison.md)。
