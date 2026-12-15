# 鸿蒙智行 App 信息架构工作台 v5

[打开页面思维导图](https://wuji3925.github.io/android-app-competitive-analysis/) · [无图版](https://wuji3925.github.io/android-app-competitive-analysis/share.html) · [下载无图离线包](https://wuji3925.github.io/android-app-competitive-analysis/atlas-safe.zip) · [返回品牌档案](../../../../README.md)

**Android 3.0.4.260**　2026-12-15，HIMA-20261215。仓库和工作台已公开，页面截图含个人信息。分享纯结构可下载无图离线包。

| 角色与批次 | 有对应截图的入口 | 复核示例 |
|---|---:|---|
| 已绑车、车辆离线 r06 | 142 / 142 | [我的预约 → 试驾报告 → 分享海报](https://wuji3925.github.io/android-app-competitive-analysis/#platform=Android&batch=r06&entry=r06-205) |
| 已登录未绑车 r03 | 168 / 168 | [购车 T24](https://wuji3925.github.io/android-app-competitive-analysis/#platform=Android&batch=r03&entry=r03-66) 与 [服务 T62](https://wuji3925.github.io/android-app-competitive-analysis/#platform=Android&batch=r03&entry=r03-145) 进入同一表单 |
| 未绑车补采 r04 | 40 / 44 | [购车](https://wuji3925.github.io/android-app-competitive-analysis/#platform=Android&batch=r04&entry=r04-64)，其余四个首页待采 |

点节点查看目标画面，点截图放大。实线箭头表示已有前后帧的操作，虚线表示归属待核。海报只验证到预览，未录到关闭返回。截图有对应关系不代表入口已连续实测。

## 归档与复查

[页面与源码](../../../../../../atlas/README.md) · [逐边记录](../../../../../../atlas/页面架构验收.md) · [原批次](../../packages/HIMA-20261215/README.md) · [文件校验值](SHA256SUMS)

`site/` 是和 GitHub Pages 发布分支相同的静态目录。下载完整目录后打开 `index.html` 即可离线查看截图，图片依赖同级的 `p/`。入口修订存在各自浏览器里，旧站修改通过保存、导入 JSON 迁移。以上入口数包含页内状态和浮层，分母为该批次目录节点数。

![五栏总览](../../../../../../atlas/output/思维导图预览.png)
