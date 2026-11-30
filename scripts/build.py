# -*- coding: utf-8 -*-
"""通用六产物生成器 — 读项目 _构建/data.py，产出：
00故事梗概 / 01剧本 / 02分镜脚本 / 03资产图提示词 / 04音色参考提示词 / 05_H3视频提示词 + 逐镜投喂/*.txt
流程：故事梗概（创作初衷锚点）→ 剧本（含开场钩子旁白）→ 分镜脚本 → 资产图提示词 → 音色参考提示词 → H3视频提示词（V8 Ref2VA 资产参考生视频）。

用法：把本文件与 assets/project_template/ 三个数据文件一起放到项目 _构建/，
      cd _构建 && python build.py
"""
import io, os, re
import data as D

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 项目根（_构建 的上一级）


def w(name, text):
    p = os.path.join(ROOT, name)
    io.open(p, 'w', encoding='utf-8').write(text)
    return p


def assets_of(s):
    return [D.ASSETS[n]['name'] for n in s['chars'] if n in D.ASSETS]


def roles_in(s):
    return [c for c in s['chars'] if D.ASSETS.get(c, {}).get('type') == '角色']


def scene_of(s):
    return D.ASSETS[s['scene']]['name']


def props_of(s):
    return [D.ASSETS[n]['name'] for n in s['props'] if n in D.ASSETS]


def perf(s):
    return D.PERF[s['no']]


# ============ 00 故事梗概（创作初衷锚点，全剧不得偏离）============
def build_synopsis():
    sy = D.SYNOPSIS
    L = [f"# 《{D.TITLE}》故事梗概 · 创作初衷锚点", "",
         f"> {D.SOURCE}｜全 {len(D.SHOTS)} 镜 × {D.DUR}s = {len(D.SHOTS)*D.DUR:.0f}s｜{D.ASPECT}｜原著台词逐字保留", "",
         "## 一句话梗概", "", sy['logline'], "",
         "## 创作初衷", "", sy['intent'], "",
         "## 主题", "", sy['theme'], "",
         "## 分集结构（全剧不得偏离）", ""]
    for name, desc in sy['structure']:
        L += [f"### {name}", "", desc, ""]
    L += ["## 人物弧光", ""]
    for name, desc in sy['arcs']:
        L += [f"- **{name}**：{desc}"]
    L += ["", "## 开场钩子设计", "", sy['hook'], "",
          "## 改编铁律（校验器锁定）", ""]
    for r in sy['redlines']:
        L.append(f"- {r}")
    slug = getattr(D, 'DIRECTOR_STYLE', None)
    if slug:
        L += ["", "## 导演风格（第零步选择门）", "",
              f"- **选中风格**：{slug}（按故事梗概关键词匹配，见 `references/director-styles.md`）",
              "- **注入方式**：只把镜头 / 光色 / 剪辑 / 表演参数转译进每条 H3；风格名不进正文。", ""]
        for k, v in (getattr(D, 'STYLE_OVERRIDE', None) or {}).items():
            L.append(f"- **{k}**：{v}")
    return w("00_故事梗概.md", "\n".join(L) + "\n")


# ============ 01 剧本 ============
def build_script():
    hooks = [x for x in D.SHOTS if x.get('tag') == '开场钩子·旁白']
    L = [f"# 《{D.TITLE}》短剧剧本 · 六产物管线版", "",
         f"> {D.SOURCE}｜{len(D.SHOTS)} 镜 × {D.DUR}s = {len(D.SHOTS)*D.DUR:.0f}s｜{D.ASPECT}｜台词逐字保留｜开场 {len(hooks)} 镜画外旁白钩子", ""]
    if hooks:
        L += ["## 开场钩子（画外旁白）", ""]
        for s in hooks:
            L += [f"**[{s['code']}]** 场景：{scene_of(s)}｜画外旁白",
                  f"- 画面：{s['frame']}", f"- 旁白：{s['line']}", ""]
    for ep in D.EPISODE_TITLE:
        L += [f"## 第{ep}集 · {D.EPISODE_TITLE[ep]}", ""]
        for s in [x for x in D.SHOTS if x['ep'] == ep and x.get('tag') != '开场钩子·旁白']:
            L.append(f"**[{s['code']}]** 场景：{scene_of(s)}｜在场：{'、'.join(assets_of(s)) or '无'}")
            L.append(f"- 动作：{s['action']}")
            if s['line']:
                if s['speaker'] == 0:
                    who = '画外旁白'
                else:
                    who = D.ASSETS[s['speaker']]['name'] if s['speaker'] else D.BIRD_NAME
                L.append(f"- {who}：{s['line']}")
            else:
                L.append(f"- {s['line'] or s['tag']}")
            L.append("")
    return w("01_剧本.md", "\n".join(L))


# ============ 02 分镜脚本 ============
def build_storyboard():
    L = [f"# 《{D.TITLE}》分镜脚本 · 资产图直接参考生视频", "",
         f"> 每镜 {D.DUR}s（≤5s）一条 H3 V8 Ref2VA 提示词，直接用该镜资产图作参考生成视频（无分镜图环节）。", "",
         "| 镜号 | 集 | 时长 | 场景 | 在场人物 | 道具 | 画面（首帧） | 动作 | 台词 |",
         "|---|---|---|---|---|---|---|---|---|"]
    for s in D.SHOTS:
        line = s['line'] or f"〔{s['tag']}〕"
        L.append("| {code} | {ep} | {dur}s | {sc} | {ch} | {pr} | {fr} | {ac} | {li} |".format(
            code=s['code'], ep=s['ep'], dur=s['dur'], sc=scene_of(s),
            ch='、'.join(assets_of(s)) or '—', pr='、'.join(props_of(s)) or '—',
            fr=s['frame'], ac=s['action'], li=line))
    L += ["", "## 时长账", "", f"- 总镜数 {len(D.SHOTS)}｜总时长 {len(D.SHOTS)*D.DUR:.0f}s",
          f"- 单镜 {D.DUR}s（≤5s）：台词 ≤ 22 字为舒适区，23-26 字偏紧（口型可能赶），>26 字须拆镜", ""]
    over = [(s['code'], s['chars_line']) for s in D.SHOTS if s['chars_line'] > 26]
    if over:
        L.append("### 偏紧镜头（需实测口型）")
        for c, n in over:
            L.append(f"- {c}：{n} 字")
    return w("02_分镜脚本.md", "\n".join(L))


# ============ 03 资产图提示词（Qwen Image 2.1 文生图规范 · observer 视角） ============
def build_assets():
    L = [f"# 《{D.TITLE}》资产图提示词 · Qwen Image 2.1 文生图", "",
         f"> 共 {len(D.ASSETS)} 张：角色五视图设定板 + 场景镜头视角空镜 + 道具单张。全部中文，可直接复制粘贴。", "",
         "> **角色按用户模板（3:4 白底上下分区五视图）**：上部面部特写二视图（正面+左侧90度、可辨认为同一人）；"
         "下部全身三视图（正面无头部、左侧90度无头部、背面有头部），三张全身共用五条绝对基准"
         "（脚底线/髋线/肩线/颈部切断面对齐下巴底/身高比例）。3:4 写进正文，出图节点同步设 3:4。", "",
         "> **场景按视频镜头视角写**：电影摄像机平视机位（贴近人眼高度、真实纵深透视）的无人实景空镜，"
         "不再是 45° 等轴测全景；画面方位与站位锚点一致。", "",
         "> **道具仅单张白底写实照**（全貌+关键细节）。场景/道具按 Qwen Image 2.1 observer 规范："
         "分区走位、颜色带材质修饰、光照独立成句、结尾整体构图；画幅 16:9 在出图节点设置（不写进正文）。", ""]
    for n, a in D.ASSETS.items():
        L += [f"## 图{n} · {a['name']}（{a['type']} · {a['code']}）", "",
              "```text", D.ASSET_PROMPT[n], "```", ""]
    return w("03_资产图提示词.md", "\n".join(L))


# ============ 04 音色参考提示词（Qwen3-TTS VoiceDesign） ============
def voice_prompt(n):
    """Qwen3-TTS「音色描述」节点拼接顺序：基础音色, 音色质感, 情感状态, 风格场景, 自定义描述."""
    v = D.VOICE_DESC[n]
    return ", ".join([v['base'], v['timbre'], v['emotion'], v['style'], v['custom']]) + "."


def build_voice():
    L = [f"# 《{D.TITLE}》音色参考提示词 · Qwen3-TTS VoiceDesign", "",
         "> 书写格式照 ComfyUI-HAIGC-QwenTTS「Qwen3 TTS 音色描述 / 预设音色」节点："
         "基础音色 → 音色质感 → 情感状态 → 风格场景 → 自定义描述，英文逗号分隔、句末句号；"
         "中文选项由插件 `VOICE_DESC_MAP` 映射为内置英文描述。", "",
         "> 出声节点：模型 `Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign` +「声音设计」，提示词字段填下方「音色提示词」；"
         "参考音频走「声音克隆 / Base 模型」节点生成 wav 后供 H3 挂载。", "",
         "> **参考音频仅作为声音参考**：H3 只取音色/语气，不照抄词句与节奏、不驱动口型；"
         "台词与逐字口型以 H3 提示词 `<d>` 块为准。", ""]
    for n, v in D.VOICE_DESC.items():
        L += [f"## 音频{n} · {D.VOICE_LABEL[n]}", "",
              f"- **参考音频**：`{v['audio']}`｜**节点选择**：{v['node']}",
              f"- **自定义描述**：{v['custom']}",
              "- **音色提示词**（可直接复制，填入声音设计节点「提示词」）：", "",
              "```text", voice_prompt(n), "```", ""]
    return w("04_音色参考提示词.md", "\n".join(L))


# ============ 05 H3 视频提示词（V8 Ref2VA 六段式 · 资产图参考生视频） ============
def ref_assets_of(s):
    """该镜参考资产图：角色(排除混入的道具号) → 场景 → 道具，去重。
    返回资产图全局号；提示词里会按本镜顺序重编号为段内槽位（用户裁定 2026-11-30）。"""
    refs = []
    for n in s['chars']:
        if D.ASSETS.get(n, {}).get('type') == '角色' and n not in refs:
            refs.append(n)
    if s['scene'] not in refs:
        refs.append(s['scene'])
    for n in s['props']:
        if D.ASSETS.get(n, {}).get('type') == '道具' and n not in refs:
            refs.append(n)
    return refs


def renumber_h3(text, refs):
    """★段内占位符重编号（用户裁定 2026-11-30）：
    <Subject N>/<Picture N> 不按资产图全局序号，而按本镜出现顺序从 1 递增，每镜重新从 1 开始；
    (SN) 同步跟随；参考音频按定义行顺序占 audio 1/2/3（导演台音频槽，与图片槽独立）；
    上一段复现区引用本镜未挂载的主体时退化为纯名称，避免未定义 <Subject N>。"""
    m = {g: i + 1 for i, g in enumerate(refs)}

    def _named(mm):
        g, name = int(mm.group(1)), mm.group(2)
        return mm.group(0) if g in m else name

    text = re.sub(r'<Subject (\d+)>（([^）]*)）', _named, text)
    text = re.sub(r'<Subject (\d+)>',
                  lambda mm: f'<Subject {m.get(int(mm.group(1)), int(mm.group(1)))}>', text)
    text = re.sub(r'<Picture (\d+)>',
                  lambda mm: f'<Picture {m.get(int(mm.group(1)), int(mm.group(1)))}>', text)
    text = re.sub(r'<Subject (\d+)>（S\d+）',
                  lambda mm: f'<Subject {mm.group(1)}>（S{mm.group(1)}）', text)
    a, b = text.find('subject_definitions:'), text.find('\nsummary:')
    if a >= 0 and b > a:
        block, cnt = text[a:b], [0]

        def _aud(_mm):
            cnt[0] += 1
            return f'<audio {cnt[0]}>'

        text = text[:a] + re.sub(r'<audio \d+>', _aud, block) + text[b:]
    return text


def lock_desc(n, s=None):
    """retention_analysis 保留锚：角色取该镜外观标志物（按 LOOK_PHASE 阶段），场景/道具取 IMGFX 首段。"""
    a = D.ASSETS[n]
    if a['type'] == '角色':
        look = D.look_of(s, n) if (s is not None and hasattr(D, 'look_of')) else D.LOOK.get(n, '')
        parts = [x for x in look.replace('身穿', '').split('、') if x]
        core = ('、'.join(parts[:-1]) + '与' + parts[-1] if len(parts) > 1
                else (parts[0] if parts else a['name']))
        return core + '全程保留'
    txt = getattr(D, 'IMGFX', {}).get(n) or a.get('short') or a['name']
    return (txt.split('，')[0] if '，' in txt else txt[:24]) + '保留'


def style_name():
    """当前选中风格的中文名（未选返回 None）。"""
    slug = getattr(D, 'DIRECTOR_STYLE', None)
    return slug if slug else None


def style_line():
    """风格底行：写实底恒定；指定风格时把其参数转译为可执行中文追加，禁导演人名入正文。"""
    base = (getattr(D, 'STYLE', '真实写实风格、实拍质感')
            + "。真实摄影机拍摄的实拍质感，非 CG、非渲染、非 AI 生成感。")
    ov = getattr(D, 'STYLE_OVERRIDE', None)
    if not ov or not getattr(D, 'DIRECTOR_STYLE', None):
        return base
    # 顺序固定：镜头 → 光色 → 剪辑 → 表演；ai 偏向是生成流程约束，不写进单镜正文
    parts = [f"{k}：{ov[k]}" for k in ('camera', 'light', 'edit', 'perf') if ov.get(k)]
    return (base + "\n导演风格要求（按下列可执行参数体现，不写风格名）："
            + "；".join(parts) + "。仍保持真实实拍质感；景别与运镜以本镜正文的镜头描述为准，"
            "同场景固定机位禁推拉，换场按剧情需要才用推拉且占比 ≤15%。")


def _guide_cfg():
    fps = getattr(D, 'FPS', 24)
    frames = getattr(D, 'GUIDE_FRAMES', 0)
    audio_sec = getattr(D, 'AUDIO_GUIDE_SEC',
                        getattr(D, 'AUDIO_GUIDE_FRAMES', 24) / fps)
    margin = getattr(D, 'SILENCE_MARGIN', 0.5)
    repro_sec = getattr(D, 'REPRO_SEC', frames / fps + 0.08 if frames else 0.0)
    return (frames, getattr(D, 'OVERLAP_SEC', audio_sec + margin if frames else 0.0),
            getattr(D, 'OVERLAP_TC', '00:00.000'), fps, audio_sec, margin, repro_sec)


def shot_guide(s):
    """v6.1：本镜是否启用段间引导（全局开 + dur≥门槛 + 非首镜 + 与前镜同场景）。
    D.shot_guide 存在时以其为准（模板已内置场景门）；旧数据回退到本地判定。"""
    frames, sec, tc, fps, audio_sec, margin, repro_sec = _guide_cfg()
    if not frames or s.get('no', 1) <= 1:
        return False
    fn = getattr(D, 'shot_guide', None)
    if fn:
        return bool(fn(s))
    _shots = getattr(D, 'SHOTS', []) or []
    _prev = next((x for x in _shots if x.get('no') == s.get('no') - 1), None)
    return True if _prev is None else _prev.get('scene') == s.get('scene')


def guide_head(s):
    """段间引导复现区（第 2 镜起）：[Shot 1] 只复现固定 Guide 区，绝不写新剧情。
    官方 H3 规范 §5：新剧情写进段首 [Shot 1] 会与固定 Guide 争夺同一时间范围 → 开头乱说话。
    ★v6 根治：H3 只认 <d> 驱动说话；此处（无 <d> 的复现区）禁出现任何说话语义词，
    包括「没有台词」这类否定式——见词即激活说话意图却无内容可念 → 模型自编台词。"""
    frames, sec, tc, _, audio_sec, margin, repro_sec = _guide_cfg()
    if not shot_guide(s):
        return ""
    prev = D.SHOTS[s['no'] - 2]
    prev_roles = [c for c in prev['chars'] if D.ASSETS.get(c, {}).get('type') == '角色']
    prev_who = ("、".join(f"<Subject {c}>（{D.ASSETS[c]['name']}）" for c in prev_roles)
                if prev_roles else "画面中人物与景物")
    cam = perf(prev)[4]
    return (f"[Shot 1] 于 00:00.000–{tc}（共 {repro_sec} 秒）是上一段末尾的静止画面复现："
            f"{prev_who}的站位/姿态/表情/视线/朝向/构图/灯光方向/颜色/道具位置"
            f"与上一段最后一帧完全一致（上一段景别机位：{cam}），"
            f"画面像定格照片一样安静，只有自然光与静止的陈设。\n")


def guide_tail(s):
    """段尾画面收势：只写可稳定延续的静止画面，禁任何说话语义词。
    v6：音频 pin 已源码关闭；5 帧视频 pin 只需段尾留安静定格供下段复现。短镜（关引导）走普通收势。"""
    frames, sec, _, fps, audio_sec, margin, _ = _guide_cfg()
    if not shot_guide(s):
        # 引导已全局关闭：不再给独立镜加 0.5s 定格，避免每镜尾部出现卡顿感
        return ""
    return (f" 末 {sec} 秒画面收势定格：姿态/表情/视线/道具位置/光线全部保持不变，"
            f"只有环境底噪平稳延续，供下一段 {frames} 帧引导帧复现"
            f"（音频由本段全新生成、不续接，下段裁切 {frames/fps:.3f}s 只承接安静的定格画面）。")


def timebox(s, roles_in):
    """v6：引导镜台词显式时间窗——说完点=总时长-段尾定格，与定格首尾相接，
    上段结尾闭口安静 → 下段视频 pin 不再钉到张嘴画面。句紧跟 <d> 属台词区，不触发说话语义门。
    无台词镜/独立镜（关引导）不处理。"""
    frames, sec, tc, fps, audio_sec, margin, repro_sec = _guide_cfg()
    if not shot_guide(s) or not s.get('line'):
        return ""
    def _tc(x):
        x = max(0.0, float(x)); return f"00:{int(x):02d}.{int(round((x % 1) * 1000)):03d}"
    end = s['dur'] - sec
    if end <= repro_sec:
        return ""
    return (f" 时间限定：本句自 {tc} 起念、至 {_tc(end)} 前念完，"
            f"{_tc(end)} 即刻进入段末 {sec} 秒画面收势定格，与定格首尾相接不再开口。")


def h3_prompt(s):
    """看板「③ 投喂提示词原文」六段式：subject_definitions / summary / retention_analysis /
    detailed_description / overall_soundscape / non_diegetic_music。
    定义行 <Subject N>=名：描述（来自 <Picture N>），角色附音色；正文 <Subject N>（SN）x==N。"""
    refs = ref_assets_of(s)
    imgfx = getattr(D, 'IMGFX', {})
    # 先定本镜参考音频号：定义段与正文必须用同一个 N（0=旁白、无资产号的鸟单独编号）
    vd = getattr(D, 'VOICE_DESC', {})
    bird_key = next((k for k, lab in getattr(D, 'VOICE_LABEL', {}).items()
                     if '鸟' in lab), None)
    audio_n = (s['speaker'] if s['speaker'] in vd
               else bird_key if s['line'] and bird_key
               else next((c for c in roles_in(s) if c in vd), None))

    # ① subject_definitions
    defs = []
    for n in refs:
        a = D.ASSETS[n]
        desc = (D.imgfx_of(s, n) if hasattr(D, 'imgfx_of') else imgfx.get(n)) or f"{a['name']}：{a.get('short', '')}"
        line = f"<Subject {n}>={a['name']}：{desc}"
        if a['type'] == '角色':
            line += (f"。音色：{D.VOICE[n]}（来自 <Picture {n}>）。"
                     f"参考音频 <audio {n}>（仅作为声音参考）。")
        else:
            line += f"（来自 <Picture {n}>）。"
        defs.append(line)
    # 参考音频定义占位符必须写在最前面、与资产图定义写在一起：
    # 有资产图的角色已随其定义行声明；无资产图的旁白/鸟单独补一行。
    if audio_n is not None and not any(f"<audio {audio_n}>" in d for d in defs):
        who = getattr(D, 'VOICE_LABEL', {}).get(audio_n, "画外声音")
        voice = getattr(D, 'VOICE', {}).get(audio_n) or vd.get(audio_n, {}).get('node', '')
        defs.append(f"{who}（无资产参考图）：音色：{voice}。"
                    f"参考音频 <audio {audio_n}>（仅作为声音参考）。")

    # ② summary
    roles = roles_in(s)
    cited = roles or [s['scene']]
    if len(cited) == 1:
        ctext = f"<Subject {cited[0]}>"
    elif len(cited) == 2:
        ctext = f"<Subject {cited[0]}> 与 <Subject {cited[1]}>"
    else:
        ctext = "、".join(f"<Subject {n}>" for n in cited[:-1]) + f" 与 <Subject {cited[-1]}>"
    e, ex, ey, micro, cam = perf(s)
    _shots = getattr(D, 'SHOTS', [])
    _prev = _shots[s['no'] - 2] if s['no'] > 1 and len(_shots) >= s['no'] else None
    same_scene = _prev is not None and _prev.get('scene') == s.get('scene')
    act_label = "一镜内连续完成多段动作" if s.get('merged') else "一镜一完整动作"
    frames, sec, tc, _, audio_sec, margin, repro_sec = _guide_cfg()
    if shot_guide(s):
        summary = (f"[video continuation + reference generation] 视频引用 {ctext}，"
                   f"{scene_of(s)}里的一场{e}，{s['dur']} 秒单镜、{act_label}；"
                   f"段首 {repro_sec} 秒为静止画面复现区，新画面与新动作自 {tc} 起；"
                   f"段末 {sec} 秒画面定格收势（音频由本段全新生成不续接，下段 {frames} 帧只承接安静定格画面）。")
    else:
        cont = "，与上一镜同场景连续、固定机位衔接" if same_scene else ""
        summary = (f"[reference generation] 视频引用 {ctext}，{scene_of(s)}里的一场{e}，"
                   f"{s['dur']} 秒单镜、{act_label}{cont}。")

    # ③ retention_analysis
    rets = [f"<Subject {n}>（出现于 [Shot 1] 至 [Shot 1]）：fully_preserved - {lock_desc(n, s)}。"
            for n in refs]

    # ④ detailed_description
    rel, act = s['frame'], s['action']
    # frame 首段的景别/机位与 camera 重复，去掉
    m = re.match(r'^([^，]+)，', rel)
    if m and any(k in m.group(1) for k in getattr(D, 'FRAMING', {})):
        rel = rel[m.end():]
    for n in sorted(refs, key=lambda x: -len(D.ASSETS[x]['name'])):
        nm = D.ASSETS[n]['name']
        rel = rel.replace(nm, f"<Subject {n}>（{nm}）")
        act = act.replace(nm, f"<Subject {n}>（{nm}）")
    lead = (f"<Subject {roles[0]}>（{D.ASSETS[roles[0]]['name']}）" if roles
            else f"<Subject {s['scene']}>（{scene_of(s)}）")
    if rel.startswith(lead):
        rel = rel[len(lead):].lstrip('，')
        gap = ''
    else:
        gap = ' '
    # 长镜（≥8s）单一分镜贯穿整段，明确「一镜到底不切镜」防 H3 长段自行分切
    longtake = "一镜到底、全程单一连续镜头、不切镜不剪辑；" if s['dur'] >= 8 else ""
    # 同场景不推拉：固定机位/固定景别正向描述（换场镜保留原运镜）
    fixed = "固定机位、固定景别、画面稳定；" if same_scene else ""
    core = (f"{cam}，{fixed}{longtake}画面主体 {lead}{gap}{rel}。{act_label}：{act}。"
            f"表演：情绪为{e}，表情{ex}，眼神{ey}；{s['dur']} 秒内{micro}，"
            f"情绪连续不跳变、不呆滞，眼神始终有焦点。")
    frames, sec, tc, _, audio_sec, margin, repro_sec = _guide_cfg()
    if shot_guide(s):
        # 官方 §5：新剧情只能从 overlap 结束处 without a cut 继续，不能写进 [Shot 1]
        shot = guide_head(s) + f"From {tc}, without a cut, " + core
    else:
        shot = "[Shot 1] " + core

    # 台词行 + 口型锁定（speaker=0 为画外旁白：出声不出镜、口型锁落画面人物闭口）
    if s['speaker'] == 0:
        speech = (f"画外旁白以{D.VOICE[0]}说：<d>[Chinese] {s['line']}</d> 旁白不出镜、不做口型；"
                  + (f"画面中的{'、'.join(f'<Subject {c}>（{D.ASSETS[c]['name']}）' for c in roles)}保持闭口、不做口型动作，仅有环境反应。"
                     if roles else "画面中无人物开口，不做口型动作。"))
    elif s['speaker']:
        sp = s['speaker']
        speech = (f"<Subject {sp}>（S{sp}）以{D.VOICE[sp]}说：<d>[Chinese] {s['line']}</d>"
                  f" 说话人锁定：<Subject {sp}>（{D.ASSETS[sp]['name']}）开口，嘴唇随台词逐字开合、"
                  f"严格对口型（lip-sync），声画同步。")
        if len(roles) >= 2:
            others = "、".join(f"<Subject {c}>（{D.ASSETS[c]['name']}）" for c in roles if c != sp)
            speech += f"画面中的{others}保持闭口、不做口型动作，仅有倾听与表情反应。"
    elif s['line']:
        speech = (f"画面中{D.BIRD_LOOK}开口，喙部随鸟语开合、严格对口型（lip-sync），声画同步；"
                  f"{getattr(D, 'BIRD_NAME', '鸟')}以{getattr(D, 'BIRD_VOICE', '鸟鸣般清亮的声线')}"
                  f"说：<d>[Chinese] {s['line']}</d>")
        if roles:
            others = "、".join(f"<Subject {c}>（{D.ASSETS[c]['name']}）" for c in roles)
            speech += f"画面中的{others}保持闭口、不做口型动作，仅有倾听与表情反应。"
    else:
        speech = "口型锁定：画面中人物保持闭口，不做说话或口型动作。"

    for n in refs:
        if f"<Subject {n}>" not in shot and f"<Subject {n}>" not in speech:
            lead_in = ('背景是' if D.ASSETS[n]['type'] == '场景'
                       else '前景可见' if D.ASSETS[n]['type'] == '道具' else '画面中可见')
            shot += f" {lead_in}<Subject {n}>（{D.ASSETS[n]['name']}）。"
    style = style_line()
    # 参考音频只在 ① 定义段声明一次；正文靠说话人 ID (SN) 绑定音色，不再写 <audio N>
    # ★H3 乱说话根治：说话语义只允许出现在 <d> 那一句里（说/开口/口型/lip-sync 都紧邻 <d>）。
    # 复现区、From 转场、段尾、summary、soundscape 一律零说话语义词——
    # 非 <d> 区出现「新起句/不重复尾字/补说/续说/开口/无残留尾字」等词，H3 会激活说话意图却无内容可念，
    # 于是自编一句 → 开头乱说。重复尾字已由裁切物理覆盖，无需再堆否定词。
    detailed = style + "\n" + shot + " " + speech + timebox(s, roles) + guide_tail(s)

    sound = D.SCENE_SOUND.get(s['scene'], "环境底噪")
    for pid in s['props']:
        if pid in getattr(D, 'PROP_SOUND', {}):
            sound += "、" + D.PROP_SOUND[pid]
    if shot_guide(s):
        sound = (f"00:00.000–{tc} 环境底噪与上一段无缝延续；"
                 f"{tc} 后{sound}；"
                 f"本段末 {sec} 秒只余环境底噪平稳延续，供下一段衔接。")
    return renumber_h3("\n\n".join([
        "subject_definitions:\n" + "\n".join(defs),
        "summary:\n" + summary,
        "retention_analysis:\n" + "\n".join(rets),
        "detailed_description:\n" + detailed,
        "overall_soundscape:\n" + sound,
        "non_diegetic_music:\n无配器，仅保留" + scene_of(s) + "环境底噪",
    ]), refs)


def build_h3():
    L = [f"# 《{D.TITLE}》H3 投喂提示词原文 · 资产图参考生视频", "",
         f"> 共 {len(D.SHOTS)} 条，每镜一条、每镜时长取该镜 dur（整数秒 4–10s，一镜一段不合并）；占位符按**本镜出现顺序**从 1 起排（<Subject 1>/<Picture 1>、2、3…，每镜重新从 1 开始），按 subject_definitions 顺序挂载该镜资产图即可生成。", "",
         "> 六段式与看板「③ 投喂提示词原文」一致：subject_definitions / summary / "
         "retention_analysis / detailed_description / overall_soundscape / non_diegetic_music；"
         "定义行 `<Subject N>=名：描述（来自 <Picture N>）`，N=本镜槽位（非资产图全局号）；角色附音色与参考音频；参考音频按 H3 无映射模式写 `<audio N>`，按定义行顺序占音频 1/2/3 槽，只在 subject_definitions 声明（无资产图的旁白/鸟单独补行），正文靠说话人 ID (SN) 绑定音色、不再写音频占位符；正文 `<Subject N>（SN）` 与本镜槽位 N 对齐，"
         "台词逐字保留于 <d> 块。", "",
         "> **参考音频**（见 `04_音色参考提示词.md`）仅作为声音参考：只取音色/语气，不照抄词句与节奏、不驱动口型；"
         "台词与逐字口型以 `<d>` 块为准。", ""]
    frames, sec, tc, fps, audio_sec, margin, repro_sec = _guide_cfg()
    if any(shot_guide(s) for s in D.SHOTS):
        L += [f"> **段间引导（显式重开，非默认）**：`GUIDE_FRAMES={frames}`（合法档位 5/22/39/56，裁切 {frames/fps:.3f}s）。"
              f"音频 pin 仍须在导演台源码 `executor_core.py` 用 `PIN_CONTINUITY_AUDIO=False` 关闭；"
              f"非台词区（summary/复现区/段尾/soundscape）零说话语义词，说话语义只在 `<d>` 那一句；"
              f"引导镜台词加显式时间窗「说完点 = 总时长 − 段尾定格 {sec}s」。"
              f"段首 00:00.000–{tc}（{repro_sec}s）为纯正向静止复现，新画面从 `From {tc}, without a cut` 起。", ""]
    else:
        L += ["> **段间引导全局关闭（用户裁定 2026-11-30，v1.6.13）**："
              "尾帧/首帧叠加与声音错乱仍会发生，故 `GUIDE_FRAMES=0`、导演包 `continuityEnabled=false`、"
              "所有段 `continuityFromPrev=false`；H3 不写复现区/时间窗/段尾定格，每镜独立生成。"
              "衔接靠两条前端规则保证：同场景同人物同说话人且合并后 ≤10s、台词 ≤26 字必须并成一镜；"
              "同场景固定机位禁推拉，换场按剧情需要才用推拉（≤15%）。", ""]
    if style_name():
        slug = style_name()
        ov = getattr(D, 'STYLE_OVERRIDE', {}) or {}
        L += [f"> **导演风格覆盖层**：`DIRECTOR_STYLE={slug}`（见 `references/director-styles.md`）。"
              "风格名不进正文，已转译为镜头/光色/剪辑/表演参数写入每条 `detailed_description`；"
              "真实写实底、同场景禁推拉、换场推拉 ≤15% 的硬门不受影响。", ""]
        if ov.get('ai'):
            L += [f"> **生成流程偏向**：{ov['ai']}", ""]
    for s in D.SHOTS:
        L += [f"## {s['code']} · 第{s['ep']}集 · {scene_of(s)}", "",
              f"**参考资产**：{'、'.join(D.ASSETS[n]['name'] for n in ref_assets_of(s))}｜**时长**：{s['dur']}s", "",
              "```text", h3_prompt(s), "```", ""]
    p = w("05_H3视频提示词.md", "\n".join(L))
    d = os.path.join(ROOT, "逐镜投喂")
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        if f.endswith('.txt'):
            os.remove(os.path.join(d, f))
    for s in D.SHOTS:
        io.open(os.path.join(d, f"{s['code']}.txt"), 'w', encoding='utf-8').write(h3_prompt(s) + "\n")
    return p


if __name__ == "__main__":
    # 六产物：00故事梗概 → 01剧本 → 02分镜脚本 → 03资产图提示词 → 04音色参考提示词 → 05H3视频提示词
    for f in (build_synopsis, build_script, build_storyboard, build_assets, build_voice, build_h3):
        print("生成", f.__name__, "->", os.path.basename(f()))
