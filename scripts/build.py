# -*- coding: utf-8 -*-
"""通用六产物生成器 — 读项目 _构建/data.py，产出：
00故事梗概 / 01剧本 / 02分镜脚本 / 03资产图提示词 / 04音色参考提示词 / 05_H3视频提示词 + 逐镜投喂/*.txt
流程：故事梗概（创作初衷锚点）→ 剧本（开场钩子模式可选：旁白/入戏/无）→ 分镜脚本 → 资产图提示词 → 音色参考提示词 → H3视频提示词（V8 Ref2VA 资产参考生视频）。

用法：把本文件与 assets/project_template/ 三个数据文件一起放到项目 _构建/，
      cd _构建 && python build.py
"""
import io, os, re
import data as D
import film_direction as FD

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 项目根（_构建 的上一级）


def w(name, text):
    p = os.path.join(ROOT, name)
    io.open(p, 'w', encoding='utf-8').write(text)
    return p


def assets_of(s):
    return [D.ASSETS[n]['name'] for n in s['chars'] if n in D.ASSETS]


def roles_in(s):
    return [c for c in s['chars'] if D.ASSETS.get(c, {}).get('type') == '角色']


# ---------- 无资产号发声体（通用能力，不绑定任何具体角色/动物）----------
# 有些剧本存在「不出资产图但要出声」的主体（旁白之外的画外声、动物、灵体、机器等）。
# 统一在 VOICE_LABEL 里用「无资产号」标注其编号；发声体的外观/声线由数据给，
# 脚本只读这些字段，不预设任何具体主体与发声部位。BIRD_* 仅作旧项目向后兼容别名。
def free_speaker_key():
    for k, lab in (getattr(D, 'VOICE_LABEL', None) or {}).items():
        if k == 0:
            continue  # 0 是画外旁白，另有句式
        if '无资产号' in str(lab) or '无参考图' in str(lab):
            return k
    return None


def free_speaker(attr, default):
    """读通用 FREE_SPEAKER_* 字段；未定义时回落旧 BIRD_* 别名，再回落 default。"""
    return (getattr(D, 'FREE_SPEAKER_' + attr, None)
            or getattr(D, 'BIRD_' + attr, None)
            or default)


# ---------- 开场钩子模式（画外旁白不是所有剧本都适用，按剧本内容三选一）----------
# narration = 2–3 镜 speaker=0 画外旁白（先抛结论/悬念再发问）；
# in_scene   = 1–3 镜剧中人物台词或无声动作钩子，全程无画外旁白、无音频0；
# none       = 不设钩子镜，正片第一镜直接开场。
HOOK_MODES = ('narration', 'in_scene', 'none')
HOOK_LABEL = {'narration': '画外旁白钩子', 'in_scene': '入戏钩子（剧中人物/动作）',
              'none': '直接入正片（无钩子镜）'}


def hook_mode():
    m = getattr(D, 'HOOK_MODE', 'narration')
    if m not in HOOK_MODES:
        raise ValueError(f'HOOK_MODE={m!r} 非法，只能是 {HOOK_MODES}')
    return m


def hook_shots():
    """开场钩子镜：tag 以「开场钩子」开头（旁白 / 入戏两种）。"""
    return [s for s in D.SHOTS if str(s.get('tag') or '').startswith('开场钩子')]


def story_shots():
    ids = {id(s) for s in hook_shots()}
    return [s for s in D.SHOTS if id(s) not in ids]


def voice_entries():
    """04/看板要输出的音色条目：非旁白模式不生成音频0_旁白.wav。"""
    return [(n, v) for n, v in D.VOICE_DESC.items()
            if not (n == 0 and hook_mode() != 'narration')]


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
          f"- **开场钩子模式**：`HOOK_MODE={hook_mode()}`（{HOOK_LABEL[hook_mode()]}）。"
          "画外旁白为可选项，按剧本内容选择，不是所有剧本都加旁白。", "",
          "## 改编铁律（校验器锁定）", ""]
    for r in sy['redlines']:
        L.append(f"- {r}")
    slug = getattr(D, 'DIRECTOR_STYLE', None)
    if slug:
        L += ["", "## 导演风格（第零步选择门）", "",
              f"- **选中风格**：{slug}（按故事梗概关键词匹配，见 `references/director-styles.md`）",
              "- **注入方式**：只把镜头 / 光色 / 剪辑 / 表演参数转译进 H3，且按镜型（action / emotion / dialogue / silent）分别注入匹配参数；风格名不进正文。", ""]
        for k, v in (getattr(D, 'STYLE_OVERRIDE', None) or {}).items():
            L.append(f"- **{k}（通用）**：{v}")
        profiles = getattr(D, 'STYLE_SHOT_PROFILES', None) or {}
        if profiles:
            L.append("- **按镜型覆盖**（仅本剧实际出现的镜型列出，其余镜不写该参数）：")
            for typ, po in profiles.items():
                if not any(shot_style_type(s) == typ for s in D.SHOTS):
                    continue
                for k, v in po.items():
                    L.append(f"  - {typ} / {k}：{v}")
        L.append(f"- **实际镜型分布**：{', '.join(f'{t}={sum(1 for s in D.SHOTS if shot_style_type(s)==t)}' for t in SHOT_STYLE_TYPES)}")
    return w("00_故事梗概.md", "\n".join(L) + "\n")


# ============ 01 剧本 ============
def build_script():
    hooks = hook_shots()
    hm = hook_mode()
    opening = (f"开场 {len(hooks)} 镜{HOOK_LABEL[hm]}" if hooks else "无钩子镜，正片直接开场")
    L = [f"# 《{D.TITLE}》短剧剧本 · 六产物管线版", "",
         f"> {D.SOURCE}｜{len(D.SHOTS)} 镜 × {D.DUR}s = {len(D.SHOTS)*D.DUR:.0f}s｜{D.ASPECT}｜台词逐字保留｜{opening}", ""]
    if hooks:
        L += [f"## 开场钩子（{'画外旁白' if hm == 'narration' else '剧中人物/动作'}）", ""]
        for s in hooks:
            if s['speaker'] == 0:
                who, label = '画外旁白', '旁白'
            elif s['speaker']:
                who, label = D.ASSETS[s['speaker']]['name'], '台词'
            else:
                who, label = '动作', '动作'
            L += [f"**[{s['code']}]** 场景：{scene_of(s)}｜{who}",
                  f"- 画面：{s['frame']}", f"- {label}：{s['line'] or s['action']}", ""]
    for ep in D.EPISODE_TITLE:
        L += [f"## 第{ep}集 · {D.EPISODE_TITLE[ep]}", ""]
        for s in [x for x in story_shots() if x['ep'] == ep]:
            L.append(f"**[{s['code']}]** 场景：{scene_of(s)}｜在场：{'、'.join(assets_of(s)) or '无'}")
            L.append(f"- 动作：{s['action']}")
            if s['line']:
                if s['speaker'] == 0:
                    who = '画外旁白'
                else:
                    who = D.ASSETS[s['speaker']]['name'] if s['speaker'] else free_speaker('NAME', '画外发声者')
                L.append(f"- {who}：{s['line']}")
            else:
                L.append(f"- {s['line'] or s['tag']}")
            L.append("")
    return w("01_剧本.md", "\n".join(L))


# ============ 02 分镜脚本 ============
_CAM_FIX_WORDS = ('全程固定机位、', '全程固定机位，', '一镜到底、', '一镜到底',
                  '固定机位一镜到底；', '固定机位一镜到底')


def _strip_fixed(text):
    out = str(text or '')
    for _w in _CAM_FIX_WORDS:
        out = out.replace(_w, '')
    return out.strip()


def storyboard_rows():
    """分镜脚本表 + 看板共用单一真相源：段级行 + 段内 shot 快照（切点/画面/动作/台词）。

    老项目无 _shots 字段时退化为单 shot（一段一镜），不破坏向后兼容。
    """
    rows = []
    for s in D.SHOTS:
        _shs = s.get('_shots') or [s]
        _acc, cells = 0.0, []
        for k, sh in enumerate(_shs, 1):
            tc = f"{_acc:.3f}s"
            fr_full = _strip_fixed(sh.get('frame'))
            fr = _strip_fixed(str(sh.get('frame') or '').split('，', 1)[-1])
            line = sh.get('line') or f"〔{sh.get('tag') or '无台词'}〕"
            cells.append({'k': k, 'tc': tc, 'frame': fr, 'frame_full': fr_full,
                          'line': line, 'action': sh.get('action') or '',
                          'dur': sh.get('dur') or s['dur'],
                          'speaker': sh.get('speaker')})
            _acc += float(sh.get('dur') or s['dur'])
        rows.append({'code': s['code'], 'ep': s['ep'], 'dur': s['dur'], 'n': len(_shs),
                     'sc': scene_of(s), 'ch': '、'.join(assets_of(s)) or '—',
                     'pr': '、'.join(props_of(s)) or '—', 'cells': cells})
    return rows


def build_storyboard():
    L = [f"# 《{D.TITLE}》分镜脚本 · 资产图直接参考生视频", "",
         "> V8 写法：**段（生成单元，4–10s）→ 段内多个 shot（切镜）**。每生成段一条 H3 Ref2VA 提示词，"
         "段内 shot 按剧情切分、各自有景别/画面/动作/台词，切点时刻由累计秒数推导；一段多 shot 时提示词含多个 `[Shot k]`。"
         "相邻同人同场景按「能并则并 → 穿插换人 → 逻辑强绑定登记豁免」处置，避免硬切。", "",
         "| 段号 | 集 | 段时长 | shot数 | 场景 | 在场人物 | 道具 | 段内 shot（切点·画面·台词） |",
         "|---|---|---|---|---|---|---|---|"]
    _rows = storyboard_rows()
    for r in _rows:
        _cells = '<br>'.join(f"**S{c['k']}@{c['tc']}** {c['frame']}｜{c['line']}" for c in r['cells'])
        L.append("| {code} | {ep} | {dur}s | {n} | {sc} | {ch} | {pr} | {cells} |".format(
            code=r['code'], ep=r['ep'], dur=r['dur'], n=r['n'], sc=r['sc'],
            ch=r['ch'], pr=r['pr'], cells=_cells))
    _multi = [r for r in _rows if r['n'] > 1]
    if _multi:
        L += ["", "## 多 shot 段明细（一条提示词 · 段内切镜）", "",
              "> 一段一条 H3 提示词、段内多个 `[Shot k]`；切点为段内累计秒数，"
              "`without a cut` 表示同一生成段内连续画面。", ""]
        for r in _multi:
            L += [f"### {r['code']} · 第{r['ep']}集 · {r['sc']} · {r['dur']}s（{r['n']} shot）", ""]
            for c in r['cells']:
                _who = c['speaker'] if c['speaker'] is not None else '—'
                L += [f"- **Shot {c['k']}** ｜ 切点 {c['tc']} ｜ 时长 {c['dur']}s ｜ 说话人 {_who}",
                      f"  - 画面：{c['frame_full']}",
                      f"  - 动作：{c['action']}",
                      f"  - 台词：{c['line']}", ""]
    # 导演阐述：一个人代替一个剧组——镜头动机 / 动作接点 / 视线轴线 / 摄影 / 光影 / 表演三拍
    L += ["", "## 逐镜导演阐述（自动推断 · 一个人代替一个剧组）", "",
          "> 以下由剧本内容自动推断，供人工复核：镜头动机说明为何切这一镜，入画/出画说明动作接点，"
          "视线与轴线保证同场不越轴，表演三拍把情绪拆成身体与呼吸的连续变化。", ""]
    for i, s in enumerate(D.SHOTS):
        d = FD.direction(s, i, D.SHOTS, D, shot_style_type(s))
        L += [f"### {s['code']} · {scene_of(s)}｜镜型 {shot_style_type(s)}", "",
              FD.board_text(d), ""]
    L += ["## 时长账", "", f"- 总镜数 {len(D.SHOTS)}｜总时长 {sum(s['dur'] for s in D.SHOTS):.0f}s",
          "- 单镜按剧情需求 4–10s 整数秒：原始单镜 4–5s（台词 ≤ 22 字舒适、23-26 字偏紧、>26 字须拆镜），同场景连续镜合并可达 8–10s（台词 ≤40 字、一镜到底）；"
          "同人物同场景连续镜开段间引导（默认 1 帧首帧锚定：下段取上段尾帧作首帧图）保证衔接，换人/换场关引导", ""]
    over = [(s['code'], s['chars_line']) for s in D.SHOTS
            if s['chars_line'] > (40 if s.get('merged') else 26)]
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
         "台词与逐字口型以 H3 提示词 `<d>` 块为准。", "",
         f"> **开场钩子模式**：`HOOK_MODE={hook_mode()}`（{HOOK_LABEL[hook_mode()]}）；"
         + ("旁白音色见音频0。" if hook_mode() == 'narration'
            else "本剧本不启用画外旁白，故不输出音频0_旁白.wav。"), ""]
    for n, v in voice_entries():
        L += [f"## 音频{n} · {D.VOICE_LABEL[n]}", "",
              f"- **参考音频**：`{v['audio']}`｜**节点选择**：{v['node']}",
              f"- **自定义描述**：{v['custom']}",
              "- **音色提示词**（可直接复制，填入声音设计节点「提示词」）：", "",
              "```text", voice_prompt(n), "```", ""]
    return w("04_音色参考提示词.md", "\n".join(L))


# ============ 05 H3 视频提示词（V8 Ref2VA 六段式 · 资产图参考生视频） ============
def ref_assets_of(s):
    """该镜参考资产图：角色(排除混入的道具号) → 场景 → 道具，去重。
    返回资产图全局号；提示词保留这些全局号，跨镜一致（用户裁定 2026-11-30 晚）。"""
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
    """★全局递增编号（用户裁定 2026-11-30，图片+音频对称）：
    - <Subject N>/<Picture N>/（SN）保留资产图全局号 N，全片一致（图1..图21）；
    - <audio N>：定义行写的是音色资产号（0-based，0=旁白、1=角色1…），
      H3 的 <audio N>/<Audio N> 是 1-based，故统一 +1 转成全局音频号
      （音色资产号+1，1..21），跨镜一致；导演包音频槽 index=G-1=音色资产号。
    公共参数池挂全部图/音频槽；每镜执行时由导演台 director/global_refs.py
    与 audio_global_refs.py 自动只挑本镜引用到的图<=9 / 音频<=3、
    压缩成 H3 位置编号 <Picture 1..k> / <Audio 1..j>，故 skill 不做段内重排。
    正文靠说话人 ID（SN）绑定音色，不写音频占位符。"""
    a, b = text.find('subject_definitions:'), text.find('\nsummary:')
    if a >= 0 and b > a:
        block = text[a:b]

        def _aud(mm):
            return f'<audio {int(mm.group(1)) + 1}>'

        text = text[:a] + re.sub(r'<audio (\d+)>', _aud, block) + text[b:]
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


SHOT_STYLE_TYPES = ('action', 'emotion', 'dialogue', 'silent')
# 只有真正武打/格斗才归 action；断指、取物、翻窗等单体动作不归 action。
ACTION_WORDS = ('对打', '打斗', '格斗', '交手', '缠斗', '搏斗', '厮杀', '过招',
                '拳脚', '兵刃', '挥剑', '拔剑', '刺出', '踢翻', '招架')
EMOTION_WORDS = ('情绪顶点', '抉择', '回首', '动容', '落泪', '凝视良久',
                 '震惊', '惊骇', '惊慌', '决绝', '忍痛', '痛中', '唏嘘', '怔忡',
                 '热泪', '眼眶泛红', '眼眶红')


def shot_style_type(s):
    """本镜风格档：显式 STYLE_SHOT_TYPE 优先，否则按镜头内容判定。
    情绪档按内容（emotion/action/frame/micro 强情绪词）判定，不依赖 dur≥8（时长按剧情 4–10s，仍需内容判定）。"""
    table = getattr(D, 'STYLE_SHOT_TYPE', None) or {}
    t = table.get(s.get('no')) or table.get(s.get('code')) or s.get('style_type')
    if t:
        if t not in SHOT_STYLE_TYPES:
            raise ValueError(f'镜 {s.get("code")} style_type={t!r} 非法，应 {SHOT_STYLE_TYPES}')
        return t
    text = ' '.join(str(s.get(k) or '') for k in ('tag', 'action', 'frame', 'micro', 'emotion'))
    # 无人空镜（含画外旁白镜）优先判 silent：不注入人物身段/眼神/表情类风格参数
    if not (s.get('chars') or []):
        return 'silent'
    if any(w in text for w in ACTION_WORDS):
        return 'action'
    if any(w in text for w in EMOTION_WORDS):
        return 'emotion'
    if not s['line']:
        return 'silent'
    return 'dialogue'


def style_override_for(s):
    """顶层参数 + 本镜档位覆盖（None/空串=本镜删除该参数）。"""
    ov = dict(getattr(D, 'STYLE_OVERRIDE', None) or {})
    profiles = getattr(D, 'STYLE_SHOT_PROFILES', None) or {}
    for k, v in (profiles.get(shot_style_type(s)) or {}).items():
        if v is None or v == '':
            ov.pop(k, None)
        else:
            ov[k] = v
    return ov


def style_line(s=None):
    """风格底行：写实底恒定；按本镜镜型只注入匹配参数，禁导演人名入正文。"""
    base = (getattr(D, 'STYLE', '真实写实风格、实拍质感')
            + "。真实摄影机拍摄的实拍质感，非 CG、非渲染、非 AI 生成感。")
    if not getattr(D, 'DIRECTOR_STYLE', None):
        return base
    ov = style_override_for(s if s is not None else (D.SHOTS[0] if D.SHOTS else {}))
    # 顺序固定：镜头 → 光色 → 剪辑 → 表演；ai 偏向是生成流程约束，不写进单镜正文
    parts = [f"{k}：{ov[k]}" for k in ('camera', 'light', 'edit', 'perf') if ov.get(k)]
    if not parts:
        return base
    typ = shot_style_type(s) if s is not None else 'default'
    return (base + f"\n导演风格要求（镜型 {typ}，按下列可执行参数体现，不写风格名）："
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


def _first_frame_mode():
    """v7：GUIDE_FRAMES=1 → 首帧锚定（下一段取上一段尾帧作首帧图、不引导音频）。
    插件段间引导新增 1 帧档（continuityOverlapFrames=1 → is_first_frame_mode）。
    老项目无 FIRST_FRAME_MODE 时按 GUIDE_FRAMES==1 推断，向后兼容。"""
    return bool(getattr(D, 'FIRST_FRAME_MODE', getattr(D, 'GUIDE_FRAMES', 0) == 1))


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
    """段间引导头（第 2 镜起）：v7/1 帧首帧锚定——首帧承接上段末帧、无复现区无切点；
    旧 22 帧 motion context——[Shot 1] 只复现固定 Guide 区，新剧情 From … without a cut 起。
    ★v6 根治：H3 只认 <d> 驱动说话；此处（无 <d> 的引导头）禁出现任何说话语义词，
    包括「没有台词」这类否定式——见词即激活说话意图却无内容可念 → 模型自编台词。"""
    frames, sec, tc, _, audio_sec, margin, repro_sec = _guide_cfg()
    if not shot_guide(s):
        return ""
    prev = D.SHOTS[s['no'] - 2]
    here = set(ref_assets_of(s))  # 全局编号：只有本镜定义了的主体才能带 <Subject N>
    prev_roles = [c for c in prev['chars'] if D.ASSETS.get(c, {}).get('type') == '角色']
    prev_who = ("、".join(
        f"<Subject {c}>（{D.ASSETS[c]['name']}）" if c in here else D.ASSETS[c]['name']
        for c in prev_roles) if prev_roles else "画面中人物与景物")
    if _first_frame_mode():
        return (f"[Shot 1] 于 00:00.000 起：首帧承接上一段最后一帧，"
                f"{prev_who}的站位/姿态/表情/视线/朝向/构图/灯光方向/颜色/道具位置"
                f"与上一段末帧自然连续，随后在本段内展开下述动作。\n")
    cam = perf(prev)[4]
    return (f"[Shot 1] 于 00:00.000–{tc}（共 {repro_sec} 秒）是上一段末尾的静止画面复现："
            f"{prev_who}的站位/姿态/表情/视线/朝向/构图/灯光方向/颜色/道具位置"
            f"与上一段最后一帧完全一致（上一段景别机位：{cam}），"
            f"画面像定格照片一样安静，只有自然光与静止的陈设。\n")


def guide_tail(s):
    """段尾画面收势：只写可稳定延续的静止画面，禁任何说话语义词。
    v7/1 帧首帧锚定：下一段取本段最后一帧作首帧图，故段尾留安静定格；旧 22 帧供下段复现。"""
    frames, sec, _, fps, audio_sec, margin, _ = _guide_cfg()
    _scenery = (not (s.get('chars') or []) and '无视线' in str(s.get('eyes') or ''))
    if not shot_guide(s):
        # 引导全局关闭（GUIDE_FRAMES=0）：独立镜不加收势，避免每镜尾部卡顿。
        if not frames:
            return ""
        # 引导开启时的独立镜（换人/换场/首镜）：下一段不 pin 本镜，做 0.5s 普通收势即可。
        if _scenery:
            return " 末 0.5 秒画面定格收势：光线与物件位置稳定下来，只余环境底噪。"
        return " 末 0.5 秒画面定格收势：姿态/表情/视线与道具位置稳定下来，只余环境底噪。"
    if _first_frame_mode():
        return (f" 末 {sec} 秒画面收势定格：姿态/表情/视线/道具位置/光线全部保持不变，"
                f"只有环境底噪平稳延续，供下一段取本段最后一帧作首帧锚定"
                f"（音频由本段全新生成、不续接，下段只承接这张安静的定格尾帧画面）。")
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
    # 注意：此句紧跟 <d> 属台词区；但不得含「开口」等说话语义词、也不得出现完整段尾标记
    # 「末 {sec} 秒画面收势定格」，否则校验器的段尾扫描会从这里误切并抓到说话语义。
    start_tc = "00:00.000" if _first_frame_mode() else tc
    return (f" 时间限定：本句自 {start_tc} 起念、至 {_tc(end)} 前念完，"
            f"{_tc(end)} 即刻进入段末收势，与画面定格首尾相接，保持安静。")


def h3_prompt(s):
    """看板「③ 投喂提示词原文」六段式：subject_definitions / summary / retention_analysis /
    detailed_description / overall_soundscape / non_diegetic_music。
    定义行 <Subject N>=名：描述（来自 <Picture N>），角色附音色；正文 <Subject N>（SN）x==N。"""
    refs = ref_assets_of(s)
    imgfx = getattr(D, 'IMGFX', {})
    # 先定本镜参考音频号：定义段与正文必须用同一个 N（0=旁白、无资产号的鸟单独编号）
    vd = getattr(D, 'VOICE_DESC', {})
    free_key = free_speaker_key()
    audio_n = (s['speaker'] if s['speaker'] in vd
               else free_key if s['line'] and free_key is not None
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
    # 有资产图的角色已随其定义行声明；无资产图的旁白/发声体单独补一行。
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
    # 空镜不写「动作」，改为「画面变化」；act 中的人物接触词改为纯景物描述
    _empty = shot_style_type(s) == 'silent' and not (s.get('chars') or [])
    if _empty:
        act_label = "一镜一完整画面变化"
        act = str(s.get('action') or '')
        act = act.replace('手指或衣袖擦过', '风致轻触').replace('指尖或衣料掠过', '风致拂过')
    else:
        act_label = "一镜内连续完成多段动作" if s.get('merged') else "一镜一完整动作"
        act = s['action']
    frames, sec, tc, _, audio_sec, margin, repro_sec = _guide_cfg()
    if shot_guide(s):
        _head_desc = ("首帧承接上一段最后一帧作锚定、随即进入本段新画面与新动作" if _first_frame_mode()
                      else f"段首 {repro_sec} 秒为静止画面复现区，新画面与新动作自 {tc} 起")
        _tail_desc = ("下一段取本段最后一帧作首帧图" if _first_frame_mode()
                      else f"下段 {frames} 帧只承接安静定格画面")
        summary = (f"[video continuation + reference generation] 视频引用 {ctext}，"
                   f"{scene_of(s)}里的一场{e}，{s['dur']} 秒单镜、{act_label}；"
                   f"{_head_desc}；"
                   f"段末 {sec} 秒画面定格收势（音频由本段全新生成不续接，{_tail_desc}）。")
    else:
        cont = "，与上一镜同场景连续、固定机位衔接" if same_scene else ""
        summary = (f"[reference generation] 视频引用 {ctext}，{scene_of(s)}里的一场{e}，"
                   f"{s['dur']} 秒单镜、{act_label}{cont}。")

    # ③ retention_analysis
    rets = [f"<Subject {n}>（出现于 [Shot 1] 至 [Shot 1]）：fully_preserved - {lock_desc(n, s)}。"
            for n in refs]

    def _tc(x):
        x = max(0.0, float(x)); return f"00:{int(x):02d}.{int(round((x % 1) * 1000)):03d}"

    def _tc(x):
        x = max(0.0, float(x)); return f"00:{int(x):02d}.{int(round((x % 1) * 1000)):03d}"

    # ===== 段内多 shot（V8 写法）：一段一条提示词、段内多个 [Shot k] =====
    # s['_shots'] 由 shot_merge.merge_shots 保存的段内原始镜快照；老项目无此字段时退化为单 shot。
    _shots = s.get('_shots') or [s]
    _multi = len(_shots) > 1
    _frames, _sec, _tc0, _, _audio_sec, _margin, _repro_sec = _guide_cfg()

    def _reln(sh, refs_here):
        r = str(sh.get('frame') or '')
        m = re.match(r'^([^，]+)，', r)
        if m and any(k in m.group(1) for k in getattr(D, 'FRAMING', {})):
            r = r[m.end():]
        a = str(sh.get('action') or '')
        for n in sorted(refs_here, key=lambda x: -len(D.ASSETS[x]['name'])):
            nm = D.ASSETS[n]['name']
            r = r.replace(nm, f"<Subject {n}>（{nm}）")
            a = a.replace(nm, f"<Subject {n}>（{nm}）")
        if _multi:
            for _w in ('全程固定机位、', '全程固定机位，', '一镜到底、', '一镜到底',
                       '固定机位一镜到底；', '固定机位一镜到底'):
                r = r.replace(_w, '')
            a = a.replace('一镜到底、', '')
        return r, a

    def _speech_of(sh, roles_here):
        line = sh.get('line') or ''
        spk = sh.get('speaker')
        if spk == 0:
            return (f"画外旁白以{D.VOICE[0]}说：<d>[Chinese] {line}</d> 旁白不出镜、不做口型；"
                    + (f"画面中的{'、'.join(f'<Subject {c}>（{D.ASSETS[c]['name']}）' for c in roles_here)}保持闭口、不做口型动作，仅有环境反应。"
                       if roles_here else "画面中无人物开口，不做口型动作。"))
        if spk:
            t = (f"<Subject {spk}>（S{spk}）以{D.VOICE[spk]}说：<d>[Chinese] {line}</d>"
                 f" 说话人锁定：<Subject {spk}>（{D.ASSETS[spk]['name']}）开口，嘴唇随台词逐字开合、"
                 f"严格对口型（lip-sync），声画同步。")
            if len(roles_here) >= 2:
                others = "、".join(f"<Subject {c}>（{D.ASSETS[c]['name']}）" for c in roles_here if c != spk)
                t += f"画面中的{others}保持闭口、不做口型动作，仅有倾听与表情反应。"
            return t
        if line:
            look = free_speaker('LOOK', '画面中的发声体')
            name = free_speaker('NAME', '画外发声者')
            voice = free_speaker('VOICE', '自然声线')
            mouth = free_speaker('MOUTH', '口部')
            t = (f"画面中{look}开口，{mouth}随台词逐字开合、严格对口型（lip-sync），声画同步；"
                 f"{name}以{voice}说：<d>[Chinese] {line}</d>")
            if roles_here:
                others = "、".join(f"<Subject {c}>（{D.ASSETS[c]['name']}）" for c in roles_here)
                t += f"画面中的{others}保持闭口、不做口型动作，仅有倾听与表情反应。"
            return t
        return "口型锁定：画面中人物保持闭口，不做说话或口型动作。"

    def _shot_block(sh, k, start_sec, first):
        refs_here = sh.get('_refs') or (ref_assets_of(sh) if hasattr(sh, 'get') else refs)
        roles_here = [c for c in (sh.get('chars') or []) if D.ASSETS.get(c, {}).get('type') == '角色']
        r, a = _reln(sh, refs)
        lead = (f"<Subject {roles_here[0]}>（{D.ASSETS[roles_here[0]]['name']}）" if roles_here
                else f"<Subject {sh['scene']}>（{scene_of(sh)}）")
        if r.startswith(lead):
            r = r[len(lead):].lstrip('，'); gap = ''
        else:
            gap = ' '
        _dur = sh.get('dur') or s['dur']
        _se, _ex, _ey, _mi = (sh.get('emotion'), sh.get('expression'), sh.get('eyes'), sh.get('micro'))
        if (shot_style_type(sh) == 'silent' and not (sh.get('chars') or [])
                and '无视线' in str(_ey or '')):
            perf = (f"景物运动：情绪基调为{_se}，画面只有景物在运动、情绪由光线与物件承载；"
                    f"{_dur} 秒内{_mi}，运动连续不跳变、画面保持干净无人物入画。")
        else:
            perf = (f"表演：情绪为{_se}，表情{_ex}，眼神{_ey}；{_dur} 秒内{_mi}，"
                    f"情绪连续不跳变、不呆滞，眼神始终有焦点。")
        cam = sh.get('camera') or s['camera']
        fixed = "固定机位、固定景别、画面稳定；" if same_scene else ""
        core = (f"{cam}，{fixed}画面主体 {lead}{gap}{r}。{a}。{perf}")
        if k == 1:
            if shot_guide(s):
                head = guide_head(s) if _first_frame_mode() else (
                    guide_head(s) + f"[Shot 1] From {_tc0}, without a cut, ")
            else:
                head = "[Shot 1] 于 00:00.000 起："
        else:
            head = f"[Shot {k}] 于 {_tc(start_sec)}, without a cut, 画面切至："
        block = head + core
        if first:
            _idx = next((i for i, x in enumerate(D.SHOTS) if x is s), s.get('no', 1) - 1)
            block += " " + FD.film_text(FD.direction(s, _idx, D.SHOTS, D, shot_style_type(s)))
        block += " " + _speech_of(sh, roles_here)
        return block

    if _multi:
        _acc = 0.0
        _blocks = []
        for k, sh in enumerate(_shots, 1):
            _blocks.append(_shot_block(sh, k, _acc, k == 1))
            _acc += float(sh.get('dur') or s['dur'])
        shot = "\n".join(_blocks)
        for n in refs:
            if f"<Subject {n}>" not in shot:
                lead_in = ('背景是' if D.ASSETS[n]['type'] == '场景'
                           else '前景可见' if D.ASSETS[n]['type'] == '道具' else '画面中可见')
                shot += f" {lead_in}<Subject {n}>（{D.ASSETS[n]['name']}）。"
        shot += guide_tail(s)
        detailed = style_line(s) + "\n" + shot
    else:
        # 单 shot：完全走原有逻辑，保持既有全绿状态
        rel, act = s['frame'], s['action']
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
            rel = rel[len(lead):].lstrip('，'); gap = ''
        else:
            gap = ' '
        longtake = "一镜到底、全程单一连续镜头、不切镜不剪辑；" if s['dur'] >= 8 else ""
        fixed = "固定机位、固定景别、画面稳定；" if same_scene else ""
        if (shot_style_type(s) == 'silent' and not (s.get('chars') or [])
                and '无视线' in str(s.get('eyes') or '')):
            perf_line = (f"景物运动：情绪基调为{e}，画面只有景物在运动、情绪由光线与物件承载；"
                         f"{s['dur']} 秒内{micro}，运动连续不跳变、画面保持干净无人物入画。")
        else:
            perf_line = (f"表演：情绪为{e}，表情{ex}，眼神{ey}；{s['dur']} 秒内{micro}，"
                         f"情绪连续不跳变、不呆滞，眼神始终有焦点。")
        core = (f"{cam}，{fixed}{longtake}画面主体 {lead}{gap}{rel}。{act_label}：{act}。"
                f"{perf_line}")
        if shot_guide(s):
            shot = guide_head(s) + core if _first_frame_mode() else (
                guide_head(s) + f"From {_tc0}, without a cut, " + core)
        else:
            shot = "[Shot 1] " + core
        _idx = next((i for i, x in enumerate(D.SHOTS) if x is s), s.get('no', 1) - 1)
        shot += FD.film_text(FD.direction(s, _idx, D.SHOTS, D, shot_style_type(s)))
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
            look = free_speaker('LOOK', '画面中的发声体')
            name = free_speaker('NAME', '画外发声者')
            voice = free_speaker('VOICE', '自然声线')
            mouth = free_speaker('MOUTH', '口部')
            speech = (f"画面中{look}开口，{mouth}随台词逐字开合、严格对口型（lip-sync），声画同步；"
                      f"{name}以{voice}说：<d>[Chinese] {s['line']}</d>")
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
        detailed = style_line(s) + "\n" + shot + " " + speech + timebox(s, roles) + guide_tail(s)


    sound = D.SCENE_SOUND.get(s['scene'], "环境底噪")
    for pid in s['props']:
        if pid in getattr(D, 'PROP_SOUND', {}):
            sound += "、" + D.PROP_SOUND[pid]
    if shot_guide(s) and _first_frame_mode():
        sound = (f"{sound}；"
                 f"本段末 {sec} 秒只余环境底噪平稳延续，供下一段取本段尾帧作首帧锚定时衔接。")
    elif shot_guide(s):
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
         f"> 共 {len(D.SHOTS)} 条，每镜一条、每镜时长取该镜 dur（整数秒 4–10s，按剧情需求）；占位符用**全片统一的资产图全局号**（<Subject 11>/<Picture 11> 就是图11），不再每镜从 1 重排。导演台公共参数池挂 21 张资产图，每镜执行时自动只取该镜引用的 <=9 张并压缩成 H3 位置编号。", "",
         f"> **参考音频同样全局编号**：`<audio N>` 的 N=音色资产号+1（旁白=1、角色1=2…，与 <Audio N> 对齐），全片一致、不再按定义行顺序重排；导演台公共参数池挂全部音频槽，每镜执行时只取该镜引用的 <=3 段压缩成 <Audio 1..j>。", "",
         "> 六段式与看板「③ 投喂提示词原文」一致：subject_definitions / summary / "
         "retention_analysis / detailed_description / overall_soundscape / non_diegetic_music；"
         "定义行 `<Subject N>=名：描述（来自 <Picture N>）`，N=**资产图全局号**（图1..图21，跨镜一致）；角色附音色与参考音频；参考音频按 H3 无映射模式写 `<audio N>`（**N=音色资产号+1 全局号**，跨镜一致），只在 subject_definitions 声明（无资产图的发声体单独补行），正文靠说话人 ID (SN) 绑定音色、不再写音频占位符；正文 `<Subject N>（SN）` 与全局资产号 N 对齐，"
         "台词逐字保留于 <d> 块。", "",
         f"> **开场钩子模式**：`HOOK_MODE={hook_mode()}`（{HOOK_LABEL[hook_mode()]}）；"
         + ("旁白镜用 `VOICE[0]` 出声不出镜。" if hook_mode() == 'narration'
            else "全片无画外旁白、无音频0_旁白.wav，开场钩子由剧中人物/动作或正片承担。"), "",
         "> **参考音频**（见 `04_音色参考提示词.md`）仅作为声音参考：只取音色/语气，不照抄词句与节奏、不驱动口型；"
         "台词与逐字口型以 `<d>` 块为准。", ""]
    frames, sec, tc, fps, audio_sec, margin, repro_sec = _guide_cfg()
    if any(shot_guide(s) for s in D.SHOTS):
        _gc = sum(1 for s in D.SHOTS if shot_guide(s))
        _mode_desc = ("1 帧首帧锚定：下一段取上一段最后一帧作首帧图（keyframe pin），首帧即本段画面起点、即刻念本段台词，"
                      "无静止复现区、无 From 切点" if _first_frame_mode()
                      else f"{frames} 帧 motion context（复现区 {repro_sec}s），新画面从 `From {tc}, without a cut` 起")
        L += [f"> **段间引导（同人物同场景默认开，{_gc} 镜）**：`GUIDE_FRAMES={frames}`（合法档位 1/5/22/39/56，裁切 {frames/fps:.3f}s）。"
              f"同人物+同场景连续镜开引导保证无缝；换人/换场/首镜关引导防串画面。"
              f"音频 pin 仍须在导演台源码 `executor_core.py` 用 `PIN_CONTINUITY_AUDIO=False` 关闭"
              + ("（首帧锚定模式插件强制关音频）" if _first_frame_mode() else "") + "；"
              f"非台词区（summary/引导头/段尾/soundscape）零说话语义词，说话语义只在 `<d>` 那一句；"
              f"引导镜台词加显式时间窗「说完点 = 总时长 − 段尾定格 {sec}s」，使上段结尾闭口、防下段取到说话画面自编台词。"
              f"{_mode_desc}。分镜 4–10s 按剧情需求。", ""]
    else:
        L += ["> **段间引导全局关闭（用户裁定 2026-11-30，v1.6.13）**："
              "尾帧/首帧叠加与声音错乱仍会发生，故 `GUIDE_FRAMES=0`、导演包 `continuityEnabled=false`、"
              "所有段 `continuityFromPrev=false`；H3 不写复现区/时间窗/段尾定格，每镜独立生成。"
              "衔接靠固定机位保证：同场景固定机位禁推拉，换场按剧情需要才用推拉（≤15%）；"
              "分镜 4–10s 按剧情需求（同场景连续镜合并成长镜）。", ""]
    if style_name():
        slug = style_name()
        ov = getattr(D, 'STYLE_OVERRIDE', {}) or {}
        L += [f"> **导演风格覆盖层**：`DIRECTOR_STYLE={slug}`（见 `references/director-styles.md`）。"
              "风格名不进正文，参数按镜型（action 武打 / emotion 情绪顶点 / dialogue 文戏 / silent 空镜）"
              "分别转译进对应镜的 `detailed_description`；无打戏的剧本不会写入快切连打、武戏节奏等动作档参数。"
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
