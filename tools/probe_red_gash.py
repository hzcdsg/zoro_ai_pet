"""Find reddish texture samples on the wrist skin to explain the red slit."""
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
first = np.full(n, -1, dtype=np.int64)
first[loop_vert[::-1]] = np.arange(loops)[::-1]

mat = obj.active_material
img = None
for nd in mat.node_tree.nodes:
    if nd.type == "TEX_IMAGE" and nd.image and nd.image.size[0] == 4096 and "Normal" not in nd.image.name:
        if img is None:
            img = nd.image
w, h = img.size
buf = np.empty(w * h * 4, dtype=np.float32)
img.pixels.foreach_get(buf)
px = buf.reshape(h, w, 4)
u = np.clip(uv[first, 0], 0, 0.9999)
v = np.clip(uv[first, 1], 0, 0.9999)
col = px[(v * (h - 1)).astype(int), (u * (w - 1)).astype(int), :3]

x, y, z = co[:, 0], co[:, 1], co[:, 2]
r = np.hypot(y + 0.02, z - 0.552)
box = (x > 0.17) & (x < 0.27) & (z > 0.50) & (z < 0.65)
red = box & (col[:, 0] > 0.20) & (col[:, 0] > col[:, 1] * 1.9) & (col[:, 0] > col[:, 2] * 1.9)
print("RED verts", int(red.sum()), "of", int(box.sum()))
print("box r range", np.percentile(r[box],[1,50,99]))
if red.any():
    print(" bbox x", x[red].min(), x[red].max(), "z", z[red].min(), z[red].max())
    print(" radius", np.percentile(r[red], [10, 50, 90]))
    idx = np.nonzero(red)[0][:12]
    for i in idx:
        print(f"  v{i} xyz=({x[i]:.4f},{y[i]:.4f},{z[i]:.4f}) r={r[i]:.4f} "
              f"uv=({u[i]:.4f},{v[i]:.4f}) col={col[i]}")

print()
print("skin vertex at x=0.22 top (z>0.58):")
m = box & (np.abs(x - 0.22) < 0.002) & (z > 0.58) & (r < 0.07)
idx = np.nonzero(m)[0]
print(" n", len(idx))
for i in idx[:8]:
    print(f"  v{i} xyz=({x[i]:.4f},{y[i]:.4f},{z[i]:.4f}) r={r[i]:.4f} col={col[i]}")
