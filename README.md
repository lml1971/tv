<div align="center">

# 📺 茂哥点播 & 直播源接口

**TVBox 多仓 / 单仓接口** · **多源直播每日自动聚合**

> ——思路是我的，代码是 AI 的：**我负责不正经思路，它负责正规代码**。

<br>

[关于作者](#-关于作者) · [特性](#-特性) · [30 秒接入](#-30-秒接入) · [文件结构](#-文件结构) · [配置](#️-配置) · [自动更新](#-自动更新) · [FAQ](#-faq)

</div>

---

## 👤 关于作者

不是程序员，看不懂代码也不妨碍折腾：想给自己攒一份好用的直播源，就打开对话框，跟 AI 一句一句把代码**嗑**了出来——报错、丢回去、再改……某个时刻，它跑通了，而且挺好用。

- **思路是我的，代码是 AI 的**：我负责提需求，它负责写实现
- 不懂代码没关系，知道自己想要什么就行；懂代码更好，看到哪里写得笨，欢迎提 issue

> ⚠️ 仅供学习研究与技术交流，直播源均来自公开网络，不保证稳定性与合法性，请遵守当地法律法规。

---

## ✨ 特性

| | |
|---|---|
| 🔄 **多源聚合** | 自动拉取合并多个上游源，txt / m3u 自动识别，归类后按完整 URL 全局去重 |
| 🗂️ **语义分组 + 无法识别舍弃** | 先按频道名识别央视/卫视/地方/港澳台/内容类型，再用可靠的上游组名补充；同一频道跨源合并，无法可靠分组的节目直接舍弃，不保留“未分组/其他” |
| 🚫 **双重黑名单** | 组名黑名单整组剔除，频道名黑名单整条剔除 |
| 🔍 **真实分辨率** | ffprobe 抓流实测帧高，虚标重写名称，`< 1080p` 自动剔除（门槛见 `settings.txt`） |
| 🎯 **网络源严格筛选** | 网络聚合源必须通过内容校验与真实首包测速；失败、过慢、未测或不支持测速的源不会进入最终产物 |
| ⚙️ **可视化开关** | 测速阈值、清晰度排序、校验策略、清晰度门槛集中在根目录 `settings.txt`，改完提交即生效 |
| 🏠 **本地节目优先** | `local_tv.txt` 只参与分组，不做内容校验、抓流或测速；同频道排在网络源前，同 URL 始终保留本地条目 |
| 📡 **茂哥TV 置顶** | `mgou_tv.txt` 永远首位，不受任何黑名单 / 探测 / 剔除影响 |
| 📦 **双格式产出** | 同步生成 `tv.txt` 与 `tv.m3u`，组名、条目、顺序完全一致 |
| ⏰ **每日自动更新 + 永不断源** | GitHub Actions 定时聚合；两阶段推送 + `FORCE_KEEP`，上游全挂也保留上一版 |

---

## 🚀 30 秒接入

任意 TVBox 类壳子（TVBox、影视仓、猫影视、FongMi……），把地址填进「接口地址」：

| 接口 | 填什么 | 说明 |
|------|--------|------|
| **多仓接口** | `maoge.json` 的 raw 地址 | 一次装进多个仓库 |
| **单仓接口** | `maoge.txt` 的 raw 地址 | 茂哥聚合线路列表 |
| **直播源** | `tv.txt` 的 raw 地址 | 填进「直播」，频道按天自动更新 |

填完等几秒，出画面就成了；出不来换一个仓试试。🔍

---

## 🧰 茂哥盲猜（直播源扫描器）

独立仓库：[lml1971/MaogeGuess](https://github.com/lml1971/MaogeGuess)，到该仓库的 [Releases](https://github.com/lml1971/MaogeGuess/releases) 下载英文名 `MaogeGuess.exe` 双击运行（单文件、无 ZIP）。

- 单条或批量导入节目源，支持 txt、m3u 和 `url$备注` 写法
- 先跟随 302 找到真实源址，再推断同服务器模板
- 支持频道名、数字 ID、`/hls/1/index.m3u8` 等常见写法
- 多服务器并行盲猜，真实验活后一键导出 txt + m3u
- **OCR 台标识别**：显示为「频道 N」的未知频道，自动抓帧识字后改回真实频道名
- 导出 CSV 报表（含探测地址 / 真实地址 / 重定向标记）
- 窗口随屏幕自适应，可随手拖动缩放；标题旁「欢迎使用茂哥影视」点击直达

---

## 🚀 茂哥TV 测速工具

本仓库 Releases 里的 Windows 图形版单文件工具，下载 `MaogeTV-SpeedTool.exe` 双击运行，无需安装 Python。

- 选好测试源目录、输出目录后一键测速，可按首包速度 / 实测清晰度排序
- 死链处理三档策略（严格 / 保守 / 不删），组播 `rtp/udp` 源始终保留
- 首次实测清晰度如未装 FFprobe，会询问是否自动下载
- 窗口随屏幕自适应，可随手拖动缩放；标题旁「欢迎使用茂哥影视」点击直达

> 两个工具的图标统一为 [TVlive](https://github.com/lml1971/TVlive) 作者头像；每次构建只保留最新一版发布，旧版本自动删除。

---

## 📁 文件结构

```
.
├── scripts/
│   ├── aggregate.py          # 核心：抓取→分组→本地免测→网络严格筛选→产物
│   ├── normalize_tv.py       # 清洗：归一、去重、排序、双格式产出
│   ├── rank_lite.py          # 同频道排序键（本地优先→清晰度→速度）
│   ├── settings.py           # 读取根目录 settings.txt
│   ├── canonical.py          # 频道命名归一（CCTV/CGTN/CETV/CHC）
│   └── output.py 等          # 其余模块见脚本内注释
├── speed_tool/               # 茂哥TV 测速工具源码（打包 MaogeTV-SpeedTool.exe）
├── .github/workflows/        # 定时聚合 + 测速工具打包（盲猜已迁至 lml1971/MaogeGuess）
├── settings.txt              # ★ 网络源严格测速 / 清晰度 / 校验策略（每行有注释）
├── local_tv.txt              # ★ 本地节目（只分组、免联网探测、优先保留）
├── sources.txt               # ★ 上游直播源列表（一行一个 URL）
├── mgou_tv.txt               # ★ 茂哥TV 固定节目（置顶，按需维护）
├── group_blacklist.txt       # ★ 组名黑名单（命中整组剔除）
├── name_blacklist.txt        # ★ 频道名黑名单（命中整条剔除）
├── maoge.json / maoge.txt    # 多仓 / 单仓接口
└── tv.txt / tv.m3u           # ★ 最终产物（自动生成，双格式）
```

> 日常只需要动 5 个标 ★ 的文本文件，都在仓库根目录，改完推送即生效。

---

## ⚙️ 配置

- **严格测速 / 清晰度排序 / 校验策略**：改根目录 `settings.txt`（每行都有中文注释），这是这些开关的唯一入口
- **本地节目**：`local_tv.txt`，两种写法都行 —— 不分组直接 `频道名,地址`（进「未分组频道」）；分组用 `分组,#genre#` 打头。标准分组会重新归类，非标准分组（如「我的本地台」）原样保留在标准组之后
- **加直播源**：`sources.txt` 一行一个 URL，`#` 开头为注释，txt / m3u 按内容自动识别
- **茂哥TV 置顶**：`mgou_tv.txt`，格式 `节目名,地址`，受版本控制，不会被上游覆盖
- **组名 / 频道名黑名单**：`group_blacklist.txt` / `name_blacklist.txt`，每行一个，命中剔除（`茂哥TV` 为保留组名，请勿删除）
- **运行参数**：预算 / 并发等改 `.github/workflows/live-aggregator.yml` 各 step 的 `env`（每个变量旁有注释）

常用环境变量：

| 变量 | 默认 | 说明 |
|------|------|------|
| `MIN_HEIGHT`（在 settings.txt） | 1080 | 清晰度门槛帧高（360/480/720/1080/2160） |
| `DELETE_MODE`（在 settings.txt） | strict | 工作流严格内容校验；本地源始终豁免 |
| `SORT_SPEED` / `SORT_HEIGHT`（在 settings.txt） | 1 / 0 | 是否按首包速度 / 实测清晰度排序 |
| `LAG_MAX_SEC`（在 settings.txt） | 2 | 网络源首包阈值；失败、过慢和未测源均剔除 |
| `DISABLE_VALIDATE` / `DISABLE_PROBE` / `DISABLE_SPEED` | 未设 | 设为 `1` 分别关闭无效源探测 / 抓流探测 / 网络测速（临时调试用） |
| `VALIDATE_*` / `PROBE_*` | 见脚本 | 探测与抓流的超时、并发、单轮上限、总预算，详见脚本顶部注释 |
| `LOGO_BUDGET_SEC` | 20 | 图标校验单轮总预算；超时只省略剩余图标，不影响产物 |
| `FORCE_KEEP` | true | 所有源失败时保留旧 `tv.txt` |

---

## 🤖 自动更新

`.github/workflows/live-aggregator.yml` 已配好：每日 UTC 17:00（北京时间 01:00）自动跑，支持手动 `Run workflow`，自动安装 ffmpeg，仅内容变化时提交（需仓库开启 `contents: write` 权限）。

| 阶段 | 做什么 | 目的 |
|------|--------|------|
| **A · 快速通道** | 抓取 + 本地分组 + 黑名单 + 网络源内容校验和严格测速 + URL 去重，保存增强快照 | 网络源未通过测速不发布；断言通过才推送 |
| **B · 增强通道** | 复用快照与有效缓存，实测分辨率并再次执行严格筛选 | 不重复抓取；超时只损失优化，不影响已推送的已筛产物 |

---

## 📝 输出格式

tv.txt（TVBox 类壳子「直播」通用）：

```
茂哥TV,#genre#
幸福家,https://example.com/1.mp4

央视频道,#genre#
CCTV-1 综合,http://example.com/cctv1.m3u8
```

分组头 `分组名,#genre#`，条目 `节目名,播放地址`，分组间空行；支持 `http/https/rtsp/rtp/udp://`。`tv.m3u` 与 `tv.txt` 同组名、同条目、同顺序，均由脚本自动生成；普通组只使用标准语义分组，无法识别归属的节目不会进入产物。

---

## ❓ FAQ

<details>
<summary><b>怎么加直播源？</b></summary>

`sources.txt` 加一行 URL，脚本自动拉取、探测、合并。
</details>

<details>
<summary><b>为什么有些频道被剔除了？</b></summary>

可能命中黑名单、无法可靠分组或实测帧高 `< MIN_HEIGHT`。工作流中的网络源还必须通过内容校验和首包测速：超时、403/5xx、空首包、首包超过 `LAG_MAX_SEC`、预算未覆盖以及无法 HTTP 测速都会剔除。`local_tv.txt` 只参与分组，不做联网校验或测速；茂哥TV 仍独立置顶。
</details>

<details>
<summary><b>为什么排在前面的源在我的电视上放不出来？</b></summary>

工作流会先剔除内容校验或首包测速失败的网络源，再按速度排序；但海外服务器的实测仍不能保证每个国内网络都可播放。把你在本机确认可用的源写进 `local_tv.txt`，它们不参与工作流测速，并固定排在同频道网络源之前。
</details>

<details>
<summary><b>为什么不同来源的频道会合并在同一组？</b></summary>

所有来源统一按频道语义归入标准分组，不再使用「央视频道 / 央视频道2」这类源序号。同一频道只保留通过筛选的不同 URL，并按「本地节目优先 → 实测清晰度 → 首包耗时」排序（后两项由开关控制）；完整 URL 相同且本地也有时，始终保留本地条目。
</details>

<details>
<summary><b>所有源都挂了会怎样？</b></summary>

`FORCE_KEEP=true`（默认）保留上一次 `tv.txt`，脚本正常退出。
</details>

<details>
<summary><b>为什么 CCTV-1 只有一条？</b></summary>

`canonical.py` 把 `CCTV1 / CCTV-1 / CCTV-1 综合 / CCTV-1(720p)` 等别名归一后去重，`ci_assert.py` 在 CI 断言产物中不允许残留别名。
</details>

<details>
<summary><b>想立刻跑一次？</b></summary>

GitHub → Actions → Aggregate Live Sources → Run workflow，或本地：

```bash
python scripts/aggregate.py     # 需 ffmpeg 启用分辨率探测
python scripts/normalize_tv.py
```
</details>

---

<div align="center">

⭐ **觉得有用，欢迎 Star；有问题或建议，欢迎提 issue。**

</div>
