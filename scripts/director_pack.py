# -*- coding: utf-8 -*-
"""MiniMax H3 导演包生成（与 ComfyUI_MiniMaxH3_Director/director/pack.py 对齐）。

输出 *.mmxpack.zip：
  pack.json / shared_params/shared_params.json / timeline.json
  asset_groups/NN/group.json：每镜提示词、时长、帧数、图片/音频槽、空素材位

素材位只写 index、不写文件名：导入导演台后每镜 Picture/Audio 槽为空，
用户按该镜提示词顺序逐镜上传资产图与音频，不再逐镜新建/粘贴/设时长。
build_board.py 会把本 zip 内嵌为 base64，看板头部「导出导演包」一键下载。
"""
import io
import json
import math
import re
import zipfile

FORMAT = 'minimax-h3-director-pack'
VERSION = 1
TASK_KEY = 'r2v'
TASK_LABEL = 'r2v — 参考主体生视频(Reference to Video)'

# 与导演台 minimax_gen_timeline.js 的 ResolutionSelector 一致：label / 宽比 / 高比
ASPECTS = [
    ('1:1 (方形)', 1, 1),
    ('2:3 (竖版照片)', 2, 3),
    ('3:2 (横版照片)', 3, 2),
    ('3:4 (竖版标准)', 3, 4),
    ('4:3 (标准)', 4, 3),
    ('9:16 (竖屏)', 9, 16),
    ('16:9 (宽屏)', 16, 9),
    ('21:9 (超宽)', 21, 9),
]
# MiniMax H3 官方参考图分辨率表（16:9，multiple=32）全 14 档，逐档开放给看板选择
MP_OPTIONS = [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.98, 1.0, 1.2, 1.5, 1.8, 2.0]
OFFICIAL_16_9_MP_OUTPUTS = (
    (0.2, 608, 352), (0.3, 736, 416), (0.4, 864, 480), (0.5, 960, 544),
    (0.6, 1056, 608), (0.7, 1152, 640), (0.8, 1216, 672), (0.9, 1280, 736),
    (0.98, 1344, 768), (1.0, 1376, 768), (1.2, 1504, 832), (1.5, 1664, 928),
    (1.8, 1824, 1024), (2.0, 1920, 1088),
)
DEFAULT_ASPECT = '16:9 (宽屏)'
DEFAULT_MP = 0.4
CANVAS_MULTIPLE = 32
MINIMAX_CANVAS_MULTIPLE = 32


def _js_round(x):
    """JS Math.round（half-up），与导演台 resolutionFromSelector 逐位对齐。"""
    return math.floor(x + 0.5)


def resolution_from_selector(aspect=DEFAULT_ASPECT, megapixels=DEFAULT_MP, multiple=CANVAS_MULTIPLE):
    """导演台 resolutionFromSelector：aspect + megapixels + 32 倍数 → width/height。"""
    row = next((r for r in ASPECTS if r[0] == aspect), None)
    if row is None:
        raise ValueError(f'未知画面比例：{aspect}')
    _, wr, hr = row
    mp = float(megapixels)
    if not (0.1 <= mp <= 16):
        raise ValueError(f'百万像素越界（0.1–16）：{mp}')
    mult = max(8, int(multiple))
    scale = math.sqrt(mp * 1024 * 1024 / (wr * hr))
    return {
        'width': _js_round(wr * scale / mult) * mult,
        'height': _js_round(hr * scale / mult) * mult,
        'aspectRatio': row[0], 'megapixels': mp, 'multiple': mult, 'mode': 'fixed',
    }


def duration_to_frames(sec, fps=24):
    """导演台 durationToMiniMaxFrames：max(5, round(sec*fps)) 上吸附到 17k+5。"""
    n = max(5, int(round(float(sec) * fps)))
    return n + ((5 - (n % 17)) % 17)


def _slots_from_prompt(prompt):
    """从 H3 提示词反推图片槽/音频槽数（占位符已按段内顺序 1..N 重编号）。"""
    defs = prompt.split('subject_definitions:')[1].split('summary:')[0]
    pics = len(re.findall(r'<Subject \d+>=', defs))
    auds = [int(x) for x in re.findall(r'<audio (\d+)>', defs)]
    if auds != list(range(1, len(auds) + 1)):
        raise ValueError(f'音频槽非 1..k 连续：{auds}')
    if len(auds) > 3:
        raise ValueError(f'单镜参考音频 >3：{auds}')
    return pics, len(auds)


def build_pack_files(shots, fps=24, width=None, height=None, guide_frames=5,
                     aspect=DEFAULT_ASPECT, megapixels=DEFAULT_MP):
    """生成导演包各文件内容（JSON 文本）；返回 (files dict, timeline dict, res dict)。

    看板内嵌本 files 的 base64，导出时按用户选的比例/MP 重建 pack.json 与
    timeline.json 的 output 段；磁盘 zip 仍由 build_pack 生成，内容与之一致。
    """
    # 全局引导是否有效取决于「是否真的有段引用上段」；只有档位没有开启镜时仍算关闭
    guide_on = bool(guide_frames) and any(bool(sh.get('guide')) for sh in shots)
    res = resolution_from_selector(aspect, megapixels)
    if width is not None:
        res['width'] = int(width)
    if height is not None:
        res['height'] = int(height)
    segments, groups = [], []
    cursor = 0
    for i, sh in enumerate(shots, 1):
        prompt = sh['prompt']
        pics, auds = _slots_from_prompt(prompt)
        frames = duration_to_frames(sh['dur'], fps)
        seg = {
            'id': sh['code'], 'start': cursor, 'length': frames, 'frameCount': frames,
            'durationSec': int(sh['dur']), 'prompt': prompt, 'negativePrompt': '',
            'taskType': TASK_LABEL,
            'refs': [{'index': k} for k in range(pics)],
            'refAudios': [{'index': k} for k in range(auds)],
            # 段级「引用上段」：全局引导关闭时一律 false；重开时按 D.shot_guide 判定
            'refVideos': [], 'continuityFromPrev': bool(sh.get('guide', False)), 'refImageSize': 'match',
            'loras': [], 'genImage': {'imageFile': ''}, 'imageFile': '',
            'startImage': None, 'endImage': None,
        }
        segments.append(seg)
        groups.append((i, seg))
        cursor += frames

    output = {
        'mode': 'fixed', 'width': res['width'], 'height': res['height'],
        'aspectRatio': aspect, 'megapixels': float(megapixels), 'multiple': CANVAS_MULTIPLE,
        'exportMode': 'all', 'audioMode': 'generate', 'refImageSize': 'match',
        # 全局默认关闭段间引导：GUIDE_FRAMES=0 时导演台不会 pin 任何上一帧/上一段音频
        'continuityEnabled': guide_on,
        'continuityOverlapFrames': int(guide_frames) if guide_on else 0,
        'continuityMode': 'guide', 'continuityRedraw': 0.10, 'continuityKeepTail': True,
        'frameRate': fps,
    }
    global_block = {
        'taskType': TASK_LABEL, 'prompt': '', 'commonEnabled': False,
        'commonCollapsed': False, 'refs': [], 'refAudios': [], 'refVideos': [],
        'referenceVideo': {}, 'continuousReference': False,
        'genImage': {'imageFile': ''},
    }
    timeline = {
        'version': 5, 'timelineMode': 'prompt_batch', 'editMode': 'segment',
        'frameRate': fps, 'totalFrames': cursor, 'global': global_block,
        'output': output, 'segments': segments,
        'video': {'fileName': '', 'videoFile': '', 'subfolder': '', 'type': 'input',
                  'frames': [], 'frameMap': []},
        'videoClips': [], 'runSelectEnabled': False, 'runSelection': [],
    }
    pack_meta = {
        'format': FORMAT, 'formatVersion': VERSION, 'taskType': TASK_KEY,
        'widgets': {'task_type': TASK_LABEL}, 'output': output,
    }
    shared = {'commonEnabled': False, 'commonCollapsed': False, 'prompt': '',
              'refs': [], 'refAudios': [], 'refVideos': []}
    files = {
        'pack.json': pack_meta,
        'shared_params/shared_params.json': shared,
        'timeline.json': timeline,
    }
    files = {k: json.dumps(v, ensure_ascii=False, indent=2) + '\n' for k, v in files.items()}
    for idx, seg in groups:
        files[f'asset_groups/{idx:02d}/group.json'] = json.dumps({
            'id': seg['id'], 'prompt': seg['prompt'], 'negativePrompt': '',
            'durationSec': seg['durationSec'], 'frameCount': seg['frameCount'],
            'length': seg['length'], 'start': seg['start'], 'taskType': TASK_LABEL,
            'refs': seg['refs'], 'refAudios': seg['refAudios'], 'refVideos': [],
            'continuityFromPrev': bool(seg['continuityFromPrev']), 'refImageSize': 'match', 'loras': [],
            'genImage': {'imageFile': ''}, 'imageFile': '',
            'startImage': None, 'endImage': None,
        }, ensure_ascii=False, indent=2) + '\n'
    return files, timeline, res


def build_pack(shots, fps=24, width=None, height=None, guide_frames=5,
               aspect=DEFAULT_ASPECT, megapixels=DEFAULT_MP):
    """shots: [{code, dur, prompt}]；返回 (zip bytes, timeline dict)。"""
    files, timeline, _res = build_pack_files(
        shots, fps=fps, width=width, height=height, guide_frames=guide_frames,
        aspect=aspect, megapixels=megapixels)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        for name, text in files.items():
            # 固定时间戳 → 每次构建字节一致（看板内嵌包与磁盘包可逐字节对账）
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, text)
    return buf.getvalue(), timeline


if __name__ == '__main__':
    import os
    import data as D
    from build import h3_prompt
    shots = [{'code': s['code'], 'dur': s['dur'], 'prompt': h3_prompt(s),
              'guide': D.shot_guide(s)} for s in D.SHOTS]
    data, tl = build_pack(shots, guide_frames=getattr(D, 'GUIDE_FRAMES', 5))
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       f'{D.TITLE}_导演包.mmxpack.zip')
    with open(out, 'wb') as f:
        f.write(data)
    print(out, len(data), 'bytes', len(tl['segments']), 'segments', tl['totalFrames'], 'frames')
