---
name: xiaoneng-duanju
version: "1.6.23"
agent_created: true
description: "【小能短剧 · V8 规则底座 + 六产物管线】把一段剧本/小说改编为可直接投喂的短剧提示词包，最终以单文件离线 HTML 工作台交付。规则底座继承 v8-manju-laoli（立项锁系统 / 剧本六阶段 / 画风库 / 角色设定图资产 / 镜头语言 / 质量门），产出管线为「资产图直接参考生视频」六产物：00故事梗概（创作初衷锚点，全剧不得偏离）→ ①剧本（开场钩子模式可选：画外旁白 / 剧中人物入戏 / 无钩子，按剧本内容三选一）→ ②分镜脚本 → ③资产图提示词（Qwen Image 2.1 文生图）→ ④音色参考提示词（Qwen3-TTS VoiceDesign 节点格式）→ ⑤H3 视频提示词（MiniMax H3 V8 Ref2VA，资产图作参考图；参考音频按 H3 无映射模式写 `<audio N>`、只在 subject_definitions 开头定义一次、正文靠说话人 ID `(SN)` 自动绑定不再手动 @、每镜整数秒 4–10s（同场景同人物严格合并成一镜）；H3 占位符用全片一致的资产图全局号（<Subject 11>/<Picture 11> 即图11，跨镜不重排；音频同样全局号 <audio N> 的 N=音色资产号+1、跨镜不重排；导演台公共池图/音频各 30 槽、执行前自动压缩到 H3 的 ≤9 图 / ≤3 音频位置编号）；看板头部「导出导演包」一键生成 .mmxpack.zip（公共参数启用、资产图与参考音频二进制随包挂载，导入导演台后图/音频槽直接挂好，无需逐镜上传；段间引导全局关闭（continuityEnabled=false、全段 continuityFromPrev=false））；跨镜视觉连续性（v1.6.7：LOOK_PHASE 按镜号阶段覆盖角色外观，防受伤/换装/道具穿帮）；段间引导全局关闭（v1.6.13 用户裁定）：尾帧/首帧叠加与声音错乱仍发生，改为严格合并（同场景/同人物/同说话人且≤10s（实测 >10s 段尾会崩的硬上限）、≤40字并成一镜）+ 同场景固定机位禁推拉来保证衔接顺滑）→ HTML 六标签工作台（t0 故事梗概 + t1..t5 五步产物 + 一键复制 + 深浅主题切换（头部按钮/localStorage 记忆/无闪烁初始化），看板格式已锁定）。已取消分镜图环节（资产图→分镜图耗时且未解决需求）。内置写实风格底、角色设定图（3:4 上下分区五视图）、双人镜说话人锁定与对口型、画外旁白出声不出镜、逐镜表演（情绪/表情/眼神/微变）、镜头语言、一键复制。内置 21 位导演风格镜片与情绪微表演/打戏/类型片技巧库：调用时先向用户询问或按剧情自动选择风格，再转译为可执行参数注入提示词（风格名不进正文、写实底、同场景禁推拉、换场推拉≤15%硬门不变）。触发场景：短剧/漫剧改编、分镜脚本、资产图提示词、Qwen3-TTS 音色参考提示词、MiniMax H3 参考图生视频提示词、可复制的离线 HTML 看板。用户说「用 xiaoneng-duanju 做短剧」「改编成短剧工作台」或贴剧本要求走资产图生视频管线时触发。"
---

# 小能短剧 · xiaoneng-duanju

**V8 规则底座 + 六产物管线 + HTML 工作台交付**。以 `v8-manju-laoli` 的立项锁系统与专业规则为底座，产出端采用「资产图直接参考生视频」六产物管线（00 故事梗概 → 剧本 → 分镜脚本 → 资产图提示词 → 音色参考提示词 → H3 V8 Ref2VA 视频提示词），H3 直接把资产图作参考图生成视频（不再经分镜图环节——该环节耗时且未解决需求）。全部提示词中文、可直接复制，最终交付单文件离线 HTML；**看板格式见第 3.1 节，已锁定，不得增减标签或改动结构**。

## 一、执行规则（AI 必读）

1. **开工硬门（继承 V8 · v1.6.11 起脚本强制）**：收到短剧需求，先逐项弹卡取得用户对全部立项锁的勾选，把九项锁写进项目 `_构建/data.py` 的 `LOCK_LEDGER` 常量（台账块格式见模板，或 `--format` 取），九项须 `src=user` + `ev` 用户勾选凭证 + `ts` 日期。**禁止代填、禁止「按推荐走」跳过**。`scripts/check_locks.py` 机检九项，`scripts/validate.py` 交付门第一道就是锁台账门：缺台账 / 缺项 / src≠user / 无凭证 / 无时间戳 / 值域非法 / 重复锁项 → FAIL，错误数非 0 不予交付。锁项与适配口径见 `references/v8-inheritance.md`。
1b. **第零步 · 导演风格选择门（新增，不可跳过）**：锁台账过后、写剧本之前，必须确定本片导演风格与技巧：
   - **用户点名风格/导演** → 直接用（`python scripts/select_director.py --style <slug>` 取参数块）。
   - **用户未指定** → 用 `python scripts/select_director.py --script "<剧本或梗概>"` 得到 3 个候选，向用户询问「选哪个：A / B / C / 保持写实默认？」；用户说"你定"则取第 1 候选。
   - **用户明确要写实/没时间选** → `DIRECTOR_STYLE = None`，保持现状零回归。
   选中后把脚本输出的两行 `DIRECTOR_STYLE` / `STYLE_OVERRIDE` 粘贴进项目 `_构建/data.py`。21 位风格与剧情映射见 `references/director-styles.md`；情绪微表演/打戏/类型片技巧见 `references/directing-techniques.md`。
1c. **开场钩子模式选择门（v1.6.16，画外旁白非默认必选）**：读完剧本后按内容判断并让用户确认 `HOOK_MODE`：开篇即强冲突对白 / 原著已有第一人称独白 / 写实生活流 → 推荐 `in_scene`（零旁白）；开篇本身即名场面 → 推荐 `none`；大跨度叙事 / 回忆视角 / 原著带评述口吻 → 推荐 `narration`。用户点名则用用户的；用户说「按内容定」则取推荐值并把理由写进 `SYNOPSIS['hook']`。选定后写进 `data.py` 的 `HOOK_MODE`，钩子镜 tag / speaker 必须配套。禁止不问内容就默认加旁白。
2. **唯一权威**：V8 的立项锁 / 剧本六阶段 / 画风库 / 镜头语言规则以 `v8-manju-laoli` 目录内原文为准；本 skill 的产出格式以 `references/` 四份格式规范为准。两者冲突时：规则问 V8，格式问本 skill。
3. **管线不可跳步**：六产物必须顺序产出。先在 `SYNOPSIS` 写死创作初衷锚点，再写剧本开场钩子与分镜脚本；资产图提示词随分镜脚本写，H3 提示词在资产图规格定稿后写。禁止先写 H3 再倒推资产图。无分镜图环节。
4. **单一真相源**：所有产物由 `_构建/data.py`（数据，含 `SYNOPSIS` / 导演风格 / 开场钩子镜）+ `perf_data.py`（表演）一次生成，禁止在 md 里手改。改数据 → 重建全部。
5. **脚本工作目录**：所有命令在 `_构建/` 下执行；脚本模板在 `scripts/`，新项目先复制 `assets/project_template/` 到项目 `_构建/` 再改数据。
6. **交付前总检**：跑 `scripts/validate.py`，**立项锁台账门（首门）** + 台词逐字覆盖 / 角色设定图格式 / 口型锁定 / 表演镜头 / 禁用字段 / HTML 同步 全绿才可交付。开工前也可单独跑 `python scripts/check_locks.py <立项包.md>` 或 `python scripts/check_locks.py --self-test` 自检。
6b. **跨镜视觉连续性铁律（用户裁定 2026-11-30，不止道具）**：跨段穿帮不只是道具消失，还包括**身体特征（受伤/伤痕）、衣着换装（数年后）、手持物（只在某段出现）、站位朝向、场景空间**。根因是角色外观只写一份 `LOOK/IMGFX` 基准，H3 把"受伤后仍写旧身体特征全程保留"这类旧特征持续画进后续镜。**做法**：在 `data.py` 用 `LOOK_PHASE = {角色号: [(起始镜号, IMGFX覆盖或None, LOOK覆盖或None), ...]}` 按镜号登记后期外观，主体定义与 retention 统一走 `imgfx_of(s,n)`/`look_of(s,n)`（模板已内置，空表=全片基准）。受伤镜示例 `1: [(12, "…左颊带伤…", "…左颊带伤…"), (48, "…后期正装…", "…后期正装…")]`；手持物阶段示例 `3: [(8, None, "…（不持该物件）")]`。同时保证 `scene` 与 `frame` 空间词一致（卧室镜不得写"院中"）。`scripts/validate.py` 有通用门：登记了 LOOK_PHASE 的角色，主体定义残留过期外观词或 retention 未用本阶段锚即 FAIL。道具门（props 正文须提及）+ 英文残留门一并保用。
6c. **全局递增编号 + 图/音频各 30 槽公共池 + 导演包直接挂资产（用户裁定 2026-11-30，覆盖同日早先的「段内重排」；v1.6.20 音频对称）**：`<Subject N>` / `<Picture N>` / `(SN)` 一律保留**资产图全局号 N**（图1..图30，全片一致，S01 引用资产[12,15] 就写 `<Subject 12>`/`<Picture 12>` 与 `<Subject 15>`/`<Picture 15>`，下一镜同号仍同号）。参考音频对称：`<audio N>` 的 **N=音色资产号+1**（旁白=1、角色1=2…，与 H3 `<Audio N>` 对齐，全片一致、不再按定义行重排）；`renumber_h3` 只把定义行的音色号 0-based 统一 +1 转全局号。导演台公共参数池图/音频各扩到 30 槽并启用，shared_params 与 timeline.global.refs/refAudios 装全部资产图/音频；每镜 refs/refAudios 只挂该镜引用的全局号（图≤9、音频≤3）。H3 官方节点单次最多 9 图 / 3 音频、`<Picture N>`/`<Audio N>` 按插入顺序编号，压缩由导演台 `director/global_refs.py` + `director/audio_global_refs.py` 在执行前完成，skill 侧禁止再段内重排。资产图按 `图N.png`、参考音频按 `音频N_角色名.wav`（N=音色号）放进项目根 `资产图/` 或 `音频/`（或 `ASSET_IMAGE_DIR`/`ASSET_IMAGES[n]`/`VOICE_AUDIO_DIR`/`VOICE_AUDIOS[n]`/`MINIMAX_ASSET_IMAGE_DIR`/`MINIMAX_VOICE_AUDIO_DIR`），重新 build 即写入 `shared_params/PictureN.<ext>` / `AudioN.<ext>`，导入导演包后公共池直接挂好图/音频、无需逐镜上传；未找到的槽保留空位。`scripts/validate.py` 门：定义号/retention 号必须==资产号、`(SN)` 与全局号一致、单镜图≤9/音频≤3、公共池图/音频槽位与资产号一致、段级槽位与提示词全局号一致。
6d. **段间引导全局默认关闭（用户裁定 2026-11-30，v1.6.13）**：实测尾帧/首帧叠加与声音错乱仍会发生，故 `GUIDE_FRAMES=0`、`shot_guide(s)` 默认 `False`；导演包 `output.continuityEnabled=false`、`continuityOverlapFrames=0`，**所有段 `continuityFromPrev=false`**（`group.json` 与 `timeline.json.segments[]` 同步写显式布尔，不写 null）。H3 正文不写复现区 / `From … without a cut` / 时间窗 / 段尾定格，每镜干净独立生成。显式重开需同时满足：合法 `GUIDE_FRAMES` 档位 + 该镜 `guide=True` + 导演台源码 `PIN_CONTINUITY_AUDIO=False`；此时才逐镜对账 `shot_guide(s)`。校验门按「实际是否有一镜开启」而非仅看档位，避免档位开着但无镜开启时包与提示词不一致。
6e. **不换场景不换人就不拆镜（用户裁定 2026-11-30，v1.6.13；字数上限当日晚放宽）**：相邻镜同集、同场景、同人物集合、同说话人，且合并后 **≤10s（硬上限，实测 >10s 段尾会崩，官方 15s 不用）**、台词合计 **≤40 字** → **必须合并成一个分镜/一段 H3**（`scripts/shot_merge.py::can_merge`）。单镜（未合并）口型舒适上限仍 26 字；合并镜放宽到 40 字以落地「一镜到底」，超过 10s 或 40 字才按语义切下一段。说话人不同绝不合并，避免一段两个声音绑定导致错乱。合并后重排 `no/code/dur/DUR_BY_NO/PERF/LOOK_PHASE` 阈值，`merged_from` 留原镜溯源；`frame` 保留首镜景别、串联后续画面，`action` 逐段串联，`line` 逐字拼接不改写台词。校验器发现「能合并而未合并」直接 FAIL。
6f. **同场景和剧情不要推拉镜头（用户裁定 2026-11-30，v1.6.13）**：同场景相邻镜用固定机位/固定景别（`strip_push` 把推/拉/zoom/dolly 改写为固定机位），H3 正文补「固定机位、固定景别、画面稳定」。换场首镜按剧情需要才可用推拉，并非每个换场都用；全片推拉占比 ≤15%、景别覆盖 ≥4 类仍为硬门。校验器对同场景推拉镜 FAIL。

## 二、立项锁（开工前逐项确认）

沿用 V8 九项锁，五步管线下的推荐值与含义：

| # | 锁项 | 五步管线口径 |
|---|---|---|
| 1 | 素材来源 | 原创 / 改编（需原著）/ 对标爆款 / 热点速成 |
| 2 | 视频模型 | **MiniMax H3 V8 Ref2VA**（本管线固定，资产图作参考图、每镜整数秒 4–10s） |
| 3 | 成片画幅 | 16:9 横屏（默认）/ 9:16 竖屏 |
| 4 | 交付形态 | **单文件 HTML 工作台**（本管线固定，同时出五类 md + 逐镜 txt） |
| 5 | 段缝衔接 | 末 0.5 秒定格收势（相邻镜姿态可承接） |
| 6 | 角色资产板式 | **3:4 上下分区五视图**（上：面部正面+左侧90度；下：正面无头/左侧90度无头/背面有头）+ 五条绝对基准 |
| 7 | 场景方案 | **场景只出镜头视角空镜一张**（平视、真实纵深透视、无人），直接作 H3 参考图 |
| 8 | 画风锁 | **真实写实风格**（真实人物真实场景、自然光、实拍质感、不卡通不 CG） |
| 9 | 确认策略 | 自动续跑 / 逐批确认 |

**模式分流铁律**：本管线固定 V8 Ref2VA（资产图作多模态参考、六段式），不走 I2VA 单图首帧。详见 `references/prompt-formats.md`。

## 三、六产物管线（核心流程）

| 步 | 产物 | 工具 | 格式规范 |
|---|---|---|---|
| 0 故事梗概 | `00_故事梗概.md` | 创作初衷锚点（`SYNOPSIS`） | 一句话梗概 / 创作初衷 / 主题 / 分集结构 / 人物弧光 / 开场钩子 / 改编铁律；全剧不得偏离 |
| 1 剧本 | `01_剧本.md` | 编剧（V8 六阶段 + 台词逐字保留） | 逐镜标镜号、场景、在场、动作、台词；开场钩子按 `HOOK_MODE` 三选一（旁白 / 入戏 / 无），画外旁白非必选 |
| 2 分镜脚本 | `02_分镜脚本.md` | 分镜表 | 每镜整数秒 4–10s（同场景同人物严格合并成一镜）、单镜 ≤26 字 / 合并镜 ≤40 字、同场景禁推拉 |
| 3 资产图提示词 | `03_资产图提示词.md` | Qwen Image 2.1 文生图 | 角色五视图设定板（3:4 白底上下两区）+ 场景镜头视角空镜 + 道具单张；见 `references/prompt-formats.md` |
| 4 音色参考提示词 | `04_音色参考提示词.md` | Qwen3-TTS VoiceDesign | `基础音色, 音色质感, 情感状态, 风格场景, 自定义描述.`（英文逗号分隔、句末句号），生成 wav 供 H3 作参考音频 |
| 5 H3 视频提示词 | `05_H3视频提示词.md` + `逐镜投喂/*.txt` | MiniMax H3 V8 Ref2VA | 看板「③ 投喂提示词原文」六段式 + `<Subject N>=名：描述（来自 <Picture N>）` + `<Subject N>（SN）` x==N + 口型锁 + 表演镜头 + 台词 `<d>` 块 + 参考音频仅作声音参考 |
| — HTML 工作台 | `00_新管线工作台.html` | `scripts/build_board.py` | **6 标签页（t0 故事梗概 + t1..t5）+ 每条提示词一键复制 + 深浅主题切换，格式锁定见 3.1** |

**产出顺序**：先跑 `scripts/build.py`（生成六类 md + 逐镜 txt），再跑 `scripts/build_board.py`（生成 HTML，复用同一提示词函数），最后 `scripts/validate.py`。

### 3.1 看板格式锁定（用户裁定 · 2026-11-29 · 不得改动）

以后调用本 skill 一律按此看板格式生成，`00_新管线工作台.html` 必须逐项满足：

1. **六标签固定顺序**：`t0` 00 故事梗概（默认打开）→ `t1` 01 剧本 → `t2` 02 分镜脚本 → `t3` 03 资产图提示词 → `t4` 04 音色参考提示词 → `t5` 05 H3 投喂原文。不得增减标签、不得改名、不得换顺序。
2. **头部**：`<h1>《{TITLE}》短剧 · 五步管线工作台</h1>`；副标 `00 故事梗概 → 剧本 → 分镜脚本 → 资产图提示词 → 音色参考提示词 → H3 视频提示词`；stats 至少含镜头 / 总时长 / 资产 / 音色 / H3 提示词，选了导演风格再加「导演风格」一格。
3. **t0 内容**：一句话梗概 / 创作初衷 / 主题 / 分集结构 / 人物弧光 / 开场钩子 / 改编铁律 / 导演风格参数，全部来自 `SYNOPSIS` 与 `STYLE_OVERRIDE`，用 `.row` 呈现，顶部 `.note` 写明「本页是全剧创作初衷锚点」。
4. **卡片与复制**：提示词用 `.card`（`.card-h` 标题/元信息 + `.copy` 按钮 + `<pre>` 正文），按钮 `data-i` 对 `const P` 索引；JS 用 `navigator.clipboard` 并有 `textarea + execCommand('copy')` 兜底，点后显示「已复制」1.5 秒。
5. **样式变量**：`:root` 定义 `--bg/--card/--ink/--mut/--line/--accent/--ok`，另加 `--pre/--note-bg/--note-line/--note-ink`（`pre` 与 `.note` 背景必须走变量，不得硬编码浅色）；`html[data-theme="dark"]` 覆盖为深色值。`.tab` 互斥显示；`.note` 浅色黄底、深色暗黄底。不得改成外链 CSS/JS——必须单文件离线可开。
6. **H3 卡片标题**统一为 `{镜号} · 05 H3 投喂原文`（与标签名一致），每条正文即 `逐镜投喂/{镜号}.txt` 的逐字内容。
7. **校验**：`scripts/validate.py` 检查 `t0..t5` 六个标签 + H3 卡片与 txt 同步；缺任一标签 FAIL。
8. **固定导航，仅内容滚动（用户裁定 · 2026-11-30）**：滚动时标题与 `t0..t5` 菜单按钮锁定不动，只下方内容滚动。**禁止 sticky + 硬编码 `top:76px`**（header 高度一变菜单就错位），一律用 flex 布局：
   ```css
   html,body{height:100%}
   body{margin:0;display:flex;flex-direction:column;overflow:hidden;...}
   header, nav{flex:0 0 auto;...}      /* 固定顶部，不参与滚动 */
   main{flex:1 1 auto;min-height:0;overflow-y:auto;overscroll-behavior:contain;...}
   ```
   切 tab 的滚动归零写 `document.querySelector('main').scrollTop=0`，不得再用 `window.scrollTo(0,0)`。表格表头 `th{position:sticky;top:0}` 允许保留（滚动区内的表头）。`scripts/validate.py` 有布局硬门，缺任一关键声明即 FAIL。
9. **深浅主题切换（用户裁定 2026-11-30）**：头部 `.stats` 行末尾放 `<button id="themeBtn" class="theme" type="button">深色模式</button>`（`margin-left:auto` 靠右）。`<head>` 内联前置脚本在首屏前读 `localStorage.getItem('duanju-theme')` 写入 `document.documentElement.dataset.theme`（无闪烁）；页尾 JS 的 `paintTheme(t)` 同步按钮文案（深色时显示「浅色模式」）与 `aria-label`，点击在 `light`/`dark` 间切换并 `localStorage.setItem('duanju-theme',t)`，读写均 try/catch 兜底 file:// 下禁用存储。只换 CSS 变量，不动 DOM 结构、六标签、固定导航与复制逻辑。`scripts/validate.py` 有主题门：深色变量块 / 按钮 / 读写 / 切换逻辑 / `pre` 与 `.note` 背景走变量，缺任一 FAIL。
10. **导出导演包（用户裁定 2026-11-30，非标签、不改六标签）**：头部 `.stats` 行主题按钮前放 `<button id="packBtn" class="packbtn" type="button">导出导演包</button>`。`scripts/director_pack.py` 按导演台 `director/pack.py` 结构生成 `{TITLE}_导演包.mmxpack.zip`（`pack.json` / `shared_params/shared_params.json` / `asset_groups/NN/group.json` / `timeline.json`，时间戳固定保证字节确定），`build_board.py` 把 zip 内嵌为 `const PACK_B64='…'`，JS `b64ToBytes` 解码后以 Blob 下载。**公共参数 `commonEnabled=true`：shared_params 与 timeline.global.refs 装全部资产图（最多 30 槽），资产图二进制写进 `shared_params/PictureN.<ext>`，每镜 refs 只挂该镜引用到的全局号（≤9）；找到 `资产图/图N.*` 等目录里的图就直接挂载，导入导演台无需逐镜上传，未找到的槽留空。**每镜提示词/时长/帧数也一次成形。`scripts/validate.py` 有导演包门：按钮/文案/内嵌 base64/解码结构/每镜提示词与逐镜 txt 逐字一致 / 公共池槽位与资产号一致 / 段级槽位与提示词全局号一致 / 图像文件真在包里 / **全局 `continuityEnabled=false`、全段 `continuityFromPrev=false` 与 `shot_guide(s)` 逐镜对账**，缺任一 FAIL。
11. **导演包分辨率 / 画面比例选项（用户裁定 2026-11-30，v1.6.12 起；v1.6.14 开放官方全档位，非标签、不改六标签）**：头部 `.stats` 行在导出按钮前加两个下拉 `<select id="aspectSel">`（8 档比例，对齐导演台 `RESOLUTION_ASPECTS`：1:1/2:3/3:2/3:4/4:3/9:16/16:9/21:9）与 `<select id="mpSel">`（**H3 官方 16:9 参考分辨率表全 14 档**：0.2/0.3/0.4/0.5/0.6/0.7/0.8/0.9/0.98/1.0/1.2/1.5/1.8/2.0 MP，官方输出 608×352 → 1920×1088）。默认 `16:9 (宽屏)` / `0.4MP`（=864×480，与既有磁盘包字节一致），可在 `data.py` 用 `PACK_ASPECT` / `PACK_MEGAPIXELS` 覆盖默认值（须在 8 档与 14 档内，否则构建 FAIL）。选非默认档位时，JS 按导演台 `resolutionFromSelector` 公式（`sqrt(mp*1024*1024/(wr*hr))`，宽高各自 `Math.round(x/32)*32`）实时改写 `pack.json` 与 `timeline.json` 的 `output.mode/width/height/aspectRatio/megapixels/multiple`，并用内嵌 CRC32 + store zip 重建器在浏览器端生成 zip（不依赖网络与第三方库），文件名带 `_{比例}_{MP}MP`。默认档位直接下载内嵌 `PACK_B64` 保证逐字节对账。`director_pack.py` 新增 `ASPECTS/MP_OPTIONS/resolution_from_selector/build_pack_files`；`build_board.py` 内嵌 `PACK_FILES_B64`（各文件 JSON 文本；资产图二进制以 `{'__b64__':…}` 标记）供动态重建。`scripts/validate.py` 档位门：两个下拉 / 8+14 选项 / **官方 16:9 表 14 档逐档对账（档位缺漏或宽高公式漂移均 FAIL）** / 重建 JS 五件套 / 磁盘与内嵌 output 公式对账 / 内嵌文件源与内嵌 zip 逐文件逐字一致，缺任一 FAIL。

## 四、九条内容铁律（累计用户裁定，不可回退）

0a. **00 故事梗概 = 创作初衷锚点**：动笔前必须在 `data.py` 的 `SYNOPSIS` 写全七项（一句话梗概 / 创作初衷 / 主题 / 分集结构 / 人物弧光 / 开场钩子 / 改编铁律）。它先于剧本存在，后续所有产物不得偏离；剧情跑偏时以 `SYNOPSIS` 为准回改。**导演风格按故事梗概关键词选择**（`select_director.py --script "<SYNOPSIS 串>"`），选中后把参数写入 `DIRECTOR_STYLE/STYLE_OVERRIDE`，风格名不进正文。
0b. **开场钩子模式按剧本内容三选一（用户裁定 2026-11-30，v1.6.16）**：画外旁白只是其中一种，**不是所有剧本都加**。在 `_构建/data.py` 写 `HOOK_MODE`，与 `SYNOPSIS['hook']` 和 `SHOTS` 的钩子镜保持一致：
   - `narration`（画外旁白）：第 1 集开头 2–3 镜 `tag="开场钩子·旁白"`、`speaker=0`，先抛结论/悬念再发问；旁白出声不出镜、不做口型，`VOICE[0]` + `VOICE_DESC[0]`（音频0_旁白.wav），H3 写「画外旁白以…声说：`<d>…</d>` 旁白不出镜、不做口型；画面中人物保持闭口」，定义段 `<audio 0>` 仅作声音参考。适用：大跨度叙事、回忆视角、原著带说书/评述口吻、悬念需旁人点破。
   - `in_scene`（入戏钩子）：1–3 镜 `tag="开场钩子·入戏"`，`speaker` 用剧中角色资产号或 `None`（无声动作），**全片禁 `speaker=0`、不生成音频0_旁白.wav**；适用：开篇即强冲突对白、原著已有第一人称独白、写实生活流、旁白会破坏沉浸。
   - `none`（无钩子镜）：不写钩子镜，正片第一镜直接开场；适用：开篇本身已是名场面或强悬念。
   - 共通：钩子属新增内容，不违反原著台词逐字保留；正片台词一个字不动。`HOOK_PERF` 条数须 ≥ 实际钩子镜数（in_scene 按所选表演改、none 可留空）。`validate.py` 硬门：模式值合法 / 钩子镜 tag 与 speaker 对齐 / 关闭旁白时全片无 `speaker=0`、04 看板 H3 均无音频0旁白残留，任一错配 FAIL。
1. **写实风格贯穿两端**：资产图 STYLE 与 H3 视频导演风格底全部真实写实。只改资产图不改 H3 会风格打架。写实词：真实人物/真实场景/自然光/实拍质感/材质纹理如实还原；禁词：冷青、体积雾、黑位极正、港式武侠、幽冥、暖金、大画幅胶片质感。
2. **角色资产图按用户模板（3:4 上下分区五视图）**：
   - **画幅与质感**：3:4 白底（比例写进正文，出图节点同步设 3:4）；真实电影剧照实拍质感、真实相机拍摄（非CG/非渲染/非AI生成感）；PBR超写实、可见清晰毛孔与皮肤纹理、细小汗毛；干净均匀摄影棚灯光、正常色温白平衡、肤色自然。
   - **版面**：画面分上下两个区域、纯白背景、无分割线/字母/编号/任何文字标注。上部面部特写二视图（正面、左侧90度，须可辨认为同一人）；下部全身三视图（正面无头部、左侧90度无头部、背面有头部）。
   - **五条绝对基准**：脚底线、髋线、肩线、颈部切断面对齐下巴底、身高比例——逐字保留，三张全身必须一致。
   - **无头视图纪律**：正面/侧面全身不得出现五官、发髻、簪、步摇、双髻、头戴、下巴、鬓、绒花等头部词；头部配饰只写在背面有头那格。`OBS_CHAR` 用 `body_acc/body_side` 提供纯身体描述（缺失时 `asset_observer._strip_head` 自动剔除头部词兜底）。
   - 年龄用生命阶段（"二十出头"非"22岁"）；数据在 `OBS_CHAR/OBS_SCENE/OBS_PROP`，由 `asset_observer.build_all()` 组装。场景=镜头视角无人空镜、道具=单张白底照。
3. **说话人锁定 + 对口型**：每个有台词镜用 `<Subject N>（SN）` 点名说话人（资产号 + 角色名），台词行句式 `<Subject N>（SN）以…声说：<d>[Chinese] …</d>`，另起一句锁嘴唇逐字开合、严格 lip-sync；双人镜锁住另一人闭口；无资产号发声体镜（按剧本需要，见模板 `FREE_SPEAKER_*`）按其发声部位开合并锁住人类闭口；无台词镜加闭口锁防 H3 自动生成口型。
4. **逐镜表演 + 镜头语言**：每镜手写（情绪, 表情, 眼神, 本镜时长内微变, 本镜镜头语言）五元组，全写入 H3 `detailed_description`。全局导演风格底只给质感标签、禁导演人名，具体景别/机位/运镜交给逐镜 camera。**镜头语言按剧情分配、推镜克制（用户裁定）**：推镜/微推只留情绪顶点与关键动作，占比 ≤15%；其余用固定机位配中远景/远景/中景/中近景/近景/特写，全片景别覆盖 ≥4 类；`frame` 首段景别须与 camera 首词一致。详见 `references/performance-camera.md` 镜头语言铁律。
   - **风格覆盖层不得冲掉上述硬门**：选风格时只把其镜头/光色/剪辑/表演参数**转译**进风格底行（由 `build.py` 自动完成），导演人名与 slug 一律不进提示词正文；真实写实底、同场景禁推拉、换场推拉 ≤15%、景别 ≥4 类、`frame` 与 camera 一致五条保持不变。
   - **风格参数按镜型匹配（v1.6.17，用户裁定）**：不能把同一套风格参数一股脑塞进所有分镜。`build.py` 用 `shot_style_type(s)` 判镜型（`action` 武打 / `emotion` 情绪顶点 / `dialogue` 文戏 / `silent` 空镜；显式 `STYLE_SHOT_TYPE` 或 `s['style_type']` 优先），只注入 `STYLE_SHOT_PROFILES` 对应档的参数；顶层 `STYLE_OVERRIDE` 是通用档。**无打戏的剧本不得在通用档写「快切连打 / 武戏节奏」等动作词，也不必定义 action 档**；这类词只允许出现在真有武打镜的 action 档。`validate.py` 逐镜对账 `style_line(s)` 并扫描非 action 镜的动作档词，错配 FAIL。
   - **微表演按时间展开**：表演行按「台词前 1–2 个准备信号 → 台词中声线+至多一个并发小动作 → 台词后一个余韵反应」写，信号从视线/呼吸/面部/身体/声音取 2–4 个即可，删掉后情绪仍读得出的动作一律删掉；不自动加泪、不默认看镜头。详见 `references/directing-techniques.md` 第一节。
   - **导演决策层（v1.6.22，「一个人代替一个剧组」，用户裁定）**：交剧本即自动完成导演/摄影/表演指导/剪辑四份工作，使用者**不必多填任何字段**。`scripts/film_direction.py` 的 `direction(s, idx, shots, D, typ)` 按每镜内容推断：镜头动机（为何切这一镜）、入画/出画动作接点、视线轴线（同场不越轴）、焦段（景别映射）+ 机位高度 + 支撑方式、画面内实光源 + 光向 + 色温、**表演三拍**（按 `PERF_BEATS` 情绪规则库命中「起/承/转」的身体与呼吸变化，归属说话人或在场角色）、物理接触点（动作落在真实物件/支撑面上，避免虚空比划）。注入两处：02 分镜脚本「逐镜导演阐述」+ 看板 t2 折叠卡、05 H3 `detailed_description`（画面之后、台词之前）。**硬约束**：全部中文、非 `<d>` 区零说话语义词（说/开口/口型/嘴唇/闭口/发声/台词/音节…）、零推拉词、风格名不进正文、不绑定任何具体剧目。校验门：`validate.py` 逐字对账 `film_text` + 反套模板（全片表演三拍不得同一档、出画句须 ≥3 种）。新题材的情绪词未命中规则库时走默认档是合法的，但整片 100% 默认 FAIL。
5. **禁用字段**：资产图与 H3 提示词不写 `negative prompt:` 与「音色档案」。音色只在 04 音色参考提示词（Qwen3-TTS 格式）与 H3 正文「以…声说 / 参考音频」处出现。资产图末行固定「画面上不应出现任何文字、水印或乱码符号」。
6. **H3 投喂原文格式（照离线工作台「05 H3 投喂原文」，不可回退）**：
   - **无分镜图环节**：资产图（角色五视图板 / 场景镜头视角空镜 / 道具单张）直接作 H3 参考图。旧「资产图→分镜图→视频」五步管线已废止（耗时且未解决需求）。
   - **六段式**：`subject_definitions` / `summary` / `retention_analysis` / `detailed_description` / `overall_soundscape` / `non_diegetic_music`，顺序固定、段间空行。**不写** `duration_seconds:` 与 `Reference assets (<=9):`。
   - **定义行**：`<Subject N>=名字：丰富外观描述（来自 <Picture N>）。`，角色在括号前加 `音色：…`。`<Picture N>` 指向按本镜顺序挂载的第 N 张参考图（非资产图全局号）。
   - **摘要**：`[reference generation] 视频引用 <Subject …>，{场景}里的一场{情绪}，{时长} 秒单镜、一镜一完整动作。`
   - **保留分析**：`<Subject N>（出现于 [Shot 1] 至 [Shot 1]）：fully_preserved - {标志物}全程保留。`
   - **逐镜正文**：风格底（真实写实）独立一行，下一行 `[Shot 1] {镜头语言}，画面主体 <Subject N>（名）…。一镜一完整动作：…。表演：情绪为…，表情…，眼神…；{时长} 秒内…，情绪连续不跳变、不呆滞，眼神始终有焦点。` 台词与口型锁定紧随其后，末句「末 0.5 秒定格收势。」
   - **图号契约（v1.6.19 全局递增，覆盖 v1.6.8 段内重排；v1.6.20 音频对称）**：`<Subject N>` / `<Picture N>` / `(SN)` 的 N = **资产图全局号**（图1..图30，全片一致，跨镜不重排）；参考音频 `<audio N>` 的 N = **音色资产号+1**（旁白=1、角色1=2…，全片一致，跨镜不重排，≤3/镜）。正文 `<Subject N>（SN）` 须 x==N。每镜按【角色 → 场景 → 道具】取参考资产（`ref_assets_of`：角色排除 `chars` 里混入的道具号），去重且 ≤9。定义了的资产正文至少引用一次（缺则按类型补「背景是/前景可见/画面中可见<Subject N>（名）」）。导演台按全局号挂公共池图/音频各 30 槽，执行前压缩到 H3 位置编号（图≤9、音频≤3）。
7. **音色参考提示词 + H3 参考音频（Qwen3-TTS）**：
   - **04 书写格式**（照 `HAIGC/Comfyui-HAIGC-QwenTTS` 的「Qwen3 TTS 音色描述」节点）：`{基础音色}, {音色质感}, {情感状态}, {风格场景}, {自定义描述}.`，英文逗号分隔、句末句号。中文选项由插件 `VOICE_DESC_MAP` 映射为内置英文描述；可选词表见 `references/prompt-formats.md` 第三节。数据在 `data.py` 的 `VOICE_DESC/VOICE_LABEL`。
   - **出声链路**：VoiceDesign 模型 `Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign` +「声音设计」节点填该提示词；参考音频走「声音克隆 / Base 模型」节点生成 wav（`音频N_角色名.wav`）。
   - **H3 调用（与资产图同构：开头定义一次，正文靠 (SN) 绑定）**：**参考音频占位符按 H3 无映射模式写 `<audio N>`（与 `<picture N>` / `<video N>` 同套，禁用 `@音频N`），N=**音色资产号+1 全局号**（旁白=1、角色1=2…，跨镜不重排，v1.6.20），只在最前面的 `subject_definitions` 段声明一次、与资产图写在一起**——有资产图的角色随其 `<Subject N>` 定义行写 `参考音频 <audio N>（仅作为声音参考）。`；无资产图的旁白/鸟单独补一行 `旁白（画外音）（无资产参考图）：音色：…。参考音频 <audio N>（仅作为声音参考）。`（鸟取 `VOICE_LABEL` 含「鸟」的编号）。**`detailed_description` 正文不写任何音频占位符、也不重复「仅作为声音参考」长句**：H3 规范中参考音频只绑音色，说话人 ID `(S1)/(S2)` 稳定绑定人声来源，正文靠 `<Subject N>（SN）` 说话即自动取该主体定义行的音色与参考音频。校验器：定义段 `<audio N>` 的 N 集合必须==本镜音色资产号+1、单镜≤3，正文出现 `<audio N>` 或 `@音频N` 即 FAIL。导演包公共参数音频槽 index=N-1=音色资产号，执行前 `audio_global_refs.py` 压成 `<Audio 1..j>`。
   - **禁止**：不得让参考音频驱动台词、口型、节奏或画面；口型仍由 `<d>` 块逐字控制。
8. **段间引导全局关闭 + 前端顺滑规则（用户实测裁定 2026-11-30，v1.6.13）**：继续开引导仍有尾帧/首帧叠加与声音错乱，故**默认全关**，不再靠 pin 衔接。
   - **关闭口径**：`GUIDE_FRAMES=0`、`shot_guide(s)` 默认 `False`；导演包 `continuityEnabled=false`、`continuityOverlapFrames=0`、全段 `continuityFromPrev=false`；H3 不写复现区 / `From … without a cut` / 时间窗 / 段尾定格，每镜独立生成。导演台源码 `PIN_CONTINUITY_AUDIO=False` 仍是前置条件（防音频 latent 泄漏）。
   - **显式重开（非默认）**：须同时给合法 `GUIDE_FRAMES` 档位与该镜 `guide=True`；此时恢复 v6 安全模式（5 帧 + 非 `<d>` 区零说话语义 + 台词限时收尾 + 关音频 pin），`shot_guide(s)` 再按 dur 门槛与前镜同场景判定。校验门按「实际是否有一镜开启」判定，避免档位开着却全关时包与提示词不一致。
   - **衔接顺滑靠前端两条**：① 严格合并（见铁律 6e）——同集/同场景/同人物集合/同说话人且合并后 ≤10s、台词 ≤40 字必须并成一镜（10s 硬上限，实测 >10s 段尾会崩）；② 同场景固定机位禁推拉（见铁律 6f），换场按剧情需要才用推拉。≥8s 长镜仍加「一镜到底、全程单一连续镜头、不切镜不剪辑」。
   - **校验**：`scripts/validate.py` 硬门——① 引导全局关闭时 H3 无引导残留且导演包全局/段级全 false；② **能合并而未合并 FAIL**；③ **同场景推拉 FAIL**、全片推拉 ≤15%、景别 ≥4 类、`frame` 首段与 camera 一致；④ 音频 pin 前置（重开引导时）；⑤ 非 `<d>` 区零说话语义（重开引导时）；⑥ 整数秒 4–10s + `DUR_BY_NO` 一致；⑦ 道具连续性；⑧ 数据正文禁英文残留。⑨ 开场钩子模式门（v1.6.16：`HOOK_MODE` 合法 / 钩子镜 tag 与 speaker 对齐 / 非旁白模式全片无 `speaker=0`、04 与 H3 无音频0旁白残留）；⑩ 风格参数按镜型门（v1.6.17：逐镜对账 `style_line(s)`，非 action 镜出现快切连打/武戏节奏等动作词即 FAIL）。⑪ 导演决策层门（v1.6.22：逐字对账 `film_text`、全片表演三拍不得同一档、出画句须 ≥3 种、非 `<d>` 区零说话语义/零推拉）。负向测试：H3 塞「静止画面复现区」→ FAIL；PERF 加「急推」→ FAIL；`in_scene` 模式仍留 `speaker=0` 旁白 → FAIL；无打戏镜出现「快切连打」→ FAIL；导演阐述缺失或全片出画句雷同 → FAIL。

## 五、技术与验收口径

- **H3 投喂原文格式**：中文正文 + 英文协议占位符。六段式（见第四节 6）；定义行 `<Subject N>=名：描述（来自 <Picture N>）`（N=资产图全局号）、正文 `<Subject N>（SN）` x==N；台词逐字进 `<d>[Chinese] …</d>`。详见 `references/prompt-formats.md`。
- **音色格式**：英文短语逗号分隔、句末句号，词表取插件 `constants.py` 的 `VOICE_DESC_MAP`；H3 中 `<audio N>`（H3 无映射模式占位符）仅作为声音参考。详见 `references/prompt-formats.md` 第三节。
- **H3 校验器**：本 skill 验收走 `scripts/validate.py`（**立项锁九项凭证门** / 六段齐全 / 整数秒 4–10s + DUR_BY_NO / 一镜到底 / 全局资产号对齐 / 单镜≤9 / 公共池与段级槽位一致 / 台词逐字 / 口型锁 / 参考音频仅作声音参考 / 音色拼接顺序 / 表演镜头 / 五视图 / 禁用字段 / 段间引导全局关闭门 / 严格合并门 / 同场景禁推拉门 / 道具连续性 / 英文残留 / HTML 同步 / 导演包导出门 + 分辨率比例门）。不走 V8 `validate_prompt.py` 的 H 系列 WARN 标准（那是 Seedance/T2VA 口径）。
- **时长账**：每镜独立整数秒 4–10s（工作流只收整数秒；同场景同人物严格合并后仍是一镜一段），按台词字数+动作铺陈+情绪顶点写入 `DUR_BY_NO`；引导默认全关，≥8s 长镜一镜到底。单镜台词 ≤22 字舒适、23–26 字偏紧（实测口型）、>26 字必须拆镜；**合并镜（一镜到底多句）上限 40 字、时长硬上限 10s**（用户实测 >10s 段尾会崩，官方 15s 不用），超过才按语义切下一段。合并镜是多个戏剧节拍落在同一连续镜头里，不是把两段视频拼起来。

## 六、资源索引

- `scripts/check_locks.py` — **立项锁机检**：九项锁台账（src=user + 凭证 + 时间戳）举证检查，`--format` 出台账模板 / `--self-test` 正负自测 / `python check_locks.py <md>` 查单文件；`validate.py` 直接 import 其 `audit_text()` 作为交付首门。
- `scripts/select_director.py` — **导演风格选择门**：`--script "剧情"` 自动匹配候选+询问话术 / `--style <slug>` 输出可粘贴参数块 / `--list` 列全部 21 位
- `scripts/build.py` — 通用六产物生成器（读项目 `_构建/data.py`，含故事梗概 / 开场钩子模式（旁白 / 入戏 / 无）/ 风格覆盖层注入）
- `scripts/build_board.py` — 通用 HTML 工作台生成器（**6 标签：t0 故事梗概 + t1..t5 + 一键复制（clipboard 兜底）+ 深浅主题切换（localStorage 记忆）+ 导出导演包按钮**，格式锁定见 3.1）
- `scripts/film_direction.py` — **导演决策层（v1.6.22）**：`direction(s, idx, shots, D, typ)` 自动推断镜头动机/入出画接点/视线轴线/焦段机位/实光源/表演三拍/物理接触；`film_text()` 注入 H3、`board_text()` 注入分镜脚本；情绪规则库 `PERF_BEATS` 可按新题材扩充
- `scripts/shot_merge.py` — 严格合并与运镜规则（`can_merge` 同集/同场景/同人物/同说话人 ≤10s ≤40字、`merge_shots` 重排镜号与 PERF/LOOK_PHASE 溯源、`is_push_camera`/`strip_push` 同场景去推拉）
- `scripts/director_pack.py` — 导演包生成器，输出与导演台 `director/pack.py` 对齐的 `.mmxpack.zip`（每镜提示词/时长/帧数/空素材槽 + 完整 timeline + `continuityEnabled=false` 与全段 `continuityFromPrev=false` + `output` 分辨率/比例档位）；`build_pack_files()` 同时导出各文件 JSON 文本供看板动态重建；`build_board.py` 内嵌其 base64 与文件源 base64
- `scripts/validate.py` — 全量校验器（立项锁九项门 / 故事梗概锚点 / 开场钩子模式门 / 导演风格转译 / 六段式 / 图号对齐 / 口型 / 参考音频 / 音色拼接 / 表演 / 五视图 / 禁用字段 / HTML 六标签同步 / 严格合并门 / 同场景禁推拉门 / 引导全局关闭门 / 导演包分辨率比例档位门 / 导演决策层门 / 反套模板门）
- `assets/project_template/` — 新项目数据模板（data.py 含 SYNOPSIS / HOOK_MODE（旁白 / 入戏 / 无，画外旁白可选）/ DIRECTOR_STYLE / STYLE_OVERRIDE / OBS_CHAR/OBS_SCENE/OBS_PROP/IMGFX/VOICE_DESC/VOICE_LABEL（含 0=旁白，仅 narration 输出）/ 开场钩子镜 / GUIDE_FRAMES=0 段间引导全局关闭配置 / DUR+DUR_BY_NO+shot_guide / 合并派生表 / PROP_KEYWORDS 道具连续性 / perf_data.py / asset_observer.py / shot_merge.py）
- `references/v8-inheritance.md` — V8 继承内容索引（锁系统 / 六阶段 / 画风库 / 子引擎路径）
- `references/i2va-pipeline.md` — 六产物管线 SOP（00 故事梗概 + 五步）+ Ref2VA 资产参考生视频
- `references/prompt-formats.md` — 六产物提示词逐字段格式规范
- `references/performance-camera.md` — 逐镜表演五元组 + 导演风格底规则
- `references/director-styles.md` — **21 位导演风格镜片库**（一句话镜头/镜头/光色/剪辑/表演/AI片段偏向/反例 + 剧情→风格映射表）
- `references/directing-techniques.md` — **导演技巧方法库**（情绪微表演法/打戏四铁律/类型片 tone dial/F1–F19 失败诊断）
- `references/pitfalls.md` — 踩坑库（10 条实测坑与修法）
