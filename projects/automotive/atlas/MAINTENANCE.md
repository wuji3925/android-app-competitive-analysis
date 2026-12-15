# 增量与维护

## 资料接入

本批以 76678fe 的 r01–06 和历史导入为业务基线。217f273 的 r07 是同图号更高分辨率的受限文件。inventory.py 仅处理前者，originals.py 另验后者。不要给 r07 重复记功能，不能把原尺寸图送入分享目录。正式数据由 compile.py 重建，变更前另存基线与人工 JSON。

单独接入其他 App 时，以 atlas.schema.json 建立独立文件。App ID、端、版本独立，单文件内所有实体 ID 全局唯一。保留 E 图号与状态的对应，新增功能用 F- 前缀且同版不改 ID。framework.py 里的顺序仅适配本批次的行业表。其他 App 需要将自身清单转换为相同契约，重新配置业务域、标题、身份条件、图号和受控原图来源。工作台支持导入结构数据，图片只从打包时已核对的资源映射读取。未测试第二个真实品牌。新数据不应直接套用本例的部署白名单。

## 入口与私有预览

在 atlas 运行 `python3 navigation/generate.py` 同步大纲、交互图与 data/navigation.json。父级以出现位置 ID 连接，0 是有效父级。同一页面可在几个入口出现。每次补图后核对触发动作与终点，不以页面同名推定直达。

`python3 previews.py` 校验 r07 并写入被忽略的 .private/r07-540。构建仅认本批清单，清单或摘要缺失时停止。缓存与 dist 含个人信息，禁止加入分享包。仅所有者站点使用 dist，分享包用 `python3 tests/navigation.py` 核对后按文件白名单生成。独立导航 HTML 含操作与控件记录，不随去敏包发出。

## 补录一批截图

先在临时副本执行。scan 的目录以专题为相对路径根，可只提供增量子集。它比较摘要和路径，识别相同内容、变化和新增，不会把未提供的文件判为下线。

```sh
python3 reconcile.py scan /path/to/input data/atlas.json queue.json
python3 supplement.py data/atlas.json reviewed.json upcoming.json
python3 reconcile.py data/atlas.json saved.json upcoming.json merged.json
python3 audit.py merged.json
```

逐条看图并对照动作，形成 reviewed.json 数组。每条含 id、path、revision、role、screen、domain、tab、group、state、controls、review、confidence。path 从汽车专题目录起算。新页面增加 page、kind、goal，已有页面填稳定 screen ID。可另填 vehicle、business，related 列现有功能 ID。新增功能在 feature 给出 id、name、parent、goal，首次只进入待核队列。完整示例见 tests/test_revision.py 的 Supplement。吞吐按新增图处理，补录不隐式生成导航边，实录须由采集日志给出。新增控件差异表示可见入口线索，不证明可达。新图片首次入库前核定授权和脱敏情况。

saved.json 使用工作台保存的快照。合并输出包含 data、layout、log、reconciliation。检查 added、changed、missing、duplicates、manual 与 conflicts。冲突处优先保留人工值，旧版缺失保留并标记。跨平台和跨版本拒绝自动合并。处理冲突并通过校验后再导入。新增数据如需挂图，使用受控目录和更新后的映射重建本地版，不能只改浏览器缓存。

## 恢复和版本

图片缓存按 SHA 存储，重跑盘点会核对来源并复用已有缩略图。review 下三批视觉记录独立存放。身份、画面状态、待查控件和证据关联保留到下一轮。中断后从缺少的图号补录，compile.py 遇到无标注图号会停止。原图另有归档，独立恢复不依赖浏览器。自动构建不会读取个人保存的快照，先用三方合并接回。分发前对新批次再次复核分享版字段和文本，功能名也可能含个人信息。
