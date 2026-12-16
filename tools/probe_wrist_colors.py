"""Classify wrist vertices as skin vs black band by sampling the base texture."""
import bpy
import numpy as np

obj = bpy.data.objects["Zoro"]
me = obj.data
n = len(me.vertices)
loops = len(me.loops)
co = np.empty(n * 3)
me.vertices.foreach_get("co", co)
co = co.reshape(n, 3)

uv = np.empty(loops * 2, dtype=np.float32)
me.uv_layers["UVMap"].data.foreach_get("uv", uv)
uv = uv.reshape(loops, 2)
loop_vert = np.empty(loops, dtype=np.int32)
me.loops.foreach_get("vertex_index", loop_vert)
# first loop per vertex
first = np.full(n, -1, dtype=np.int64)
first[loop_vert[::-1]] = np.arange(loops)[::-1]

mat = obj.active_material
img = None
for nd in mat.node_tree.nodes:
    if nd.type == "TEX_IMAGE" and nd.image and nd.image.size[0] == 4096 and "Normal" not in nd.image.name:
        if img is None:
            img = nd.image
print("IMAGE", img.name)
w, h = img.size
buf = np.empty(w * h * 4, dtype=np.float32)
img.pixels.foreach_get(buf)
px = buf.reshape(h, w, 4)

lv = first
u = np.clip(uv[lv, 0], 0, 0.9999)
v = np.clip(uv[lv, 1], 0, 0.9999)
ix = (u * (w - 1)).astype(int)
iy = (v * (h - 1)).astype(int)
col = px[iy, ix, :3]
lum = col.mean(axis=1)
print("lum percentiles", np.percentile(lum, [1, 5, 10, 25, 50, 75, 90, 99]))

x, y, z = co[:, 0], co[:, 1], co[:, 2]
r = np.sqrt((y + 0.02) ** 2 + (z - 0.552) ** 2)
region = (x > 0.20) & (x < 0.42) & (z > 0.44) & (z < 0.67)

for lo in np.arange(0.20, 0.40, 0.005):
    m = region & (x >= lo) & (x < lo + 0.005)
    if m.sum() < 5:
        continue
    dark = m & (lum < 0.12)
    light = m & (lum >= 0.12)
    def st(mm):
        if mm.sum() == 0:
            return "none"
        return f"n={mm.sum():4d} r50={np.median(r[mm]):.4f} rmax={r[mm].max():.4f}"
    print(f"x {lo:.3f}  dark[{st(dark)}]  light[{st(light)}]")

print()
sel = (x > 0.24) & (x < 0.26) & region
print("example light UV", uv[lv[sel][:3]], "col", col[sel][:3])
sel2 = (x > 0.28) & (x < 0.30) & region & (lum < 0.1)
print("example dark UV", uv[lv[sel2][:3]], "col", col[sel2][:3])
