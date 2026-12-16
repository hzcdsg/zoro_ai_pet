"""Identify wrist geometry: connected components, bboxes, radius profile."""
import bpy
import numpy as np

obj = bpy.data.objects["Zoro"]
me = obj.data
n = len(me.vertices)
co = np.empty(n * 3)
me.vertices.foreach_get("co", co)
co = co.reshape(n, 3)

# union-find over edges
parent = np.arange(n)


def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a


edges = np.empty(len(me.edges) * 2, dtype=np.int64)
me.edges.foreach_get("vertices", edges)
edges = edges.reshape(-1, 2)
for a, b in edges:
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[ra] = rb
lab = np.array([find(i) for i in range(n)])
uniq, counts = np.unique(lab, return_counts=True)
print("COMPONENTS", len(uniq))

x, y, z = co[:, 0], co[:, 1], co[:, 2]
band = (np.abs(x) > 0.19) & (np.abs(x) < 0.42) & (z > 0.44) & (z < 0.67)
for u, c in zip(uniq, counts):
    m = lab == u
    if not (m & band).any():
        continue
    xs, ys, zs = x[m], y[m], z[m]
    print(f"comp verts={c:6d} bbox x[{xs.min():.4f},{xs.max():.4f}] "
          f"y[{ys.min():.4f},{ys.max():.4f}] z[{zs.min():.4f},{zs.max():.4f}]")

print()
print("RADIUS PROFILE around axis y=-0.02 z=0.552, x bins 0.005")
ax, ay, az = 0.0, -0.02, 0.552
r = np.sqrt((y - ay) ** 2 + (z - az) ** 2)
for lo in np.arange(0.20, 0.40, 0.005):
    m = (x >= lo) & (x < lo + 0.005)
    if m.sum() == 0:
        continue
    rr = np.sort(r[m])
    print(f"x {lo:.3f}-{lo+0.005:.3f} n={m.sum():5d} "
          f"r10={rr[int(0.10*len(rr))]:.4f} r50={rr[len(rr)//2]:.4f} "
          f"r90={rr[int(0.90*len(rr))]:.4f} rmax={rr[-1]:.4f}")

print()
mat = obj.active_material
print("MATERIAL", mat.name, "nodes:", [nd.type for nd in mat.node_tree.nodes])
for nd in mat.node_tree.nodes:
    if nd.type == "TEX_IMAGE" and nd.image:
        print("  image", nd.image.name, nd.image.size[:])
    if nd.type == "ATTRIBUTE":
        print("  attribute", nd.attribute_name)
    if nd.type == "VERTEX_COLOR":
        print("  vcol", nd.layer_name)
print("color attrs", [a.name for a in me.color_attributes])
print("uv layers", [u.name for u in me.uv_layers])
