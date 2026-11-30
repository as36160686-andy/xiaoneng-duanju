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
import re
import zipfile

FORMAT = 'minimax-h3-director-pack'
VERSION = 1
TASK_KEY = 'r2v'
TASK_LABEL = 'r2v — 参考主体生视频(Reference to Video)'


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


def build_pack(shots, fps=24, width=864, height=480, guide_frames=5):
    """shots: [{code, dur, prompt}]；返回 (zip bytes, timeline dict)。"""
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
            # 段级「引用上段」：同场景连续镜才开，换场/切镜关闭（D.shot_guide 场景门）
            'refVideos': [], 'continuityFromPrev': bool(sh.get('guide', False)), 'refImageSize': 'match',
            'loras': [], 'genImage': {'imageFile': ''}, 'imageFile': '',
            'startImage': None, 'endImage': None,
        }
        segments.append(seg)
        groups.append((i, seg))
        cursor += frames

    output = {
        'mode': 'fixed', 'width': width, 'height': height, 'exportMode': 'all',
        'audioMode': 'generate', 'refImageSize': 'match',
        'continuityEnabled': True,
        'continuityOverlapFrames': guide_frames,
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
    for idx, seg in groups:
        files[f'asset_groups/{idx:02d}/group.json'] = {
            'id': seg['id'], 'prompt': seg['prompt'], 'negativePrompt': '',
            'durationSec': seg['durationSec'], 'frameCount': seg['frameCount'],
            'length': seg['length'], 'start': seg['start'], 'taskType': TASK_LABEL,
            'refs': seg['refs'], 'refAudios': seg['refAudios'], 'refVideos': [],
            'continuityFromPrev': bool(seg['continuityFromPrev']), 'refImageSize': 'match', 'loras': [],
            'genImage': {'imageFile': ''}, 'imageFile': '',
            'startImage': None, 'endImage': None,
        }

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in files.items():
            # 固定时间戳 → 每次构建字节一致（看板内嵌包与磁盘包可逐字节对账）
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, json.dumps(data, ensure_ascii=False, indent=2) + '\n')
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
