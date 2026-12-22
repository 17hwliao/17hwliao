# 17hwliao GitHub Profile 设计说明与同步指南

本文档记录本次 `17hwliao` GitHub 个人主页重构中对参考仓库 [`BEPb/BEPb`](https://github.com/BEPb/BEPb) 的动态 SVG 视觉提炼、本地自定义动画资产与外链实测结论，以及同步至 [`17hwliao/17hwliao`](https://github.com/17hwliao/17hwliao) 的操作步骤。

> **精简原则（按用户明确偏好）**：主页**不展示个人项目列表 / 项目图谱 / 仓库星标曲线**，聚焦于**高质量深浅双主题动态 SVG 动画**填补原主页视觉空缺，保持「或许不必太复杂 / Perhaps it doesn't need to be too complicated.」的克制节奏。

---

## 1. 本地自定义动态 SVG 资产（4 套 · 8 个文件）

全部采用纯矢量 SMIL `<animate>` / `<animateTransform>` 编写，零 `<script>`、零外部字体请求、支持 `prefers-reduced-motion: reduce` 降级与 GitHub `<picture>` 深浅主题自动切换：

| 资产 | 文件路径 | 动画效果与视觉职责 |
| :--- | :--- | :--- |
| **顶部动态波浪 Hero** | `assets/hero-dark.svg` / `assets/hero-light.svg` | 工程坐标网格 + 双层 14s/18s 柔和波浪流动 + 品牌主标与座右铭 |
| **Go Gopher 科技横幅** | `assets/go-header.png` | 沿用源仓库 `BEPb/BEPb`（MIT 许可）的 `2000x400` 经典 Go Gopher + Docker/K8s/Kafka/Redis/MySQL/Git 星空电路板全景横幅，本地化托管避免外链失效 |
| **动态终端名片卡** | `assets/terminal-dark.svg` / `assets/terminal-light.svg` | 极微扫描光带 + 呼吸在线信标 + 闪烁光标 + 右侧 8 柱律动均衡器，填补“关于我”视觉空缺 |
| **脉冲菱形分段线** | `assets/divider-dark.svg` / `assets/divider-light.svg` | 渐隐银灰/深灰细线 + 中心菱形 3.6s 呼吸扩散波纹 |
| **底部动态波浪收尾** | `assets/footer-dark.svg` / `assets/footer-light.svg` | 修复 `BEPb/BEPb` 原版 `Bottom_down.svg` 的 `position:fixed` / `110vw` / `<xfeBlend>` / 暗色隐身缺陷，形成首尾呼应 |

---

## 2. 外部动态可视化与避坑清单

- **已保留并实测通过（HTTP 200 & 正文无报错）**：
  - `readme-typing-svg.demolab.com`（从原版 5 条彩虹收敛为 1 条极简黑白灰打字机（暗 `#CBD5E1` / 亮 `#334155`））
  - 现有 `17hwliao/17hwliao/output` 分支双主题贪吃蛇贡献动画 SVG
  - `github-readme-stats.vercel.app`（Stats + Top Langs 极简黑白灰双主题定制（暗 `#080b11` + `#94a3b8`/`#e2e8f0`，亮 `#ffffff` + `#334155`/`#64748b`）；已移除触发上游故障的 `include_all_commits=true`）
  - `github-readme-streak-stats.herokuapp.com`（连续提交极简黑白灰双主题定制（暗 `#080b11` + `#94a3b8`/`#e2e8f0`，亮 `#ffffff` + `#334155`/`#64748b`））
  - `skillicons.dev`（24 枚图标双行深浅自适应）
  - `img.shields.io` 与 `visitor-badge.laobi.icu`
- **已剔除的失效或冗余元素**：
  - `github-profile-trophy`（402）、`github-readme-activity-graph`（402）、`komarev`（超时）、`glitch` / `CodersRank`（停服）、18MB GIF、静态奖章截图，以及全部个人项目清单与仓库曲线。

---

## 3. 仓库文件清单

```text
.
├── README.md                          # 极简双主题 SVG 动画主页（无项目列表）
├── assets/
│   ├── go-header.png                  # 源仓库经典 Go Gopher + 技术栈电路横幅（2000x400）
│   ├── hero-dark.svg                  # 顶部动态波浪 Hero（暗）
│   ├── hero-light.svg                 # 顶部动态波浪 Hero（亮）
│   ├── terminal-dark.svg              # 动态终端名片 + 律动均衡器（暗）
│   ├── terminal-light.svg             # 动态终端名片 + 律动均衡器（亮）
│   ├── divider-dark.svg               # 呼吸脉冲分段线（暗）
│   ├── divider-light.svg              # 呼吸脉冲分段线（亮）
│   ├── footer-dark.svg                # 底部动态波浪收尾（暗）
│   └── footer-light.svg               # 底部动态波浪收尾（亮）
├── .github/
│   └── workflows/
│       ├── main.yml                   # 贪吃蛇贡献图定时生成（推送至 output 分支）
│       ├── profile-3d.yml             # 3D 动态贡献图工作流（推送后可按需启用）
│       └── metrics.yml                # 可选 lowlighter/metrics（默认手动触发）
└── docs/
    └── DESIGN_NOTES.md                # 本设计说明与同步指南
```

---

## 4. 同步至 `17hwliao/17hwliao` 操作步骤

> 当前所有变更均留在本地工作区，**未执行任何远端推送**。验收满意后按以下步骤同步：

```bash
git clone https://github.com/17hwliao/17hwliao.git
cd 17hwliao
# 将当前工作区的 README.md、assets/、.github/workflows/、docs/ 复制覆盖到根目录
git add README.md assets .github/workflows docs
git commit -m "feat(profile): refresh GitHub profile with animated dual-theme SVGs"
git push origin main
```

1. **`main.yml`**：推送 `main` 后自动更新 `output` 分支的贪吃蛇动画 SVG。
2. **`profile-3d.yml`（可选动画）**：在 GitHub Actions 手动运行一次 **Generate 3D Contribution Graph** 后，取消 `README.md` 中的 3D 贡献图注释即可新增一层 3D 动态贡献图展示。
