# -*- coding: utf-8 -*-
"""通用单文件离线 HTML 工作台 — 六标签页（00 故事梗概 + 五步产物）+ 一键复制
用法：cd _构建 && python build_board.py（需同目录有 data.py 与 build.py）
"""
import io, os, json, html, base64
import data as D
from build import ROOT, h3_prompt, voice_prompt, scene_of, assets_of, props_of, ref_assets_of
from director_pack import build_pack


def esc(s):
    return html.escape(str(s), quote=True)


def card(title, meta, prompt, idx):
    return f'''<div class="card">
<div class="card-h"><div><div class="ct">{esc(title)}</div><div class="cm">{esc(meta)}</div></div>
<button class="copy" data-i="{idx}">复制</button></div>
<pre>{esc(prompt)}</pre></div>'''


def build():
    prompts = []  # (标题, 元信息, 提示词)

    # 00 故事梗概（创作初衷锚点）
    sy = D.SYNOPSIS
    syn_html = [f'<h2>一句话梗概</h2><div class="row"><span>{esc(sy["logline"])}</span></div>',
                f'<h2>创作初衷</h2><div class="row"><span>{esc(sy["intent"])}</span></div>',
                f'<h2>主题</h2><div class="row"><span>{esc(sy["theme"])}</span></div>',
                '<h2>分集结构（全剧不得偏离）</h2>']
    for name, desc in sy['structure']:
        syn_html.append(f'<div class="row"><b>{esc(name)}</b><span>{esc(desc)}</span></div>')
    syn_html.append('<h2>人物弧光</h2>')
    for name, desc in sy['arcs']:
        syn_html.append(f'<div class="row"><b>{esc(name)}</b><span>{esc(desc)}</span></div>')
    syn_html += [f'<h2>开场钩子</h2><div class="row"><span>{esc(sy["hook"])}</span></div>',
                 '<h2>改编铁律</h2>']
    for r in sy['redlines']:
        syn_html.append(f'<div class="row"><span>{esc(r)}</span></div>')
    slug = getattr(D, 'DIRECTOR_STYLE', None)
    if slug:
        syn_html.append(f'<h2>导演风格（{esc(slug)} · 名称不进正文）</h2>')
        for k, v in (getattr(D, 'STYLE_OVERRIDE', None) or {}).items():
            syn_html.append(f'<div class="row"><b>{esc(k)}</b><span>{esc(v)}</span></div>')
    synopsis_html = ''.join(syn_html)

    # 01 剧本（开场钩子独立成节）
    hooks = [x for x in D.SHOTS if x.get('tag') == '开场钩子·旁白']
    sc = ['<h2>开场钩子（画外旁白）</h2>'] if hooks else []
    for s in hooks:
        sc.append(f'<div class="row"><b>{esc(s["code"])}</b><span>{esc(s["frame"])}</span>'
                  f'<span class="line">旁白：{esc(s["line"])}</span></div>')
    for ep in D.EPISODE_TITLE:
        sc.append(f'<h2>第{ep}集 · {D.EPISODE_TITLE[ep]}</h2>')
        for s in [x for x in D.SHOTS if x['ep'] == ep and x.get('tag') != '开场钩子·旁白']:
            if s['speaker'] == 0:
                who = '画外旁白'
            else:
                who = D.ASSETS[s['speaker']]['name'] if s['speaker'] else (D.BIRD_NAME if s['line'] else '')
            line = (f'<span class="line">{esc(who)}：{esc(s["line"])}</span>' if s['line']
                    else f'<span class="tag">{esc(s["tag"])}</span>')
            sc.append(f'<div class="row"><b>{esc(s["code"])}</b><span>{esc(s["action"])}</span>{line}</div>')
    script_html = ''.join(sc)

    # 02 分镜脚本表
    rows = []
    for s in D.SHOTS:
        rows.append(f'<tr><td>{esc(s["code"])}</td><td>{esc(scene_of(s))}</td><td>{esc("、".join(assets_of(s)) or "—")}</td>'
                    f'<td>{esc(s["frame"])}</td><td>{esc(s["line"] or s["tag"])}</td></tr>')
    board_html = ('<table><thead><tr><th>镜号</th><th>场景</th><th>在场</th><th>画面（首帧）</th><th>台词/动作</th></tr></thead><tbody>'
                  + ''.join(rows) + '</tbody></table>')

    # 资产图提示词卡片（prompts[0:N]）
    asset_cards = []
    for i, (n, a) in enumerate(D.ASSETS.items()):
        asset_cards.append(card(f'图{n} · {a["name"]}', f'{a["type"]} · {a["code"]}', D.ASSET_PROMPT[n], i))
        prompts.append((f'图{n} · {a["name"]}', f'{a["type"]} · {a["code"]}', D.ASSET_PROMPT[n]))

    # 04 音色参考提示词卡片（Qwen3-TTS VoiceDesign）
    voice_cards = []
    for n, v in D.VOICE_DESC.items():
        idx = len(prompts)
        t, m = f'音频{n} · {D.VOICE_LABEL[n]}', f'{v["audio"]} · {v["node"]}'
        prompts.append((t, m, voice_prompt(n)))
        voice_cards.append(card(t, m, voice_prompt(n), idx))

    # 05 H3 视频提示词卡片（V8 Ref2VA）+ 导演包数据源
    h3_cards, pack_shots = [], []
    for s in D.SHOTS:
        idx = len(prompts)
        dur = s.get('dur', D.DUR)
        t, m = f'{s["code"]} · 05 H3 投喂原文', f'{dur}s · {scene_of(s)}'
        hp = h3_prompt(s)
        prompts.append((t, m, hp))
        h3_cards.append(card(t, m, hp, idx))
        pack_shots.append({'code': s['code'], 'dur': dur, 'prompt': hp, 'guide': D.shot_guide(s)})

    payload = json.dumps([{'t': t, 'm': m, 'p': p} for t, m, p in prompts], ensure_ascii=False)
    total = sum(p['dur'] for p in pack_shots)
    pack_bytes, _timeline = build_pack(pack_shots, guide_frames=getattr(D, 'GUIDE_FRAMES', 5))
    pack_b64 = base64.b64encode(pack_bytes).decode('ascii')

    doc = f'''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>《{D.TITLE}》短剧 · 五步管线工作台（含 00 故事梗概）</title>
<script>try{{document.documentElement.dataset.theme=localStorage.getItem('duanju-theme')||'light'}}catch(e){{document.documentElement.dataset.theme='light'}}</script>
<style>
:root{{--bg:#f5f6f8;--card:#fff;--ink:#1a1d21;--mut:#6b7280;--line:#e3e6ea;--accent:#2f6fdb;--ok:#1a8a5a;--pre:#fbfcfd;--note-bg:#fff8e6;--note-line:#f0d998;--note-ink:#6b5310;--on-ink:#fff}}
html[data-theme="dark"]{{--bg:#14171c;--card:#1e232b;--ink:#e8eaef;--mut:#9aa4b4;--line:#353d49;--accent:#77aaff;--ok:#5ad19a;--pre:#171b21;--note-bg:#2b2718;--note-line:#6c5a24;--note-ink:#e8d59a;--on-ink:#0d1117}}
html,body{{height:100%}}
*{{box-sizing:border-box}}body{{margin:0;display:flex;flex-direction:column;overflow:hidden;font:14px/1.65 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif;background:var(--bg);color:var(--ink)}}
header{{flex:0 0 auto;background:var(--card);border-bottom:1px solid var(--line);padding:18px 28px}}
h1{{margin:0;font-size:20px;font-weight:600}} .sub{{color:var(--mut);font-size:13px;margin-top:4px}}
.stats{{display:flex;gap:18px;margin-top:10px;flex-wrap:wrap}} .stat{{background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:6px 12px;font-size:12px}}
.stat b{{color:var(--accent);font-size:15px}}
nav{{flex:0 0 auto;display:flex;gap:4px;padding:10px 28px;background:var(--card);border-bottom:1px solid var(--line);flex-wrap:wrap;z-index:8}}
nav button{{border:0;background:transparent;padding:8px 14px;border-radius:8px;cursor:pointer;color:var(--mut);font-size:13px}}
nav button.on{{background:var(--accent);color:var(--on-ink)}}
main{{flex:1 1 auto;min-height:0;overflow-y:auto;overscroll-behavior:contain;padding:22px 28px;width:100%;max-width:1400px;margin:0 auto}}
.tab{{display:none}} .tab.on{{display:block}}
h2{{font-size:16px;margin:22px 0 10px;padding-left:10px;border-left:3px solid var(--accent)}}
.row{{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 14px;margin:6px 0;display:flex;gap:12px;flex-wrap:wrap;align-items:baseline}}
.row b{{color:var(--accent);font-size:12px;white-space:nowrap}} .row span{{flex:1;min-width:200px}} .line{{color:var(--ink)}} .tag{{color:var(--mut);font-style:italic}}
table{{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);font-size:12px}}
th,td{{border:1px solid var(--line);padding:8px;text-align:left;vertical-align:top}} th{{background:var(--bg);position:sticky;top:0}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;margin:12px 0;overflow:hidden}}
.card-h{{display:flex;justify-content:space-between;align-items:center;padding:12px 16px;border-bottom:1px solid var(--line)}}
.ct{{font-weight:600}} .cm{{color:var(--mut);font-size:12px}}
.copy{{border:1px solid var(--accent);color:var(--accent);background:transparent;border-radius:6px;padding:5px 14px;cursor:pointer;font-size:12px}}
.copy:hover{{background:var(--accent);color:var(--on-ink)}} .copy.done{{border-color:var(--ok);color:var(--ok)}}
.packbtn{{margin-left:auto;border:1px solid var(--accent);background:var(--accent);color:var(--on-ink);border-radius:8px;padding:6px 12px;font-size:12px;cursor:pointer}}
.packbtn:hover{{filter:brightness(1.08)}}
.theme{{margin-left:auto;border:1px solid var(--line);background:var(--bg);color:var(--ink);border-radius:8px;padding:6px 12px;font-size:12px;cursor:pointer}}
.theme:hover{{border-color:var(--accent);color:var(--accent)}}
pre{{margin:0;padding:14px 16px;white-space:pre-wrap;word-break:break-word;font:12.5px/1.7 "SFMono-Regular",Consolas,monospace;background:var(--pre);color:var(--ink)}}
.note{{background:var(--note-bg);border:1px solid var(--note-line);color:var(--note-ink);border-radius:8px;padding:12px 16px;margin:12px 0;font-size:13px}}
</style></head><body>
<header><h1>《{D.TITLE}》短剧 · 五步管线工作台</h1>
<div class="sub">{esc(D.SOURCE)}｜资产图直接参考生视频（V8 Ref2VA）｜00 故事梗概 → 剧本 → 分镜脚本 → 资产图提示词 → 音色参考提示词 → H3 视频提示词</div>
<div class="stats"><div class="stat">镜头 <b>{len(D.SHOTS)}</b></div><div class="stat">总时长 <b>{total:.0f}s</b></div>
<div class="stat">资产 <b>{len(D.ASSETS)}</b></div><div class="stat">音色 <b>{len(D.VOICE_DESC)}</b></div><div class="stat">H3 提示词 <b>{len(D.SHOTS)}</b></div>{f'<div class="stat">导演风格 <b>{esc(slug)}</b></div>' if slug else ''}<button id="packBtn" class="packbtn" type="button">导出导演包</button><button id="themeBtn" class="theme" type="button">深色模式</button></div></header>
<nav>
<button class="on" data-t="t0">00 故事梗概</button><button data-t="t1">01 剧本</button><button data-t="t2">02 分镜脚本</button>
<button data-t="t3">03 资产图提示词</button><button data-t="t4">04 音色参考提示词</button>
<button data-t="t5">05 H3 投喂原文</button>
</nav>
<main>
<div id="t0" class="tab on"><div class="note">本页是全剧创作初衷锚点：分集结构、人物弧光、改编铁律与导演风格均已锁定，后续产物不得偏离。</div>{synopsis_html}</div>
<div id="t1" class="tab">{script_html}</div>
<div id="t2" class="tab"><div class="note">每镜按数据里的 dur（整数秒 4–10s，一镜一段）。资产图直接作为参考图生成视频，不再经分镜图环节。</div>{board_html}</div>
<div id="t3" class="tab"><div class="note">Qwen Image 2.1 文生图。角色=3:4 白底上下分区五视图设定板；场景=镜头视角无人空镜；道具=单张白底写实照。</div>{''.join(asset_cards)}</div>
<div id="t4" class="tab"><div class="note">Qwen3-TTS VoiceDesign 音色描述：基础音色, 音色质感, 情感状态, 风格场景, 自定义描述.。生成的 wav 作 H3 参考音频，仅取声音、不驱动台词与口型。</div>{''.join(voice_cards)}</div>
<div id="t5" class="tab"><div class="note">MiniMax H3 V8 Ref2VA 六段式投喂原文：占位符按<b>本镜出现顺序</b>重排（&lt;Subject 1&gt;/&lt;Picture 1&gt;、2、3…，每镜重新从 1 开始），参考音频 &lt;audio N&gt; 按定义行顺序占音频槽。点头部「导出导演包」下载 .mmxpack.zip，在导演台导入后各镜提示词/时长/素材槽一次成形，之后只需逐镜上传资产图与音频。</div>{''.join(h3_cards)}</div>
</main>
<script>
const P={payload};
const PACK_B64='{pack_b64}';
function b64ToBytes(s){{const bin=atob(s);const a=new Uint8Array(bin.length);for(let i=0;i<bin.length;i++)a[i]=bin.charCodeAt(i);return a;}}
document.getElementById('packBtn').onclick=()=>{{
 const blob=new Blob([b64ToBytes(PACK_B64)],{{type:'application/zip'}});
 const url=URL.createObjectURL(blob);const a=document.createElement('a');
 a.href=url;a.download='{D.TITLE}_导演包.mmxpack.zip';
 document.body.appendChild(a);a.click();a.remove();
 setTimeout(()=>URL.revokeObjectURL(url),2000);
}};
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>{{
 document.querySelectorAll('nav button').forEach(x=>x.classList.remove('on'));
 document.querySelectorAll('.tab').forEach(x=>x.classList.remove('on'));
 b.classList.add('on'); document.getElementById(b.dataset.t).classList.add('on');
 document.querySelector('main').scrollTop=0;
}});
document.querySelectorAll('.copy').forEach(b=>b.onclick=async()=>{{
 const d=P[+b.dataset.i]; const txt=d.p;
 try{{await navigator.clipboard.writeText(txt)}}catch(e){{
  const ta=document.createElement('textarea');ta.value=txt;document.body.appendChild(ta);ta.select();document.execCommand('copy');ta.remove();
 }}
 b.textContent='已复制';b.classList.add('done');setTimeout(()=>{{b.textContent='复制';b.classList.remove('done')}},1500);
}});
const tb=document.getElementById('themeBtn');
function paintTheme(t){{
 document.documentElement.dataset.theme=t;
 tb.textContent=t==='dark'?'浅色模式':'深色模式';
 tb.setAttribute('aria-label',t==='dark'?'切换到浅色模式':'切换到深色模式');
}}
paintTheme(document.documentElement.dataset.theme||'light');
tb.onclick=()=>{{
 const t=document.documentElement.dataset.theme==='dark'?'light':'dark';
 paintTheme(t);
 try{{localStorage.setItem('duanju-theme',t)}}catch(e){{}}
}};
</script></body></html>'''
    p = os.path.join(ROOT, "00_新管线工作台.html")
    io.open(p, 'w', encoding='utf-8').write(doc)
    return p


if __name__ == "__main__":
    print("生成", build())
