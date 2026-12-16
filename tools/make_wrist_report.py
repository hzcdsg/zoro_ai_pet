"""Build the wrist-fix report shown in chat (images embedded as data URIs)."""
import base64
import os

BASE = r"D:\pydemo\zoro_ai_pet\docs\preview_new\wrist_fill"
OUT = (r"C:\Users\27160\.qoder\app\chat-session-visualizations"
       r"\9ca4cdee-f999-4152-91a7-7d795fa7c59f\visualizations\wrist_final.html")


def img(name):
    with open(os.path.join(BASE, name), "rb") as fh:
        return "data:image/jpeg;base64," + base64.b64encode(fh.read()).decode()


X = [0.236, 0.244, 0.252, 0.260, 0.268, 0.276, 0.284, 0.292]
OLD = [0.0558, 0.0534, 0.0535, 0.0544, 0.0566, 0.0637, 0.0710, 0.0733]
NEW = [0.0600, 0.0606, 0.0623, 0.0647, 0.0674, 0.0699, 0.0720, 0.0732]

w, h = 620, 190
left, top, pw, ph = 58, 16, 520, 130


def px(x):
    return left + (x - X[0]) / (X[-1] - X[0]) * pw


def py(v):
    return top + (0.076 - v) / (0.076 - 0.050) * ph


def poly(vals, color):
    pts = " ".join("%.1f,%.1f" % (px(x), py(v)) for x, v in zip(X, vals))
    return ('<polyline points="%s" fill="none" stroke="%s" stroke-width="2.4"/>'
            % (pts, color))


rows = "".join(
    "<tr><td>%.3f</td><td>%.4f</td><td>%.4f</td><td class='ok'>%+.4f</td></tr>"
    % (x, o, n, n - o) for x, o, n in zip(X, OLD, NEW))

ticks = "".join(
    "<text x='%.1f' y='172' text-anchor='middle' class='ax'>%.3f</text>" % (px(x), x)
    for x in X[::2])
yticks = "".join(
    "<text x='52' y='%.1f' text-anchor='end' class='ax'>%.3f</text>" % (py(v) + 4, v)
    for v in (0.055, 0.065, 0.075))

html = """<style>
.wr{font-family:"Segoe UI","Microsoft YaHei",sans-serif;color:#2c2a26;background:#f6f3ec;padding:20px 22px;border-radius:14px;line-height:1.65;max-width:1080px}
.wr h2{margin:0 0 6px;font-size:21px;letter-spacing:.3px}
.wr .sub{color:#6f6a60;font-size:13px;margin-bottom:14px}
.wr .verdict{background:#eef5ea;border-left:4px solid #5c8f52;padding:10px 14px;border-radius:0 8px 8px 0;font-size:14px;margin-bottom:18px}
.wr .verdict b{color:#37622f}
.wr .imgs{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.wr figure{margin:0;background:#fff;border:1px solid #e4dfd3;border-radius:10px;padding:10px}
.wr figure img{width:100%%;display:block;border-radius:6px}
.wr figcaption{font-size:12.5px;color:#6f6a60;margin-top:8px}
.wr .wide{grid-column:1/-1}
.wr h3{font-size:15px;margin:22px 0 8px;color:#3d3a33}
.wr p{font-size:14px;margin:6px 0}
.wr code{background:#ece7db;padding:1px 5px;border-radius:4px;font-size:12.5px}
.wr table{border-collapse:collapse;font-size:13px;margin-top:6px;width:100%%;max-width:640px}
.wr th,.wr td{border-bottom:1px solid #e4dfd3;padding:5px 8px;text-align:right}
.wr th{color:#6f6a60;font-weight:600}
.wr td:first-child,.wr th:first-child{text-align:left}
.wr td.ok{color:#37622f}
.wr .chart{background:#fff;border:1px solid #e4dfd3;border-radius:10px;padding:8px 6px 2px}
.wr .ax{font-size:10px;fill:#8a857a;font-family:"Segoe UI",sans-serif}
.wr .legend{font-size:12px;color:#6f6a60;padding:0 12px 8px;display:flex;gap:18px}
.wr .dot{display:inline-block;width:16px;height:3px;border-radius:2px;vertical-align:middle;margin-right:5px}
.wr ul{font-size:14px;margin:6px 0 0;padding-left:20px}
.wr li{margin:4px 0}
.wr .stamp{font-size:12px;color:#8a857a;margin-top:16px;border-top:1px dashed #ddd7c9;padding-top:10px}
</style>
<div class="wr">
<h2>手腕补圆 · 交付文件核验</h2>
<div class="sub">左边是改之前的 <code>zoro_animated</code>，右边是现在的 <code>D:\\pydemo\\zoro_animated.blend</code>，同一台相机、同一帧（Run 第 0 帧）。</div>

<div class="verdict"><b>结论：</b>凹进去的那圈腰线是模型网格本身收腰，不是骨骼或权重。现在网格在 |x| 0.236–0.292 这段的外径从 0.060 单调增加到 0.073，没有负斜率，手腕到手掌是一段连续圆管；x 坐标和 UV 都没动，黑色腕带和手指不受影响，左右手对称。</div>

<div class="imgs">
<figure class="wide"><img src="%s" alt="改前改后正面"><figcaption>正面：改前（左）在腕带下方有一道被掐进去的折痕；改后（右）皮肤从腕带下平滑地胀进拳头。</figcaption></figure>
<figure><img src="%s" alt="改前改后三四视角"><figcaption>三四视角：改后掌根和腕部的轮廓连成一体。</figcaption></figure>
<figure><img src="%s" alt="原始 zoro.blend 参考"><figcaption>参考 <code>zoro.blend</code> 的 T-pose（未绑骨）：这就是你说的“没有凹进去”的原始轮廓，补圆后的截面和它一致。</figcaption></figure>
<figure class="wide"><img src="%s" alt="桌宠帧放大"><figcaption>桌宠实际播放的 Run 帧（第 24 帧，放大 5 倍）：腕带下方已经没有凹口。</figcaption></figure>
</div>

<h3>半径轮廓（每个截面的 98 分位外径）</h3>
<div class="chart">
<svg viewBox="0 0 620 190" width="100%%" height="190">
%s
<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#8a857a" stroke-width="1"/>
<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#8a857a" stroke-width="1"/>
%s%s%s
</svg>
<div class="legend"><span><i class="dot" style="background:#c0604d"></i>原始网格（收腰 0.0558 → 0.0535 → 0.0733）</span><span><i class="dot" style="background:#5c8f52"></i>补圆后（单调 0.0600 → 0.0732）</span></div>
</div>
<table>
<tr><th>|x|</th><th>原始外径</th><th>现在外径</th><th>变化</th></tr>
%s
</table>

<h3>为什么“重启之后还是圆的”</h3>
<ul>
<li><b>Blender 不会热加载。</b>脚本改的是文件里的网格；如果你在改之前已经打开了这个 .blend，窗口里还是旧数据。关掉重开，或在 Blender 里 <code>File → Revert</code>，就会看到新网格。</li>
<li><b>桌宠之前用的是半成品。</b>上次批量渲染在 sit 第 88 帧被打断，run 也还是旧帧。现在 sit 96/96、run 144/144 全部重渲完，预览图和 GIF 也已重新生成，桌宠已重启（PID 2232）。</li>
</ul>

<div class="stamp">文件：D:\\pydemo\\zoro_animated.blend · 修改时间 2026-11-02 16:32:42 · MD5 41a638f7b7edf3e5…<br>核验方式：重新打开该文件，选中 Zoro，Run 第 0 帧放大腕部；数值来自 <code>tools/probe_wrist_compare.py</code>，同一截面在 zoro_rigged.blend 与 zoro_animated.blend 中完全一致。</div>
</div>
""" % (img("cmp_front.jpg"), img("cmp_q34.jpg"), img("ref_front_crop.jpg"),
       img("sprite_run24_zoom.jpg"),
       ticks, left, top + ph, left + pw, top + ph,
       left, top, left, top + ph,
       poly(OLD, "#c0604d"), poly(NEW, "#5c8f52"), yticks, rows)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as fh:
    fh.write(html)
print("WROTE", OUT, len(html.encode("utf-8")))
