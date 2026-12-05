# -*- coding: utf-8 -*-
"""Qwen Image 2.1 文生图规范（observer 视角）资产提示词组装器 — 通用、数据驱动。

项目 data.py 提供三组数据字典，本模块按规范拼成 observer 陈述句：
  OBS_CHAR[n] = dict(age=生命阶段, identity=身份, face=面部, outfit=服装(带材质),
                     accessory=配饰, body_acc=身体标志物, side=侧面, body_side=纯身体侧面,
                     back=背面, aura=气质)
  OBS_SCENE[n] = dict(kind=场景类型, tone=色调(带修饰), spots=[方位短语×6], light=光照句, mood=整体构图句)
  OBS_PROP[n]  = dict(name=道具名, look=全貌, detail=关键细节, light=光照句)

规范要点（对齐 system_prompt_t2i）：
  - 现在时第三人称陈述、开头句命名媒介/风格/主体/背景；
  - 分区走位（角色五视图=上下两区、场景按方位、道具单张）；
  - 颜色带材质修饰、年龄用生命阶段、枚举不概括；
  - 光照独立一句、结尾一句整体构图。

角色资产图 = 用户模板 3:4 白底上下分区五视图（上下两区、上部面部二视图、
下部全身三视图、五条绝对基准）。场景=镜头视角空镜，道具=单张白底照。
五步流程无分镜图，资产图直接作 H3 Ref2VA 参考图。
"""
import re as _re
ZERO_TEXT = "画面上不应出现任何文字、水印或乱码符号。"

# 无头格剔除服装里混进的头部词（如"头戴软帽"），头部配饰只在背面有头那格。
_HEADWORD = _re.compile(r'[，、]?头戴[^，。；]*|[，、]?戴软帽[^，。；]*|[，、]?软帽[^，。；]*')
def _strip_head(text):
    return _HEADWORD.sub('', text).strip('，、 ')


def obs_char(n, d):
    """角色资产图 = 用户模板：3:4 白底、上下两区五视图。
    上部：面部特写二视图（正面 + 左侧90度，须可辨认为同一人）。
    下部：全身三视图（正面无头部、左侧90度无头部、背面有头部）。
    三张全身共用五条绝对基准。"""
    outfit = _strip_head(d['outfit'])
    body_acc = d.get('body_acc') or d.get('accessory', '')
    body_side = d.get('body_side') or d.get('side', '')
    back = d['back']
    if back.startswith('背面'):
        back = back[2:]
    # 标志性身体细节（六指/胎记/独特伤口等）在全身格里只占几十像素、出图模型画不准，
    # 故可选用 detail_crop 把下部第3格从「左侧90度全身」换成该细节的特写格（v1.6.37）。
    # 未填 detail_crop 的角色走原五视图，零影响；填了的角色保留「全身三视图」关键句以满足校验门。
    crop = d.get('detail_crop')
    if crop:
      lower = (f"下部分为全身三视图，依次展示正面无头部、背面有头部、局部特写："
               f"正面身着{outfit}，可见{body_acc}；"
               f"背面{back}；"
               f"{crop}。")
      baseline = ("「两张全身身形一致」→ 五条绝对基准：脚底线、髋线、肩线、颈部切断面对齐下巴底、身高比例；"
                  "局部特写与全身为同一人同一装束。")
    else:
      lower = (f"下部分为全身三视图，依次展示正面无头部、左侧90度无头部、背面有头部："
               f"正面身着{outfit}，可见{body_acc}；"
               f"左侧90度{body_side}；"
               f"背面{back}。")
      baseline = "「三张全身身形一致」→ 五条绝对基准：脚底线、髋线、肩线、颈部切断面对齐下巴底、身高比例。"
    return "\n".join([
      f"生成一张3:4的白底角色设定图，呈现{d['age']}{d['identity']}，气质{d['aura']}。",
      "真实电影剧照实拍质感，真实相机拍摄（非CG、非渲染、非AI生成感）。",
      "PBR超写实，可见清晰毛孔与皮肤纹理、细小汗毛。",
      "画面分为上下两个区域，纯白背景，画面中不要分割线、字母、编号或任何文字标注：",
      f"上部分为面部特写二个视图，依次展示正面、左侧90度：正面可见{d['face']}；"
      "左侧90度面部轮廓、五官比例与正面完全一致、可辨认为同一人。",
      lower,
      baseline,
      "使用干净、均匀的摄影棚灯光，正常色温与白平衡，人物肤色自然准确。",
      ZERO_TEXT,
    ])


def obs_scene(n, d):
    """场景图按视频镜头视角写：摄像机平视机位的无人实景空镜，有真实纵深与透视，
    不再是 45° 等轴测全景；方位词仍是观众视角的画面方位。"""
    body = "；".join([
      f"这是一张横向的写实实景场景空镜照片，电影摄像机平视机位（贴近人眼高度、真实纵深与透视），呈现{d['kind']}，色调为{d['tone']}"
    ] + d['spots'] + [
      d['light'], "空间陈设位置固定、构图稳定，整体是无人空镜，画面为摄像机视角所见的真实场景"])
    return body + "。" + ZERO_TEXT


def obs_prop(n, d):
    """道具资产图仅保留单张：一张白底写实道具照（全貌 + 关键细节），无分格。"""
    body = "；".join([
      f"这是一张横向的写实道具照片，纯白无缝背景，呈现{d['name']}：{d['look']}",
      f"细节处{d['detail']}", d['light'],
      "单张完整画面、无分格、无手无人展示"])
    return body + "。" + ZERO_TEXT


def build_all(OBS_CHAR, OBS_SCENE, OBS_PROP):
    """返回 {资产号: observer提示词}，按三组数据字典拼装。"""
    out = {}
    for n, d in OBS_CHAR.items():
        out[n] = obs_char(n, d)
    for n, d in OBS_SCENE.items():
        out[n] = obs_scene(n, d)
    for n, d in OBS_PROP.items():
        out[n] = obs_prop(n, d)
    return out
