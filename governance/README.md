# 仓库维护与发布

[Skill 首页](../README.md) · [按 App 查看](../projects/automotive/竞品知识库/README.md) · [汽车研究口径](../projects/automotive/资料归档规则.md)

## 分区与责任

| 要做的事 | 唯一维护位置 | 验收 |
|---|---|---|
| 改通用能力 | 根目录 SKILL.md、agents、scripts、references、tests | 初始 18 个文件以 20190c0 为基线，后增截图工具和测试，锁定范围由脚本按目录计算。独立评审并运行单元测试 |
| 加 App | [apps.json](apps.json) 与汽车专题的 竞品知识库/官方中文名/README.md | 永久大写代码，显示名唯一。复制 LI 的空版本记录起步，注明来源、角色和未知项 |
| 存走查、截图 | 竞品知识库/官方中文名/versions/应用版本/packages/代码-YYYYMMDD/rNN/ | 批次按采集首日命名，修订从 r01 递增。报告、图库可以指向不同修订 |
| 存历史导入 | 竞品知识库/官方中文名/evidence/YYYYMMDD_unknown-version_unknown-role_import/ | README.md、manifest.csv、SHA256SUMS。旧版采集索引沿用原路径 |
| 存工作台 | 通用构建代码放在专题 atlas/，发布快照放在对应 App 的 versions/应用版本/atlas/vN/site/ | v1 起，入口 index.html。不得从工作台反推走查进度 |
| 存横向比较 | 专题 comparisons/20261208_hima-li_purchase-test-drive/ | 主 App 在前，代码小写。README 记录各方批次、修订、输入提交、差异限制，引用原图编号 |
| 更新进度 | App README、专题 STATUS 和 ROADMAP、apps.json | 写清入口、设备、输入、结果、未覆盖条件及下一项可验收任务。总览自动生成 |

新走查修订包含 README.md、evidence.csv 或 manifest.csv、SHA256SUMS。无图结构包可用 manifest.json。新截图采用 [分层目录及前后图关系](../references/evidence-archive.md)，随包提交 screen-map.csv 和 screen-map.html。历史 screens/E123.png 保留引用。证据引用带 App、版本、批次和修订。报告名用中文或小写英文、数字、连字符或下划线，例如 绑车复查.pdf。禁止散图、临时导出、账户名和“最终版2”。同一证据优先相对链接，仅独立离线交付需要时复制。已有冻结包和历史链接按原样保留，补证新建同级修订。批次首页和校验表在修订之外更新。

## 同步顺序

1. 在独立检出执行 `git pull --ff-only`，用 `git config --local core.hooksPath governance/hooks` 启用本地提交检查。先核对仓库可见性和授权。公开仓库不得套用私有截图例外。历史 r07 和工作台含实机页面，当前仍可公开读取。
2. 在新包目录生成校验表。仅列相对文件路径，排除校验表自身。可执行 `find . -type f ! -name SHA256SUMS | LC_ALL=C sort | xargs shasum -a 256 > SHA256SUMS`。文件名不得含空格。按既有批次规则更新 checksums.sha256。
3. 按路径暂存材料和说明。新增或变更图片、网页、演示、数据库、视频等受检文件须逐项人工复核，将 `git rev-parse ":仓库相对路径"` 的结果、范围、依据、相对路径以制表符分隔登记在 [public.tsv](public.tsv)。范围为 redacted（已去敏）、synthetic（合成）或 authorized（已明确授权公开）。依据写审批记录或复核说明，不填个人信息。表格、文案和嵌入内容也须人工检查。登记仅校验声明和文件对应，无法验证授权真实性或识别画面隐私。
4. 从根目录执行下面命令。检查基于 Git 暂存区，未暂存文件不参与。提交标题使用 `archive(HIMA): 3.0.4.260 r08 补充…`、`atlas(HIMA): v10 …` 或 `docs(repo): …`。标题为人工约定。

```sh
git add governance/apps.json governance/public.tsv
python3 governance/check.py --write
git add projects/automotive/竞品知识库/README.md
python3 governance/check.py
python3 -m unittest discover -s tests
git diff --cached --stat
```

5. 提交后在推送前运行 `python3 governance/check.py --base origin/main`。同步后回读远端提交、目录、说明与校验表。main 和 gh-pages 分别验收。历史例外不追溯重写。检查只比较指定基线与最终文件树，不能代替提交历史审查或分支保护。
6. 如需正式升级 Skill，独立提交，复核差异后用 `python3 -c 'from governance.check import *; print(digest(tree(git("write-tree").decode().strip())))' > governance/skill.sha256` 更新基线并暂存。普通归档严禁刷新该锁。
