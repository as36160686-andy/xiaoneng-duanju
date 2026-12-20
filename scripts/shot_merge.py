# -*- coding: utf-8 -*-
"""按剧情合并 + 同场景运镜规则（用户裁定 2026-12-20，v1.6.60）。

两条硬规则：
1. 尽可能把连续分镜写在一段里（用户裁定 2026-12-20）：相邻镜同集、同场景，
   且合并后 ≤15s、段内台词合计 ≤60 字 → 必须合并成一段（H3 一段）。
   时长不再卡 5s / 10s 硬上限，按分镜内容动态分配，每段 4–15s。
   段内允许多 shot、多说话人：每个 shot 用 (SN) 独立绑定说话人、台词各归各的
   <d>（v1.6.28 段内多 shot 机制），不再因换人强制拆段；只有换场/换集才拆段。
   （旧规则「同人物集合+同说话人才能合并、>10s 段尾会崩」已于 v1.6.60 废弃：
   实测 15s 段尾稳定，多说话人由 shot 级说话人 ID 隔离，不会声音错乱。）
2. 同一场景和剧情下不要推拉镜头：同场景相邻镜用固定机位/固定景别。
   换场首镜按剧情需要才可用推拉，全片推拉仍 ≤15%。

本模块不依赖任何项目数据，供 data.py / validate.py 共用。
"""
import re

MAX_MERGE_DUR = 15          # 按剧情动态 4–15s：同集/同场景连续镜尽量合并、合计≤15s（用户裁定 2026-12-20）
MAX_LINE_CHARS = 60         # 合并段台词上限（15s 段容纳多 shot 多说话人，放宽到 60 字）
FRAMING_WORDS = ('特写', '中远景', '远景', '中景', '中近景', '近景')

# 镜头位移词 → 同场景里的固定机位替代表达（按长词优先顺序替换）
PUSH_PATTERNS = (
    ('拉出纵深', '纵深构图'),
    ('急推+120fps升格', '固定机位+120fps升格'),
    ('缓慢微推', '固定机位'),
    ('缓慢微拉', '固定机位'),
    ('急拉后退', '固定机位'),
    ('跟拉后退', '固定机位'),
    ('推近', '固定机位'),
    ('拉远', '固定机位'),
    ('微推', '固定机位'),
    ('微拉', '固定机位'),
    ('急推', '固定机位'),
    ('急拉', '固定机位'),
    ('推镜', '固定机位'),
    ('拉镜', '固定机位'),
    ('zoom', '固定机位'),
    ('dolly', '固定机位'),
)
_PUSH_TOKENS = tuple(k for k, _ in PUSH_PATTERNS)


def line_chars(line):
    """台词字数：不计引号（与时长账口径一致）。"""
    return len((line or '').replace('「', '').replace('」', ''))


def is_push_camera(cam):
    """镜头是否含推/拉/zoom/dolly 位移。"""
    s = str(cam or '').lower()
    return any(k in s for k in _PUSH_TOKENS)


def strip_push(cam):
    """同场景镜把推拉改成固定机位；非推拉原样返回。"""
    s = str(cam or '')
    if not is_push_camera(s):
        return s
    for k, v in PUSH_PATTERNS:
        s = s.replace(k, v)
    s = s.replace('固定机位、固定机位', '固定机位')
    s = re.sub(r'(固定机位[、，]){2,}', '固定机位、', s)
    return s


def same_scene_chars(a, b):
    """相邻同场景同人物集合判定（v1.6.29 穿插门用；不看说话人/时长）。"""
    return (a.get('scene') == b.get('scene')
            and set(a.get('chars') or []) == set(b.get('chars') or []))


def can_merge(a, b, max_dur=MAX_MERGE_DUR, max_chars=MAX_LINE_CHARS):
    """按剧情合并门（v1.6.60）：同集/同场景连续镜尽量合并，段内多 shot 各带独立说话人/台词。

    时长上限 15s、段内台词合计 ≤60 字。同场景不同人物/说话人通过多 shot
    段承载（每 shot 用 (SN) 独立绑定说话人、台词各归各的 <d>），不再因
    换人而强制拆段；只有换场/换集才拆段。
    """
    if a.get('ep') != b.get('ep'):
        return False
    if a.get('scene') != b.get('scene'):
        return False
    if (a.get('dur') or 0) + (b.get('dur') or 0) > max_dur:
        return False
    if line_chars((a.get('line') or '') + (b.get('line') or '')) > max_chars:
        return False
    return True


def adjacent_unmerged_pairs(shots, max_dur=MAX_MERGE_DUR, max_chars=MAX_LINE_CHARS):
    """返回「相邻同集同场景同人物、但合并不掉」的段对列表（v1.6.29 穿插门）。

    这类段对必须靠创作阶段的穿插（换人/换场）消除硬切；若因台词逻辑强绑定
    确实不能穿插，须在 data.py 的 INTERLEAVE_EXEMPT 登记豁免理由。
    合并门已覆盖的段对不在这里（它们走严格合并）。
    """
    out = []
    for a, b in zip(shots, shots[1:]):
        if a.get('ep') != b.get('ep'):
            continue
        if not same_scene_chars(a, b):
            continue
        if can_merge(a, b, max_dur, max_chars):
            continue
        out.append((a, b))
    return out


def apply_interleave(shots, moves):
    """创作源头穿插重排（v1.6.29）：按原始镜号把镜移到另一镜之后，拆散相邻同人同场景段。

    只重排列表顺序，不改每镜的 no / _orig_no，故 PERF / DUR_BY_NO / LOOK_PHASE /
    rewrite_data 全部按原镜号绑定不受影响。须在 merge_shots 之前调用。

    moves 格式：`[(被移动镜号, 插入其后的镜号), ...]`，按顺序执行。
    例：`[(8, 5)]` 把原始镜 8 移到原始镜 5 之后 → 4,5,8,6,7,9（角色甲→角色乙→角色甲→角色乙）。
    """
    if not moves:
        return shots
    out = list(shots)
    by_no = {s.get('no'): s for s in out}
    for src, dst in moves:
        if src not in by_no or dst not in by_no:
            raise ValueError(f'INTERLEAVE_MOVES 镜号不存在: ({src},{dst})')
        node = by_no[src]
        out.remove(node)
        out.insert(out.index(by_no[dst]) + 1, node)
    return out


def _strip_frame_lead(t):
    """去掉分镜画面开头的景别词，避免合并后正文出现两次景别。"""
    m = re.match(r'^([^，]+)，', t or '')
    if m and any(w in m.group(1) for w in FRAMING_WORDS):
        return t[m.end():]
    return t


def _join(a, b, sep='；'):
    x, y = (a or '').rstrip('。；，'), (b or '').lstrip('，').rstrip('。；，')
    return x + sep + y if x and y else (x or y)


def merge_shots(shots, max_dur=MAX_MERGE_DUR, max_chars=MAX_LINE_CHARS):
    """按严格门合并相邻镜，返回 (新镜表, 原镜号→新镜号映射)。

    合并后重排 no / code；frame 保留首镜景别并接上后续画面，action 逐段串联，
    line 逐字拼接（不改写原剧本台词），props 去重合并，merged_from 留溯源。
    """
    out = []
    for raw in shots:
        # 段内 shot 快照：保留每个原始镜的独立字段，供 H3 一段多 [Shot k] 与分镜脚本 shot 列表用。
        # 快照在合并前取，含原始镜号/集/场景/人物/道具/画面/动作/台词/说话人/时长/表演。
        _snap = dict(raw)
        _snap['_shot_no'] = raw.get('no')
        s = dict(raw)
        old_no = s.get('no')
        if out and can_merge(out[-1], s, max_dur, max_chars):
            p = out[-1]
            p.setdefault('_shots', []).append(_snap)
            if not p.get('_rewrite_full'):
                # 默认：画面/动作逐段拼接（机械合并）
                p['frame'] = _join(p.get('frame', ''), _strip_frame_lead(s.get('frame', '')), '；')
                p['action'] = _join(p.get('action', ''), s.get('action', ''), '；')
            # 已重写的长镜首镜：frame/action 保持重写后的完整戏剧单元，不拼第二镜；
            # 但台词必须逐字拼接、道具去重、时长相加（合并的叙事信息不丢）。
            p['line'] = (p.get('line') or '') + (s.get('line') or '')
            p['props'] = list(dict.fromkeys((p.get('props') or []) + (s.get('props') or [])))
            p['dur'] = (p.get('dur') or 0) + (s.get('dur') or 0)
            p['tag'] = p.get('tag') or s.get('tag') or ''
            p['merged_from'] = p.get('merged_from', [p.get('code')]) + [s.get('code')]
            p['merged'] = True
            p['_orig_nos'].append(old_no)
        else:
            s['merged'] = False
            s['merged_from'] = [s.get('code')]
            s['_orig_nos'] = [old_no]
            s['_orig_no'] = old_no          # 合并组首镜原号，供 PERF/LOOK_PHASE 取源
            s['_shots'] = [_snap]           # 单镜段：段内只有一个 shot
            out.append(s)
    orig_to_new = {}
    for i, s in enumerate(out, 1):
        s['no'] = i
        s['code'] = f"E{s['ep']}-S{i:02d}"
        s['chars_line'] = line_chars(s.get('line'))
        for old_no in s.pop('_orig_nos'):
            if old_no:
                orig_to_new[old_no] = i
    return out, orig_to_new
