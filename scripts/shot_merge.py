# -*- coding: utf-8 -*-
"""严格合并 + 同场景运镜规则（用户裁定 2026-11-30，v1.6.13）。

两条硬规则：
1. 不换场景不换人就不拆镜：相邻镜同集、同场景、同人物集合、同说话人，
   且合并后 ≤10s、台词合计 ≤40 字 → 必须合并成一镜（H3 一段）。
   （用户裁定 2026-11-30 晚：官方虽支持 15s，但实测 >10s 段尾会崩，故时长硬上限 10s；
   单镜口型舒适上限仍 26 字，合并镜放宽到 40 字以落地「一镜到底」。）
   说话人不同绝不合并，避免一段里两个声音绑定导致声音错乱。
2. 同一场景和剧情下不要推拉镜头：同场景相邻镜用固定机位/固定景别。
   换场首镜按剧情需要才可用推拉，全片推拉仍 ≤15%。

本模块不依赖任何项目数据，供 data.py / validate.py 共用。
"""
import re

MAX_MERGE_DUR = 10          # 硬上限：用户实测 >10s 段尾会崩，官方 15s 不用
MAX_LINE_CHARS = 40         # 合并镜台词上限（单镜口型上限仍 26，见 validate）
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


def can_merge(a, b, max_dur=MAX_MERGE_DUR, max_chars=MAX_LINE_CHARS):
    """严格合并门：同集/同场景/同人物集合/同说话人 + 时长与台词上限。"""
    if a.get('ep') != b.get('ep'):
        return False
    if a.get('scene') != b.get('scene'):
        return False
    if set(a.get('chars') or []) != set(b.get('chars') or []):
        return False
    if a.get('speaker') != b.get('speaker'):
        return False
    if (a.get('dur') or 0) + (b.get('dur') or 0) > max_dur:
        return False
    if line_chars((a.get('line') or '') + (b.get('line') or '')) > max_chars:
        return False
    return True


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
        s = dict(raw)
        old_no = s.get('no')
        if out and can_merge(out[-1], s, max_dur, max_chars):
            p = out[-1]
            p['frame'] = _join(p.get('frame', ''), _strip_frame_lead(s.get('frame', '')), '；')
            p['action'] = _join(p.get('action', ''), s.get('action', ''), '；')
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
