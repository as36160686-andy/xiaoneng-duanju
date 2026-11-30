# 小能短剧 · xiaoneng-duanju

**V8 规则底座 + 六产物管线 + 单文件离线工作台 + 导演包导出。** 把一段剧本或小说改编成可直接投喂 **MiniMax H3 V8 Ref2VA** 的逐镜提示词包：创作锚点 → 剧本 → 分镜 → 资产图提示词 → 音色参考提示词 → H3 视频提示词，最后合成一个可双击打开的 HTML 工作台，并可一键导出能直接导入 ComfyUI 导演台的 `.mmxpack.zip`。

> 当前版本：**v1.6.18** —— 通用化清理：移除所有具体剧目绑定（剧情、人物、专属音色与发声体），无资产号发声体改为数据驱动的 `FREE_SPEAKER_*` 通用能力；导演风格参数按镜型注入（`STYLE_SHOT_PROFILES`：action / emotion / dialogue / silent），无打戏剧本不会写进「快切连打 / 武戏节奏」；开场钩子三选一、21 位风格库、官方 14 档分辨率、段间引导全局关闭继续生效。示例全部泛化，不绑定任何具体剧目。

---

## 工作流程图

```mermaid
flowchart TD
    A[输入：剧本 / 小说原文] --> B[立项锁逐项弹卡<br/>九项锁 src=user + 勾选凭证 + 时间戳<br/>写入 data.py 的 LOCK_LEDGER]
    B -.->|check_locks.py 机检 L1–L7| Bchk{九项锁齐全<br/>无代填?}
    Bchk -->|否| Bfail[FAIL · 禁止进入写剧本]
    Bchk -->|是| C[导演风格选择门<br/>点名 / 三候选 / 写实默认]
    C --> C2["开场钩子模式选择门<br/>narration 旁白 / in_scene 入戏 / none 无钩子<br/>按剧本内容决定，旁白非必选"]
    C2 --> D["唯一真相源 _构建/data.py<br/>SYNOPSIS 七要素 + HOOK_MODE + 镜头表 + 资产表<br/>+ LOOK_PHASE 阶段外观 + 整数秒时长"]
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
    J --> K["导出导演包 .mmxpack.zip<br/>提示词 + 时长 + 帧数 + 空素材槽<br/>引导全关 + 比例 8 档 / 官方分辨率 14 档"]

    I --> L[validate.py 确定性质量门<br/>首门=立项锁九项凭证]
    K --> L
    L -->|EXIT=0 才交付| I
    L -.->|锁台账 FAIL| Bfail

    K --> M[导入 ComfyUI 导演台]
    M --> N[公共池自动挂好资产图与参考音频；无需逐镜上传]
    N --> O[批量生成视频]
```

---

## 能解决什么问题

| 痛点 | 本 skill 的做法 |
| --- | --- |
| 改编时剧情跑偏、忘了创作初衷 | `00 故事梗概` 写死 `SYNOPSIS` 七要素作为全剧锚点，后续所有产物不得偏离 |
| 短剧开头留不住人 | 开场钩子按剧本内容三选一：画外旁白（先抛结论再发问）/ 剧中人物入戏 / 直接入正片；旁白非必选，不适用于写实沉浸型剧本时零旁白 |
| 资产图生成后还要做分镜图，耗时且没用 | **取消分镜图环节**，资产图直接作 H3 参考图 |
| H3 逐镜粘贴、逐镜设时长 | 看板一键导出导演包，导入后全片镜次的提示词/时长/帧数/素材槽一次成形 |
| 段间引导带来尾帧/首帧叠加、声音错乱 | 引导全局关闭：`continuityEnabled=false` + 全段 `continuityFromPrev=false` + H3 无引导残留 |
| 同场景同人物被拆成多镜、切镜生硬 | 严格合并：同集/同场景/同人物/同说话人且 ≤10s、≤26 字必须并成一镜 |
| 同场景推拉造成过渡不连贯 | 同场景固定机位禁推拉；换场按剧情需要才用推拉（≤15%） |
| 角色受伤后旧身体特征仍在、换装后仍是初始衣着、道具全程在手 | `LOOK_PHASE` 按镜号阶段覆盖角色外观与空间锚，校验器逐镜对账 |
| 多人镜口型错乱 | `<Subject N>（SN）` 点名说话人、双人镜锁另一人闭口、台词逐字进 `<d>` 块 |

---

## 核心能力

### 1. 六产物管线（顺序不可跳步）

| 步 | 产物 | 工具 / 格式 |
| --- | --- | --- |
| 00 | `00_故事梗概.md` | `SYNOPSIS` 七要素：一句话梗概 / 创作初衷 / 主题 / 分集结构 / 人物弧光 / 开场钩子 / 改编铁律 |
| 01 | `01_剧本.md` | 原著台词逐字保留；开场钩子按 `HOOK_MODE` 三选一（旁白 / 入戏 / 无钩子） |
| 02 | `02_分镜脚本.md` | 每镜整数秒 4–10s，同场景同人物严格合并成一镜；台词 ≤26 字/镜；同场景禁推拉 |
| 03 | `03_资产图提示词.md` | Qwen Image 2.1：角色 3:4 上下分区五视图 + 场景镜头视角无人空镜 + 道具单张 |
| 04 | `04_音色参考提示词.md` | Qwen3-TTS VoiceDesign：`基础音色, 音色质感, 情感状态, 风格场景, 自定义描述.` |
| 05 | `05_H3视频提示词.md` + `逐镜投喂/*.txt` | MiniMax H3 V8 Ref2VA 六段式投喂原文 |

### 2. 单文件离线 HTML 工作台

`00_新管线工作台.html`：六标签固定顺序 `t0 故事梗概 → t1 剧本 → t2 分镜 → t3 资产图 → t4 音色 → t5 H3 投喂原文`，默认打开 `t0`。标题与标签栏固定、只内容区滚动；每条提示词一键复制；深浅主题切换写入 `localStorage`，首屏无闪烁。无外链 CSS/JS，`file://` 直接可用。格式已锁定，校验器有硬门。

### 3. 一键导出导演包

看板头部选「画面比例 / 分辨率」后点「导出导演包」生成 `.mmxpack.zip`，结构与导演台 `director/pack.py` 对齐：

```text
{TITLE}_导演包.mmxpack.zip
├── pack.json
├── shared_params/shared_params.json
├── shared_params/PictureN.<ext>     # 资产图本体（导入后公共池直接挂好）
├── shared_params/AudioN.<ext>       # 参考音频本体（N=音色资产号+1，导入后公共池直接挂好）
├── asset_groups/01..NN/group.json   # 提示词、时长、帧数、该镜全局素材槽、段级引导开关
└── timeline.json                    # 完整时间轴 + 全局引导参数
```

导入导演台后一次生成全部分镜与时间设置；公共参数 `commonEnabled=true`，图/音频各 30 槽公共池随包挂好，每镜只引用本镜用到的全局号（图≤9、音频≤3），无需逐镜上传。帧数按导演台公式 `max(5, round(sec*24))` 上吸附到 `17k+5`（4s→107 帧、5s→124 帧）。

**把生成的资产图与参考音频放进包里**：
- 图：Qwen Image 出的图按 `图1.png … 图21.png` 放到项目根 `资产图/`（或 `asset_images/`、`assets/`），也可在 `data.py` 设 `ASSET_IMAGE_DIR` / `ASSET_IMAGES={图号:路径}`，或设环境变量 `MINIMAX_ASSET_IMAGE_DIR`。
- 音频：Qwen3-TTS 出的 wav 按 `音频0_旁白.wav … 音频N_角色名.wav`（N=音色资产号）放到项目根 `音频/`（或 `audio/`、`资产图/`），也可在 `data.py` 设 `VOICE_AUDIO_DIR` / `VOICE_AUDIOS={音色号:路径}`，或设环境变量 `MINIMAX_VOICE_AUDIO_DIR`。

重新 `python build.py && python build_board.py && python director_pack.py` 即写入 `shared_params/PictureN.<ext>` / `AudioN.<ext>`；没找到的槽保留空位。H3 官方单次最多 9 图 / 3 音频，导演台会在执行前把这镜引用的全局号压缩成 `<Picture 1..k>` / `<Audio 1..j>`。

**画面比例 / 分辨率（v1.6.12 起，v1.6.14 开放官方全档位）**：两档下拉写在 `pack.json` 与 `timeline.json` 的 `output.aspectRatio / megapixels / multiple / width / height`，与导演台 `ResolutionSelector` 同源：

| 比例（8 档） | 1:1 | 2:3 | 3:2 | 3:4 | 4:3 | 9:16 | 16:9 | 21:9 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.4MP | 640×640 | 544×800 | 800×544 | 576×736 | 736×576 | 480×864 | **864×480** | 992×416 |

分辨率开放 H3 官方 16:9 参考表 **全 14 档**：`0.2→608×352`、`0.3→736×416`、`0.4→864×480`、`0.5→960×544`、`0.6→1056×608`、`0.7→1152×640`、`0.8→1216×672`、`0.9→1280×736`、`0.98→1344×768`、`1.0→1376×768`、`1.2→1504×832`、`1.5→1664×928`、`1.8→1824×1024`、`2.0→1920×1088`；默认 16:9 + 0.4MP。宽高 = `Math.round(比例分量 × √(MP×1048576/(wr×hr)) / 32) × 32`，JS 端用内嵌 CRC32 + store zip 重建器直接生成 zip，离线可用。校验器逐档对账官方表，档位缺漏或公式漂移即 FAIL。非默认档位的文件名带 `_{比例}_{MP}MP`，默认档位下载内嵌包（字节与磁盘包完全一致）。需要在项目里改默认档位时，在 `_构建/data.py` 设 `PACK_ASPECT` / `PACK_MEGAPIXELS`。

### 4. 全局递增编号（v1.6.20，图/音频对称，覆盖早期段内重排）

`<Subject N>` / `<Picture N>` / `(SN)` 的 N = **资产图全局号**（图1..图30），全片一致、跨镜不重排：S01 引用资产[12,15] 就写 `<Subject 12>`/`<Picture 12>` 与 `<Subject 15>`/`<Picture 15>`。参考音频对称：`<audio N>` 的 N = **音色资产号+1**（旁白=1、角色1=2…，与 `<Audio N>` 对齐），全片一致、跨镜不重排；`renumber_h3` 把定义行的音色号 0-based 统一 +1 转全局号。单镜引用须 图≤9 / 音频≤3（H3 官方上限）；导演台公共池图/音频各挂 30 槽，执行前自动只取本镜引用到的并压缩成 H3 位置编号 `<Picture 1..k>` / `<Audio 1..j>`。复现区引用本镜未挂载的主体时只在 `guide_head` 写纯名称，不留未定义占位符。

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

### 6. 段间引导全局关闭 + 前端顺滑规则（v1.6.13）

实测继续开引导仍会产生尾帧/首帧叠加与声音错乱，因此**默认全关**，不再靠 pin 衔接：

| 层 | 关闭口径 |
| --- | --- |
| 数据 | `GUIDE_FRAMES=0`，`shot_guide(s)` 默认 `False`（仅显式 `guide=True` 且档位合法才可能开） |
| H3 | 不写复现区 / `From … without a cut` / 时间窗 / 段尾定格，每镜干净独立生成 |
| 导演包 | `output.continuityEnabled=false`、`continuityOverlapFrames=0`，全段 `continuityFromPrev=false`（显式布尔，绝不写 `null`） |
| 导演台 | 源码 `PIN_CONTINUITY_AUDIO=False` 补丁仍是前置条件，防音频 latent 泄漏 |

顺滑衔接改由两条前端规则保证：

1. **严格合并**（`scripts/shot_merge.py`）：相邻镜同集、同场景、同人物集合、同说话人，且合并后 ≤10s、台词合计 ≤26 字 → 必须并成一镜。说话人不同绝不合并，避免一段两声音绑定错乱。合并后重排镜号与 `DUR_BY_NO/PERF/LOOK_PHASE`，台词逐字不改写。
2. **同场景禁推拉**：同场景镜用固定机位/固定景别（`strip_push`），H3 正文补「固定机位、固定景别、画面稳定」；换场首镜按剧情需要才用推拉，并非每个换场都用，全片推拉 ≤15%。

显式重开引导（非默认）需同时满足合法 `GUIDE_FRAMES` 档位与逐镜 `guide=True`，此时恢复 v6 安全模式（5 帧 + 非 `<d>` 区零说话语义 + 台词限时收尾 + 关音频 pin）。校验门按「实际是否有一镜开启」判定，避免档位开着却全关时包与提示词不一致。

### 7. 导演风格与逐镜微表演

内置 **21 位导演风格镜片库**、情绪微表演 / 打戏四铁律 / 类型片 tone dial / F1–F19 失败诊断。调用时先询问或按剧情自动选风格，只把镜头 / 光色 / 剪辑 / 表演参数转译为可执行描述注入提示词，**风格名不进正文**；写实底、同场景禁推拉、换场推拉 ≤15%、景别 ≥4 类、frame 与 camera 一致五条硬门不变。

每镜手写「情绪 / 表情 / 眼神 / 本镜微变 / 镜头语言」五元组，微表演按「台词前信号 → 台词中声线 → 台词后余韵」展开。

### 8. 确定性质量门

`scripts/validate.py` 首门是**立项锁九项凭证门**：九项锁须 `src=user` + 用户勾选凭证 `ev` + 时间戳 `ts`，缺项 / 代填 / 无凭证 / 值域非法即 FAIL（`check_locks.py` 提供 `--format` 模板、`--self-test` 自测、`python check_locks.py <md>` 单文件检查）。其余覆盖：六段齐全、整数秒 4–10s、一镜到底、段内槽位对齐、台词逐字、口型锁、参考音频仅定义一次、五视图格式、禁用字段、**严格合并门**、**同场景禁推拉门**、**引导全局关闭门**、道具连续性、跨镜阶段外观、英文残留、HTML 六标签 / 布局 / 主题门、导演包门与**分辨率比例档位门**。任一失败退出码非 0。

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

拿到导演包后：在看板点「导出导演包」下载 zip → 导入 ComfyUI 导演台（公共池图/音频各 30 槽、资产图与参考音频已随包挂好，无需逐镜上传）→ **段间引导保持关闭**（包内已写 `continuityEnabled=false`，逐段 `continuityFromPrev=false`）→ 生成。若显式重开引导，需给 `executor_core.py` 打 `PIN_CONTINUITY_AUDIO=False` 补丁，并使用 5 帧 / 引导+重绘 0.10 / 保完整开。

---

## 目录结构

```text
xiaoneng-duanju/
├── SKILL.md                       # 执行规则、立项锁、六产物管线、看板格式、铁律
├── scripts/
│   ├── select_director.py         # 21 位导演风格选择门
│   ├── build.py                   # 六产物 + 逐镜 txt 生成器
│   ├── build_board.py             # 六标签离线看板生成器
│   ├── director_pack.py           # .mmxpack.zip 导演包生成器（引导全关 + 比例/分辨率档位）
│   ├── shot_merge.py              # 严格合并 + 同场景去推拉规则
│   ├── check_locks.py             # 立项锁九项凭证机检（L1–L7）
│   └── validate.py                # 全量确定性校验器（首门=立项锁门）
├── assets/project_template/       # 新项目数据模板（data.py / perf_data.py / asset_observer.py / shot_merge.py）
├── dist/                          # 版本分发包
└── references/
    ├── v8-inheritance.md          # V8 继承内容索引
    ├── i2va-pipeline.md           # 六产物管线 SOP
    ├── prompt-formats.md          # 各产物提示词字段规范
    ├── performance-camera.md      # 逐镜表演五元组 + 镜头语言
    ├── director-styles.md         # 21 位导演风格镜片库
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

- **v1.6.21**：导演台图片/音频公共池上限 21→30（Python/JS 双源常量、pack.py 正则、i18n 文案同步；H3 单次仍是 ≤9 图 / ≤3 音频，执行前压缩不变）；修复提示词 chip 中已 @ 的空槽被误判 missing 而显示虚线+删除线的问题——池内槽位一律绿实线、有图显示缩略图无图显示 glyph，仅池外槽号才虚线。
- **v1.6.20**：参考音频与图片对称改造——`<audio N>` 的 N=音色资产号+1 全局号（跨镜不重排，`renumber_h3` 统一 +1）；导演台公共池音频槽 3→21、新增 `director/audio_global_refs.py` 执行前把全局音频号压成 `<Audio 1..j>`（≤3）；导演包随包写入 `shared_params/AudioN.<ext>` 并装音频公共池/段级槽；校验器加音频全局号/公共池/段级槽位硬门。
- **v1.6.19**：`<Subject N>/<Picture N>/（SN）` 改为全片一致的资产图全局号（覆盖 v1.6.8 段内重排）；导演台公共参数池扩到 21 槽并启用，资产图随导演包写入 `shared_params/PictureN.<ext>`，导入即挂好、无需逐镜上传；每镜只引用 ≤9 张，执行前由导演台压缩到 H3 位置编号；校验器加全局号/公共池/段级槽位硬门。
- **v1.6.15**：导演风格库 20 → 21 位，新增徐克（`tsui_hark`：低机位仰拍/烟火灯笼实光/身段先于表情/4–6s 快切连打，参数按同场景禁推拉硬门转译）。
- **v1.6.16**：画外旁白改为可选项——新增 `HOOK_MODE`（`narration` / `in_scene` / `none`）；非旁白模式自动不生成音频0_旁白.wav、H3 无旁白句式，校验器按模式硬门对账 tag、speaker 与产物残留。
- **v1.6.17**：风格参数按镜型匹配——`STYLE_SHOT_PROFILES` 分 action / emotion / dialogue / silent，顶层 `STYLE_OVERRIDE` 只作通用档；无打戏的剧本不会注入快切连打、武戏节奏。徐克风格库同步改为条件触发，校验器逐镜对账。
- **v1.6.18**：彻底通用化——清除全部剧目绑定（剧情示例、人名、专属音色、风格关键词里的具体人物关系）；写死的动物发声镜改为通用的无资产号发声体机制（`VOICE_LABEL` 标「无资产号」+ `FREE_SPEAKER_LOOK/NAME/VOICE/MOUTH` 数据驱动，旧 `BIRD_*` 仅作兼容别名）；模板示例全部改为中性占位。
- **v1.6.14**：导演包分辨率下拉开放 H3 官方 16:9 表全 14 档（0.2 → 2.0 MP，逐档输出与官方一致）；校验器加官方表逐档对账门，档位缺漏/公式漂移即 FAIL。
- **v1.6.13**：段间引导全局默认关闭（尾帧/首帧叠加与声音错乱仍发生）；新增 `shot_merge.py` 严格合并（同场景同人物同说话人且 ≤10s、≤26 字并成一镜）与同场景禁推拉；校验器加合并门 / 推拉门 / 引导关闭门；模板与示例项目按新规则重排。
- **v1.6.12**：导演包导出增加画面比例（8 档）与分辨率（0.4/0.8/1.0/2.0 MP）下拉，按导演台 ResolutionSelector 公式实时算宽高并重建 zip；校验门覆盖档位字段与文件源一致性。
- **v1.6.11**：立项锁九项机检（`check_locks.py` + `LOCK_LEDGER`）写入交付首门；负向测试通过。
- **v1.6.10**：文档与模板示例全部泛化，不绑定具体剧目；README 增加工作流程图。
- **v1.6.9**：段级引导开关写入导演包，按「同场景连续才开」写显式 `continuityFromPrev`；校验门逐段对账；`shot_guide` 增加场景门。
- **v1.6.8**：`<Subject N>/<Picture N>` 改为段内槽位重编号；新增导演包一键导出。
- **v1.6.7**：`LOOK_PHASE` 跨镜视觉连续性（身体特征 / 衣着 / 手持物 / 空间）。
- **v1.6.5+**：段间引导安全模式 v5→v6（源码关音频 pin、5 帧、非 `<d>` 区零说话语义、台词限时收尾）。

MIT License。
