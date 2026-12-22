# 17hwliao GitHub Profile 设计说明与维护指南

本文档记录 `17hwliao` GitHub 个人主页的视觉体系、动态 SVG 资产、关键渲染避坑项以及工作流说明。

> **精简原则（按用户明确偏好）**：主页采用**极简黑白灰（Monochrome Ink）**双主题，**不堆砌个人项目列表 / 项目图谱 / 仓库星标曲线**，按「关于我 → 技术栈 → 活跃数据 → 联系我」清晰递进，保持「或许不必太复杂 / Perhaps it doesn't need to be too complicated.」的克制节奏。

---

## 1. 本地自定义动态 SVG 资产（4 套 · 8 个文件）

全部采用纯矢量 SMIL `<animate>` / `<animateTransform>` 编写，零 `<script>`、零外部字体请求、支持 `prefers-reduced-motion: reduce` 降级与 GitHub `<picture>` 深浅主题自动切换：

- **暗色主题（Dark）**：`#080b11` 基底 + `#94a3b8` 银灰 / `#e2e8f0` 冷白高光
- **亮色主题（Light）**：`#ffffff` 基底 + `#334155` 深炭灰 / `#64748b` 岩灰

| 资产 | 文件路径 | 动画效果与视觉职责 |
| :--- | :--- | :--- |
| **顶部动态波浪 Hero** | `assets/hero-dark.svg` / `assets/hero-light.svg` | 工程坐标网格 + 双层 14s/18s 柔和波浪流动 + 品牌主标与座右铭 |
| **动态终端名片卡** | `assets/terminal-dark.svg` / `assets/terminal-light.svg` | 极微扫描光带 + 呼吸在线信标 + 闪烁光标 + 右侧 8 柱律动均衡器 |
| **脉冲菱形分段线** | `assets/divider-dark.svg` / `assets/divider-light.svg` | `userSpaceOnUse` 水平渐隐细线 + 中心菱形 3.6s 呼吸扩散波纹 |
| **底部动态波浪收尾** | `assets/footer-dark.svg` / `assets/footer-light.svg` | 修复原参考版 `Bottom_down.svg` 的定位与暗色隐身缺陷，首尾呼应 |
| **Tech Collage Banner** | `assets/go-header.png` | 保留的经典 Go Gopher + 技术栈拼贴横幅，收敛于技术栈下方 `<details>` 折叠区避免打破首屏黑白灰统一感 |

---

## 2. 外部动态可视化与渲染避坑记录

- **HTML `<source srcset>` 逗号截断修复（关键）**：
  - 浏览器按 HTML 规范将 `srcset` 中未编码的 `,` 视为多候选图分隔符，若直接写 `skillicons.dev/icons?i=go,java,...` 会被截断为 `i=go` 仅显示 1 个图标。
  - 已将 `skillicons.dev` 全部 28 个图标 ID 的逗号编码为 `%2C`（两行 `perline=14`），覆盖用户原主页全部技术栈（含 `html`, `css`, `maven`, `postman`）及主力后端/跨端栈，并在真实浏览器 `<picture>` 下验证全部 28 枚图标完整渲染。
- **Top Languages 失真修正**：
  - 添加 `exclude_repo=17hwliao.github.io` 排除纯静态博客产物，避免出现 `HTML 85%+` 失真，准确反映 `Go / JS / TS / Java / Python / Kotlin / C++` 分布。
- **Stats 暗色对比度与稳定性修正**：
  - 移除上游报错参数 `include_all_commits=true`，暗色标题采用 `#f0f6fc` + 图标 `#94a3b8` 确保暗底清晰可读。
- **已剔除的失效第三方服务**：
  - `github-profile-trophy`（402）、`github-readme-activity-graph`（402）、`komarev`（超时）、`glitch` / `CodersRank`（停服）。

---

## 3. GitHub Actions 工作流说明

- `.github/workflows/main.yml`：每日及推送 `main` 时自动生成双主题贪吃蛇贡献图并推送到 `output` 分支。
- `.github/workflows/profile-3d.yml`：按需在 Actions 页面手动运行或定时生成 `profile-3d-contrib/` 3D 动态贡献图；生成后可按 `README.md` 注释取消注释启用。
- `.github/workflows/metrics.yml`：可选 `lowlighter/metrics` 模板，默认仅 `workflow_dispatch`，配置 `METRICS_TOKEN` 后可手动运行。
