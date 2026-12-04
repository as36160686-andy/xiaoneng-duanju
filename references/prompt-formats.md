# 六产物逐字段格式规范

所有提示词中文、可直接复制（音色提示词按插件规范为英文短语）。资产图与 H3 禁用 `negative prompt:` 与「音色档案」。
**六产物流程：00 故事梗概 → 剧本（含开场钩子） → 分镜脚本 → 资产图提示词 → 音色参考提示词 → H3视频提示词（V8 Ref2VA 资产参考生视频，无分镜图环节）。**

## 零、故事梗概与开场钩子（创作初衷锚点）

### 0.1 `SYNOPSIS` 必填七键
`logline`（一句话梗概）/ `intent`（创作初衷与尺度）/ `theme`（主题）/ `structure`（分集结构 [(标题, 主线+钩子)]）/ `arcs`（人物弧光）/ `hook`（开场钩子设计）/ `redlines`（改编铁律）。生成 `00_故事梗概.md` 与看板 t0；后续产物不得偏离，跑偏以本锚点回改。导演风格用 `select_director.py --script "<SYNOPSIS 串>"` 按关键词匹配。

### 0.2 开场钩子镜（画外旁白可选，按剧本内容三选一）
`HOOK_MODE = "narration" | "in_scene" | "none"`：

- **narration（画外旁白）**：`S(1, [], 场景号, [道具], frame, action, 0, "旁白词", "开场钩子·旁白")`，2–3 镜，先抛结论/悬念再发问；`VOICE[0]` + `VOICE_DESC[0]`（音频0_旁白.wav，叙述声），H3 正文句式：
  `画外旁白以{VOICE[0]}说：<d>[Chinese] {line}</d> 旁白不出镜、不做口型；画面中人物保持闭口、不做口型动作。`
  定义段挂 `<audio N>`（N=音色资产号+1 全局号，跨镜一致，仅作声音参考）；旁白镜不检查 lip-sync，但仍须逐字进 `<d>` 块。
- **in_scene（入戏钩子）**：`S(1, [角色号], 场景号, [道具], frame, action, 角色号, "角色台词", "开场钩子·入戏")`，1–3 镜；无声动作可 `speaker=None, line=""`。全片禁 `speaker=0`，04/看板/H3 均无音频0旁白；说话人按普通角色镜锁 `<Subject N>（SN）` 对口型。
- **none（无钩子镜）**：不写钩子镜，正片第一镜直接开场；全片禁 `speaker=0`，无音频0旁白。
- 钩子属新增内容，不算篡改原著台词。`HOOK_PERF` 条数须 ≥ 实际钩子镜数，`perf_data.py` 原 PERF 顺延（不改原键）；`validate.py` 按模式硬门对账，错配 FAIL。

## 一、资产图提示词（Qwen Image 2.1 文生图规范 · observer 视角）

规范核心：把提示词写成「观察者陈述成品图」——现在时第三人称陈述，不用指令语；开头句命名媒介/风格/主体/背景；分区走位；颜色带材质修饰；枚举不概括；年龄用生命阶段；光照独立一句；结尾一句整体构图。**比例数字除角色模板的 3:4 外不写进正文**（画幅在出图节点设置）。

数据在 `OBS_CHAR / OBS_SCENE / OBS_PROP`，由 `asset_observer.build_all()` 组装成 `ASSET_PROMPT`。

### 1. 角色设定图（用户模板：3:4 白底上下分区五视图）

数据在 `OBS_CHAR[n]`，由 `asset_observer.obs_char()` 组装。**比例 3:4 写进正文**（用户模板原文，覆盖"比例数字不写进正文"的通用口径），出图节点须同步设 3:4。

```
生成一张3:4的白底角色设定图，呈现{生命阶段}{身份}，气质{气质}。
真实电影剧照实拍质感，真实相机拍摄（非CG、非渲染、非AI生成感）。
PBR超写实，可见清晰毛孔与皮肤纹理、细小汗毛。
画面分为上下两个区域，纯白背景，画面中不要分割线、字母、编号或任何文字标注：
上部分为面部特写二个视图，依次展示正面、左侧90度：正面可见{脸型/五官/记忆点/肤色}；左侧90度面部轮廓、五官比例与正面完全一致、可辨认为同一人。
下部分为全身三视图，依次展示正面无头部、左侧90度无头部、背面有头部：正面身着{服装+材质}，可见{身体标志物}；左侧90度{身形/体态}；背面{背面信息+头部配饰}。
「三张全身身形一致」→ 五条绝对基准：脚底线、髋线、肩线、颈部切断面对齐下巴底、身高比例。
使用干净、均匀的摄影棚灯光，正常色温与白平衡，人物肤色自然准确。
```

**铁律**：
- 上部两个面部视图必须可辨认为同一人；年龄用生命阶段（"二十出头"不写"22岁"）。
- 下部**正面与侧面全身无头部**：不得出现五官、发髻、簪、步摇、双髻、头戴、下巴、鬓、绒花等头部词；服装里的"头戴…"片段被 `asset_observer._strip_head` 自动剔除。头部配饰只写在背面有头那格。
- `body_acc/body_side` 提供纯身体描述；未提供时从 `accessory/side` 剔除头部词兜底，建议显式填写保证丰富度。
- 五条绝对基准句逐字保留，不可改写或省略。
- 禁止手持独立道具（改腰间悬挂或去掉）；每个角色 1–2 处互斥面部记忆点防串脸；伤痕等终身标志物在正面全身格明确可读。
- `back` 字段若以"背面"开头，`asset_observer` 自动去掉，避免与模板"背面{back}"重复。

### 2. 场景空镜（只出一张）

```
这是一张横向的写实实景场景空镜照片，电影摄像机平视机位（贴近人眼高度、真实纵深与透视），呈现{场景类型}，色调为{带修饰的色调}；
画面上部{…}；画面左侧{…}；画面中心{…}；画面右侧{…}；画面下部{…}；角落{…}；
{光照独立句}；空间陈设位置固定、构图稳定，整体是无人空镜，画面为摄像机视角所见的真实场景。
画面上不应出现任何文字、水印或乱码符号。
```
- 六条方位短语覆盖上/左/中/右/下/角落，不满六条如实描述、不硬凑。
- **不再用 45° 等轴测母版**（等轴测全景与中近景电影机位冲突）；平视空镜作 H3 参考图。

### 3. 道具单张（白底无手）

```
这是一张横向的写实道具照片，纯白无缝背景，呈现{道具名}：{全貌}；
细节处{关键细节}；{光照独立句}；单张完整画面、无分格、无手无人展示。
画面上不应出现任何文字、水印或乱码符号。
```

## 二、H3 投喂提示词原文（照离线工作台「05 H3 投喂原文」）

> **怎么写**：见 `references/h3-prompt-guide.md`（六要素公式 / 六段式 / 模式差异 / 错误修正 / 工作流）。本节只列**字段契约**，不重复书写方法。

资产图直接作参考图生成视频，**不再经分镜图首帧**。每镜一条、整数秒 4–10s（按剧情需求：原始 4–5s、同场景连续镜合并可达 8–10s，段内可含多个 `[Shot k]`）。六段顺序固定、不可调换、段间空行；每段职责单一、不互相重复。

**当前口径（v1.6.30 · 1 帧首帧锚定）**：段间引导四条一起——① 导演台源码关音频 pin（`PIN_CONTINUITY_AUDIO=False`，首帧锚定模式插件强制关）；② 同人物同场景开 1 帧首帧锚定（下段取上段尾帧作首帧图）、换人/换场关引导 + 非 `<d>` 区零说话语义；③ 台词限时收尾使上段结尾闭口；④ 段尾 1.0s 定格供下段取尾帧。H3 只认 `<d>` 驱动说话，**非 `<d>` 区禁任何说话语义词——包括否定式**。配置 `GUIDE_FRAMES=1 / FIRST_FRAME_MODE=True / OVERLAP_SEC=1.0`。summary 写「首帧承接上一段最后一帧作锚定」，本段从 00:00.000 起即新画面、**无静止复现区、无 `From … without a cut` 切点**；台词自 00:00.000 起念；段尾写「末 1.0 秒画面收势定格……供下段取本段最后一帧作首帧锚定」；soundscape 写本段环境音与段尾平稳延续。说话语义（说/开口/口型/lip-sync）只在 `<d>` 那一句。校验硬门扫 summary/首帧锚定区/段尾/soundscape 四处，出现说话语义词即 FAIL；另守住音频 pin 关闭、帧数合法档（1/5/22/39/56）、段尾定格、整数秒、一镜到底、道具连续性、禁英文残留。

**旧 22 帧 motion context 模式（可切换、非默认）**：`GUIDE_FRAMES=22`、`FIRST_FRAME_MODE=False`，段首 0.917s 静止复现区 + `From 00:00.917, without a cut` 切点，校验器按 `FIRST_FRAME_MODE` 自动双分支；22 帧占≈1.92s，台词窗口 4s≈2.1s、5s≈3.1s。

```
subject_definitions:
<Subject N>={资产名}：{丰富外观描述}。音色：{声线}（来自 <Picture N>）。
<Subject M>={场景名}：{陈设与光线描述}（来自 <Picture M>）。
<Subject K>={道具名}：{全貌与材质描述}（来自 <Picture K>）。

summary:
[reference generation] 视频引用 <Subject …>，{场景}里的一场{情绪}，{dur} 秒单镜、一镜一完整动作。

retention_analysis:
<Subject N>（出现于 [Shot 1] 至 [Shot 1]）：fully_preserved - {标志物}全程保留。

detailed_description:
{真实写实质感风格底}。真实摄影机拍摄的实拍质感，非 CG、非渲染、非 AI 生成感。
[Shot 1] {本镜镜头语言}，画面主体 <Subject N>（{名}）{画面}。一镜一完整动作：{动作}。表演：情绪为{e}，表情{ex}，眼神{ey}；{dur} 秒内{micro}，情绪连续不跳变、不呆滞，眼神始终有焦点。 {台词行与口型锁定} 末 0.5 秒定格收势。

overall_soundscape:
{场景声景}

non_diegetic_music:
无配器，仅保留{场景}环境底噪
```

**不写** `duration_seconds:` 与 `Reference assets (<=9):`（旧协议行已废止）。`<Picture N>` 在 skill 产物里指**资产图全局号** N；导演台执行前会按本镜引用顺序压缩成 H3 的位置编号 `<Picture 1..k>`（≤9），所以提示词里保留全局号即可。

### 图号契约（铁律 · v1.6.20 图/音频对称全局递增，覆盖 v1.6.8 段内重排）
- `<Subject N>` / `<Picture N>` / `(SN)` 的 **N = 资产图全局号**（图1..图30，全片一致，跨镜不重排；`<Picture N>` 与 `<Subject N>` 同号）：S01 引用资产[12,15] → `<Subject 12>`/`<Picture 12>` 与 `<Subject 15>`/`<Picture 15>`；S02 引用同一资产仍写同一个 N。正文 `<Subject N>（SN）` 须 x==N。
- 单镜引用资产必须 ≤9（H3 官方硬限制）；导演台公共池可挂 30 张，但每次生成只取本镜引用到的 ≤9 张并压缩。
- 参考音频 `<audio N>` 的 N = **音色资产号+1**（旁白=1、角色1=2…，全片一致、跨镜不重排；v1.6.20 与图片对称）；每镜≤3。`renumber_h3` 把定义行的音色号 0-based 统一 +1 转全局号；导演包音频槽 index=N-1=音色号，执行前 `audio_global_refs.py` 压成 `<Audio 1..j>`。
- 上一段复现区引用了本镜未挂载的主体时，只写纯名称，禁止留下未定义的 `<Subject N>`（`guide_head` 按本镜 `ref_assets_of` 过滤）。
- 每镜按【角色 → 场景 → 道具】顺序取参考资产（`ref_assets_of`）：角色（排除 `chars` 里混入的道具号）→ 场景 → 道具，去重。
- 定义行写 `<Subject N>={名}：{描述}（来自 <Picture N>）`，角色加 `音色：…`；`retention_analysis` 写 `<Subject N>（出现于 [Shot 1] 至 [Shot 1]）：fully_preserved - …`；`detailed_description` 正文只写 `<Subject N>（名）`，不写 `=@`。
- 定义了的资产正文必须至少引用一次，未出现的按类型补「背景是 / 前景可见 / 画面中可见<Subject N>（名）」。
- frame 开头的景别/机位与 `camera` 重复时去掉首段，只留画面内容；画面主体若已在 frame 出现，不重复写第二遍。

### 说话人锁定四种情况（v1.6.34 约束前置）
**① 单人带台词**：`台词时段 T1 至 T2，其余时间画面安静。 <Subject N>（SN）开口，口型与台词逐字对应、严格对口型（lip-sync）；以{声线}说：<d>[Chinese] {台词}</d>`

**② 双人带台词**（须锁另一人闭口）：把「画面中的<Subject M>（{名}）保持闭口，只做倾听与表情反应；」写在 `<Subject N>（SN）开口` 之后、`<d>` 之前。

**③ 无资产号发声体**（动物/灵体/机器/画外人群等，按剧本需要）：在 `VOICE_LABEL` 标注「无资产号」并填 `FREE_SPEAKER_LOOK/NAME/VOICE/MOUTH`（见模板 data.py）；发声部位用 `FREE_SPEAKER_MOUTH` 的值（如「喙部」「口部」）前置锁口型，锁住画面中人类角色闭口。无此类主体时整段不填。

**④ 无台词镜**：「口型锁定：画面中人物保持闭口，不做说话或口型动作。」

- 语气位（声线/语速）写在 `<d>` **外面**的说话人短语里；`<d>` 内只放语言标签 + 台词原文，逐字不改（含标点）。
- **铁律**：`<d>` 之后只允许纯画面收束（背景/末段定格）。禁止在台词后写「起念/念完/话语/续说/自编/说话人锁定/时间限定/口型收住」等说话语义词——H3 语音分支会把紧邻的中文整句当台词念出来。所有约束一律前置。

## 三、音色参考提示词（Qwen3-TTS VoiceDesign · 04 产物）

格式照 `HAIGC/Comfyui-HAIGC-QwenTTS` 的「Qwen3 TTS 音色描述」节点：按 **基础音色 → 音色质感 → 情感状态 → 风格场景 → 自定义描述** 顺序拼接，英文 `, ` 分隔、句末补 `.`。中文节点选项由插件 `VOICE_DESC_MAP` 自动映射为下列英文词；自定义描述用英文自然语言补充。

```
{基础音色}, {音色质感}, {情感状态}, {风格场景}, {自定义描述}.
例：Young adult male voice, Bright, Calm, Natural conversation, a gentle young scholar's voice with a slow speaking rate and careful articulation.
```

**插件内置英文词表**（取 `constants.py` 的 `VOICE_DESC_MAP`）：
- 基础音色：`Child female` / `Little boy voice` / `Young female` / `Young male voice` / `Young adult female` / `Young adult male voice` / `Middle-aged female` / `Middle-aged male voice` / `Old female` / `Old male voice`
- 音色质感：`Magnetic` / `Husky` / `Crisp` / `Sweet` / `Rich` / `Deep` / `High-pitched` / `Warm` / `Bright` / `Soft` / `Rough` / `Dry` / `Full` / `Breathy`
- 情感状态：`Gentle` / `Happy` / `Sad` / `Angry` / `Fearful` / `Surprised` / `Serious` / `Lazy` / `Excited` / `Anxious` / `Indifferent` / `Enthusiastic` / `Shy` / `Painful` / `Affectionate` / `Playful` / `Calm`
- 风格场景：`Broadcasting style` / `News reporting` / `Storytelling` / `Documentary style` / `Cinematic style` / `Natural conversation` / `Recitation style` / `Dramatic style` / `Anime style` / `Game style` / `Fast speed` / `Slow speed` / `Whisper` / `Shout` / `Sigh` / `Laughter` / `Cadenced` / `Fluent` / `Stuttering` / `Gasping` / `Crying` / `Telephone effect` / `Radio effect` / `Echo` / `Reverb` / `Mechanical`

**出声与挂载**：VoiceDesign 模型（`Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign`）+「声音设计」节点填提示词；参考音频走「声音克隆 / Base 模型」生成 `音频N_角色名.wav`。

**H3 侧调用（与资产图同构：开头定义一次，正文靠 (SN) 绑定）**：**参考音频占位符按 H3 无映射模式写 `<audio N>`（与 `<picture N>` / `<video N>` 同套，禁用 `@音频N`），只在最前面的 `subject_definitions` 段声明一次、与资产图写在一起**——有资产图的角色随其 `<Subject N>` 定义行写 `参考音频 <audio K>（仅作为声音参考）。`；无资产图的旁白/鸟单独补一行 `旁白（画外音）（无资产参考图）：音色：…。参考音频 <audio K>（仅作为声音参考）。`（K=音色资产号+1 全局号，跨镜一致，与图片槽 N 独立；`renumber_h3` 把音色号 0-based 统一 +1）（鸟取 `VOICE_LABEL` 含「鸟」的编号）。**`detailed_description` 正文不写任何音频占位符、也不重复「仅作为声音参考」长句**：H3 规范中参考音频只绑音色、说话人 ID `(S1)/(S2)` 稳定绑定人声来源，正文靠 `<Subject N>（SN）` 说话即自动取该主体定义行的音色与参考音频，台词/口型仍以 `<d>` 块为准。校验器：定义段必须有 `<audio N>`，正文出现 `<audio N>` 或 `@音频N` 即 FAIL。

## 四、禁用字段与固定句
- 全表清除 `negative prompt:` 与「音色档案 Voice Description」。
- 场景 / 道具 / 角色资产图末行固定：`画面上不应出现任何文字、水印或乱码符号。`
- 声线只在 H3 正文「以…声说」处出现，不是档案字段。
- **不再生成分镜图提示词**（04 产物取消），五步流程无 `<imageN>` 合成环节。
