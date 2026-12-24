# 同一趟走查，比较纯截图与逐次回执

用于检验操作记录是否还原了实际输入，以及省去动作推断后有没有漏掉功能。日常探索可只运行带回执的一组。两组都不使用旧知识库。设备和完整原件由一个获授权的执行者保管。

## 1　先定题，再采集

- 独立固定任务、版本、角色和对象状态，按原始片段整体计分。事先列明必须命中的业务、目录版本和同义控件、断点、输入类别、等待、未知和中断的规则。安排点击与滑动都能到达的页面、同名按钮、同屏复访、无反馈尝试和正常返回。给两组相同分辨率、图序、分段、复用配置、抽检种子、模型与预算。交替运行，逐次开启无工具、无记忆的上下文。
- 按[现场协议](field-events.md)在实际输入前后记账。独立录像使用原屏尺寸、固定方向和单调时间轴。只录获准的 App 画面，关闭音频，检查空间、清晰度、漏帧、头尾和触点可见性。开始前记下原有指针设置，结束或异常退出均恢复。遇到登录、秘密输入或未获准的画面立即停止录制。
- 可在每次尝试前打开系统触点轨迹，保留空闲、按压、松开和反馈，关闭轨迹后再取无遮挡原图。等候也用相同的独立窗口。用短片校准坐标原点、旋转、坐标轴和按压可见性。设备不支持时，可用获准的外部实拍或人工标注。无法辨认就留未知，不能读回操作记录来填视频真值。采集时不能因等待而重复发出操作。
- 独立审片者只获得顺序编号的原录像、通用目录和判分规则。分析者只获得各自的输入。截图和录屏单独留存，均不放进 Skill 发布包。共享采集、审片与两组推理分别记账。分辨累计请求时长、并行墙钟、设备时长、服务 token 和实际费用。

## 2　只用录像生成判据

`$VIDEOS` 只放本轮原片，文件名按顺序使用 `T01.mp4`、`T02.mp4`。以下命令只建立清单和计算摘要。由审片者看原片或用验证过的本机解码器填入帧与操作。自有行业目录在此处和两次 `start` 传同一份 `--catalog 目录.json`。

```sh
python3 -B scripts/study.py video-key "$VIDEOS" "$JUDGE/key.json"
```

每段按播放顺序填写。顶层 `schema` 为 `video-review/1`，`catalog` 为稳定业务 ID 数组。示例为一段虚构的小型目录录像，实际文件保留工具生成的摘要。

```json
{
  "schema":"video-review/1",
  "catalog":["REPORT"],
  "clips":[{
    "id":"T01",
    "sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "screen":[1080,2400],
    "frames":[{"time":0.8,"d":[]},{"time":3.2,"d":[1]},{"time":5.4,"d":[1]}],
    "steps":[
      {"touch":2.1,"kind":"open","target":"月度报告","aliases":["月报"],"xy":[320,610],"partial":false},
      {"touch":4.6,"kind":"wait","xy":[],"partial":false,"weak":false}
    ]
  }]
}
```

- 每段先留一张起始画面，每次操作再留一个对应画面。`time` 与 `touch` 用片内秒数，后一项取首次可见触点或空窗中心。按实际呈现时间戳找帧，变帧率不能直接乘平均帧率。区分到达画面和下一次操作前最后清晰画面。遇加载、惯性或轮播，结合触点前、按压中、反馈后三帧判控件。一个访问仍只算一次，不能把晚到内容追溯给早先访问。
- `d` 只列该访问画面可直接回答的目录序号，从 1 开始。目标是识别某个入口时，确切看到该入口即可，问状态、条件或内容时须有明确答案。单看图标不能证明状态。预先约定分类边界，额外保存独立审片依据与争议。
- 输入用 `open`（选中、展开、切换也算）、`back`（含关闭浮层）、`scroll`、`wait` 或 `unknown`。点击给前图精确控件名和预先认可的别名，多处同名加区域。滑动给 `direction`，取 `up/down/left/right`，表示手指方向。每步填 `partial`，只允许最后一步因中断缺后态时为真。漏帧等不足以证明空窗的题标 `weak`，保守统计计错。另存反馈记录，不能凭输入证明业务成功。
- 若查物理触点，增加 `screen` 与每步 `xy`。点按为 `[x,y]`，滑动为 `[x1,y1,x2,y2]`，等待或未判明为 `[]`。可核实点击位置却无法判断语义时用 `unknown` 加实测坐标。按原屏左上角起算，不做缩放。无录像、无触点或缺实际输入证据要单列。
- 审片者封存判据，保留文件摘要 `$KEY_SHA` 和封存时间。两组提交完预测后才允许合并。后续复判建立新文件，保留原分和变更依据。

## 3　同批分两组

`$RUN` 为完成的现场目录。确认已逐图核对可用范围、遮挡和授权，再用 `--approved`。`prepare` 的 `--catalog` 为目录版本标识。默认逐字节精确复用。仅在逐张核准后可加[状态栏配置](replay.md)。

```sh
python3 -B scripts/study.py replay prepare "$RUN" "$WORK/deck" --approved \
  --model pair-1 --recipe revision-1 --catalog auto-v1 --policy local-1
python3 -B scripts/study.py replay start "$WORK/images" "$WORK/deck/frames.json" \
  --groups "$WORK/deck/groups.json" --seed 42 --blind --goal-review 6
python3 -B scripts/study.py replay start "$WORK/logged" "$WORK/deck/frames.json" \
  --groups "$WORK/deck/groups.json" --seed 42 --journal "$RUN" --goal-review 6
```

依[回放的模型接口](replay.md)分别执行 `next → claim → submit` 至 `done`。模型只收任务要求的原图、匿名图号、提示和输出格式。纯截图组自行推断。带记录组在本地严格匹配批次、图序、原图摘要、断点与每次事件，视觉只判页面和业务，省去动作猜测与复核。两组都做业务反查。不得用未结事件、历史图或另一组首读代替回执。差值衡量两套工作流。

## 4　分开核实输入、路径与用量

每组回放外的预检、报错和返工按[用量格式](model-routing.md)另写 JSONL。示例两组各 4 次，使用实际应计次数，缺用量的次数也算。与回放自己的 `usage.jsonl` 不得重复。确实无额外调用才用 `--expected-overhead 0`。省略两个额外用量参数只比较纯回放。

```sh
python3 -B scripts/study.py audit-contacts "$RUN" "$JUDGE/key.json" "$VIDEOS"
for arm in images logged; do
  python3 -B scripts/study.py audit-video "$WORK/$arm" "$JUDGE/key.json" "$WORK/$arm-score" \
    --videos "$VIDEOS" --reference-sha "$KEY_SHA" \
    --overhead "$WORK/$arm-probes.jsonl" --expected-overhead 4
done
python3 -B scripts/study.py paired "$WORK/images-score/paired.json" "$WORK/logged-score/paired.json"
```

`audit-contacts` 逐次比点位、手指方向和等待空窗，缺坐标不补猜。`audit-video` 输出 `detail.json`，包含逐步、全链、功能与同帧证据。`paired.json` 保存配对指标。录像文件集、摘要、目录、帧数或分段不符先停下核对。文件摘要只能查变动，过程独立性由执行方保证。

| 指标 | 如何读 |
|---|---|
| `features / aligned` | 视频直证的去重目标命中、同一访问命中。`extra` 另核，不能径直认定误报 |
| `actions / strict` | 连续前后帧的输入类别。严格项再核前屏控件或手指方向，返回和等待核类别 |
| `flows / exact_flows` | 完整片段内每步都正确。包括等待和无反馈尝试。断片只评有效前缀 |
| `nonwait / nonwait_flows` | 去掉等待，另报主动操作及对应整段 |
| `all_actions / all_flows` | 弱证、未知和中断末步计错。整片有任一项不成立就计错，保留全部分母 |

主表并列可判成绩、全部计错下界和未判数量。模型弃答按错计。原判据含未知、缺总量、仅对比回放或未核对原片，自动验收均不能通过。逐项检查丢失的关键功能。小样本一次配对仅支持当前批次。
