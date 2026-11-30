# 小能短剧 · xiaoneng-duanju

**V8 规则底座 + 六产物管线 + 单文件离线工作台 + 导演包导出。** 把一段剧本或小说改编成可直接投喂 **MiniMax H3 V8 Ref2VA** 的逐镜提示词包：创作锚点 → 剧本 → 分镜 → 资产图提示词 → 音色参考提示词 → H3 视频提示词，最后合成一个可双击打开的 HTML 工作台，并可一键导出能直接导入 ComfyUI 导演台的 `.mmxpack.zip`。

> 当前版本：**v1.6.10** —— 段级段间引导开关写入导演包（同场景连续才开、换场关），避免上一场景串入下一段；仓库文档与模板中的示例全部泛化，不绑定任何具体剧目。

---

## 工作流程图

```mermaid
flowchart TD
    A[输入：剧本 / 小说原文] --> B[立项锁逐项弹卡<br/>九项锁 src=user + 勾选凭证 + 时间戳<br/>写入 data.py 的 LOCK_LEDGER]
    B -.->|check_locks.py 机检 L1–L7| Bchk{九项锁齐全<br/>无代填?}
    Bchk -->|否| Bfail[FAIL · 禁止进入写剧本]
    Bchk -->|是| C[导演风格选择门<br/>点名 / 三候选 / 写实默认]
    C --> D["唯一真相源 _构建/data.py<br/>SYNOPSIS 七要素 + 镜头表 + 资产表<br/>+ LOOK_PHASE 阶段外观 + 整数秒时长"]
    D --> E[perf_data.py<br/>逐镜表演五元组]
    D --> F[build.py 生成六产物]
    E --> F

    F --> G0[00 故事梗概]
    F --> G1[01 剧本]
    F --> G2[02 分镜脚本]
    F --> G3[03 资产图提示词]
    F --> G4[04 音色参考提示词]
    F --> G5[05 H3 六段式提示词 + 逐镜 txt]

    G0 --> H[build_board.py]
    G1 --> H
    G2 --> H
    G3 --> H
    G4 --> H
    G5 --> H
    H --> I["单文件离线 HTML 工作台<br/>t0..t5 六标签 / 固定导航 / 深浅主题 / 一键复制"]

    G5 --> J[director_pack.py]
    J --> K["导出导演包 .mmxpack.zip<br/>提示词 + 时长 + 帧数 + 空素材槽<br/>+ 段级 continuityFromPrev"]

    I --> L[validate.py 确定性质量门<br/>首门=立项锁九项凭证]
    K --> L
    L -->|EXIT=0 才交付| I
    L -.->|锁台账 FAIL| Bfail

    K --> M[导入 ComfyUI 导演台]
    M --> N[逐镜上传资产图与参考音频]
    N --> O[批量生成视频]
```

---

## 能解决什么问题

| 痛点 | 本 skill 的做法 |
| --- | --- |
| 改编时剧情跑偏、忘了创作初衷 | `00 故事梗概` 写死 `SYNOPSIS` 七要素作为全剧锚点，后续所有产物不得偏离 |
| 短剧开头留不住人 | 开头 2–3 镜画外旁白钩子：先抛结论再发问，旁白只出声不出镜 |
| 资产图生成后还要做分镜图，耗时且没用 | **取消分镜图环节**，资产图直接作 H3 参考图 |
| H3 逐镜粘贴、逐镜设时长 | 看板一键导出导演包，导入后全片镜次的提示词/时长/帧数/素材槽一次成形 |
| 段间引导导致重复尾字、开头乱说话 | 提示词安全模式 v6 + 源码关音频 pin + 5 帧引导 + 台词限时收尾（已实测根治） |
| 段间引导把上一场景带进下一场景 | 段级开关按「同场景连续才开、换场关」写入导演包 |
| 角色受伤后旧身体特征仍在、换装后仍是初始衣着、道具全程在手 | `LOOK_PHASE` 按镜号阶段覆盖角色外观与空间锚，校验器逐镜对账 |
| 多人镜口型错乱 | `<Subject N>（SN）` 点名说话人、双人镜锁另一人闭口、台词逐字进 `<d>` 块 |

---

## 核心能力

### 1. 六产物管线（顺序不可跳步）

| 步 | 产物 | 工具 / 格式 |
| --- | --- | --- |
| 00 | `00_故事梗概.md` | `SYNOPSIS` 七要素：一句话梗概 / 创作初衷 / 主题 / 分集结构 / 人物弧光 / 开场钩子 / 改编铁律 |
| 01 | `01_剧本.md` | 原著台词逐字保留；开头 2–3 镜画外旁白钩子 |
| 02 | `02_分镜脚本.md` | 每镜整数秒 4–10s，一镜一段不合并；台词 ≤26 字/镜 |
| 03 | `03_资产图提示词.md` | Qwen Image 2.1：角色 3:4 上下分区五视图 + 场景镜头视角无人空镜 + 道具单张 |
| 04 | `04_音色参考提示词.md` | Qwen3-TTS VoiceDesign：`基础音色, 音色质感, 情感状态, 风格场景, 自定义描述.` |
| 05 | `05_H3视频提示词.md` + `逐镜投喂/*.txt` | MiniMax H3 V8 Ref2VA 六段式投喂原文 |

### 2. 单文件离线 HTML 工作台

`00_新管线工作台.html`：六标签固定顺序 `t0 故事梗概 → t1 剧本 → t2 分镜 → t3 资产图 → t4 音色 → t5 H3 投喂原文`，默认打开 `t0`。标题与标签栏固定、只内容区滚动；每条提示词一键复制；深浅主题切换写入 `localStorage`，首屏无闪烁。无外链 CSS/JS，`file://` 直接可用。格式已锁定，校验器有硬门。

### 3. 一键导出导演包

看板头部「导出导演包」按钮生成 `.mmxpack.zip`，结构与导演台 `director/pack.py` 对齐：

```text
{TITLE}_导演包.mmxpack.zip
├── pack.json
├── shared_params/shared_params.json
├── asset_groups/01..NN/group.json   # 提示词、时长、帧数、空素材槽、段级引导开关
└── timeline.json                    # 完整时间轴 + 全局引导参数
```

导入导演台后一次生成全部分镜与时间设置；素材槽留空，只需逐镜上传资产图与音频。帧数按导演台公式 `max(5, round(sec*24))` 上吸附到 `17k+5`（4s→107 帧、5s→124 帧）。

### 4. 段内槽位重编号

`<Subject N>` / `<Picture N>` 按**本镜出现顺序**从 1 递增，每镜重新起排；`(SN)` 同步；参考音频按定义行顺序占 `<audio 1>` / 2 / 3。上一段复现区引用本镜未挂载的主体时自动退化为纯名称，不留未定义占位符。

### 5. 跨镜视觉连续性（`LOOK_PHASE`）

不止道具：身体特征变化（受伤 / 伤痕）、衣着换装、手持物得失、站位朝向、场景空间都按镜号阶段覆盖。下面是一段**通用示例**（角色 1 在第 12 镜受伤、第 48 镜换装；角色 3 的手持物在第 8 镜后不再出现）：

```python
LOOK_PHASE = {
  1: [(12, "…左颊带伤…", "…左颊带伤…"), (48, "…后期正装…", "…后期正装…")],
  2: [(48, "…后期便装…", "…后期便装…")],
  3: [(8, None, "…（不持该物件）")],
}
```

主体定义与 retention 统一走 `imgfx_of(s,n)` / `look_of(s,n)`；校验器对登记阶段的外观词与空间锚逐镜对账，过期即 FAIL。

### 6. 段间引导安全模式 v6.1

**根治乱说话**（已实测）：

| 根因 | 解法 |
| --- | --- |
| 音频 latent pin（源码写死 24 帧窗口）导致重复尾字 | 导演台源码补丁 `PIN_CONTINUITY_AUDIO=False`，保留视频 pin |
| 视频 pin 钉到上段「张嘴画面」，模型自编一句台词 | 引导镜台词写显式时间窗：说完点 = 总时长 − 1.7s 段尾定格，上段结尾安静 |
| 非 `<d>` 区说话语义词（连否定式也算）激活说话意图但无内容可念 | summary / 复现区 / 段尾 / soundscape 只写正向画面，**说话语义只在 `<d>` 那一句** |

**段级开关（v1.6.9 新增）**：`shot_guide(s)` = 全局开 + `dur≥6s` + 非首镜 + **与前镜 `scene` 相同**。导演包每段 `continuityFromPrev` 写显式布尔（不写 `null`，导演台会把 null 当作默认开启）：

- 同场景连续镜 → `true`，保持视频连续性；
- 换场景 / 切镜 / ≤5s 短镜 / 首镜 → `false`，避免上一场景画面 pin 进下一段。

判定口径为「同场景即连续」：景别或机位变化不额外关闭。全局参数写入 `output`：`continuityEnabled=true`、`continuityOverlapFrames=5`、`continuityMode=guide`、`continuityRedraw=0.10`、`continuityKeepTail=true`。

### 7. 导演风格与逐镜微表演

内置 **20 位导演风格镜片库**、情绪微表演 / 打戏四铁律 / 类型片 tone dial / F1–F19 失败诊断。调用时先询问或按剧情自动选风格，只把镜头 / 光色 / 剪辑 / 表演参数转译为可执行描述注入提示词，**风格名不进正文**；写实底、推镜 ≤15%、景别 ≥4 类、frame 与 camera 一致四条硬门不变。

每镜手写「情绪 / 表情 / 眼神 / 本镜微变 / 镜头语言」五元组，微表演按「台词前信号 → 台词中声线 → 台词后余韵」展开。

### 8. 确定性质量门

`scripts/validate.py` 首门是**立项锁九项凭证门**：九项锁须 `src=user` + 用户勾选凭证 `ev` + 时间戳 `ts`，缺项 / 代填 / 无凭证 / 值域非法即 FAIL（`check_locks.py` 提供 `--format` 模板、`--self-test` 自测、`python check_locks.py <md>` 单文件检查）。其余覆盖：六段齐全、整数秒 4–10s、一镜到底、段内槽位对齐、台词逐字、口型锁、参考音频仅定义一次、五视图格式、禁用字段、段间引导三门、道具连续性、跨镜阶段外观、英文残留、HTML 六标签 / 布局 / 主题门、导演包门与**段级同场景引导门**。任一失败退出码非 0。

---

## 安装

1. 下载本仓库或 `dist/` 下最新分发包。
2. 解压到 WorkBuddy 的 skill 目录：
   ```text
   ~/.workbuddy/skills/xiaoneng-duanju/
   ├── SKILL.md
   ├── scripts/
   ├── references/
   └── assets/project_template/
   ```
3. 在 WorkBuddy 中说「用 xiaoneng-duanju 做短剧」并贴入剧本，或直接说「改编成短剧工作台」。

---

## 使用流程

```bash
# 1. 复制模板到项目构建目录，改 data.py / perf_data.py（单一真相源）
cp ~/.workbuddy/skills/xiaoneng-duanju/assets/project_template/*.py <项目>/_构建/
cd <项目>/_构建

# 2. 导演风格选择门（可选：--script "<梗概>" 出候选 / --style <slug> 出参数）
python <skill目录>/scripts/select_director.py --script "<故事梗概>"

# 3. 生成全部产物
python build.py
python build_board.py        # 看板内嵌导演包
python director_pack.py      # 单独重出 zip

# 4. 交付前全量校验（退出码 0 才算完成）
python validate.py
```

产物在 Markdown / txt 里**不要手改**：所有内容由 `_构建/data.py`（镜头、台词、资产、阶段外观、时长、引导判定）+ `perf_data.py`（表演）一次生成，改数据后整体重建。

拿到导演包后：在看板点「导出导演包」下载 zip → 导入 ComfyUI 导演台 → 逐镜上传资产图与音频 → 设置段间引导 5 帧 / 引导+重绘 0.10 / 保完整开 → 生成。若出现尾字重复，需给 `executor_core.py` 打 `PIN_CONTINUITY_AUDIO=False` 补丁。

---

## 目录结构

```text
xiaoneng-duanju/
├── SKILL.md                       # 执行规则、立项锁、六产物管线、看板格式、铁律
├── scripts/
│   ├── select_director.py         # 20 位导演风格选择门
│   ├── build.py                   # 六产物 + 逐镜 txt 生成器
│   ├── build_board.py             # 六标签离线看板生成器
│   ├── director_pack.py           # .mmxpack.zip 导演包生成器（段级引导开关）
│   ├── check_locks.py             # 立项锁九项凭证机检（L1–L7）
│   └── validate.py                # 全量确定性校验器（首门=立项锁门）
├── assets/project_template/       # 新项目数据模板（data.py / perf_data.py / asset_observer.py）
├── dist/                          # 版本分发包
└── references/
    ├── v8-inheritance.md          # V8 继承内容索引
    ├── i2va-pipeline.md           # 六产物管线 SOP
    ├── prompt-formats.md          # 各产物提示词字段规范
    ├── performance-camera.md      # 逐镜表演五元组 + 镜头语言
    ├── director-styles.md         # 20 位导演风格镜片库
    ├── directing-techniques.md    # 导演技巧方法库
    └── pitfalls.md                # 踩坑库
```

---

## 依赖

| 环节 | 依赖 |
| --- | --- |
| 管线编排 | WorkBuddy + 本 skill（纯 Python 脚本，无 API key） |
| 资产图 | ComfyUI + Qwen Image 2.1 |
| 参考音频 | ComfyUI + Qwen3-TTS VoiceDesign |
| 视频生成 | ComfyUI-MiniMaxH3-Director（MiniMax H3 V8 Ref2VA） |
| 帧网格 | 24 FPS，整数秒 4–10s，帧数对齐 `17k+5` |

---

## 版本要点

- **v1.6.10**：文档与模板示例全部泛化，不绑定具体剧目；README 增加工作流程图。
- **v1.6.9**：段级引导开关写入导演包，按「同场景连续才开」写显式 `continuityFromPrev`；校验门逐段对账；`shot_guide` 增加场景门。
- **v1.6.8**：`<Subject N>/<Picture N>` 改为段内槽位重编号；新增导演包一键导出。
- **v1.6.7**：`LOOK_PHASE` 跨镜视觉连续性（身体特征 / 衣着 / 手持物 / 空间）。
- **v1.6.5+**：段间引导安全模式 v5→v6（源码关音频 pin、5 帧、非 `<d>` 区零说话语义、台词限时收尾）。

MIT License。
