"""Summarise how the left arm mesh blends upper_arm.L / hand.L along its length."""
import bpy

rig = bpy.data.objects["ZoroRig"]
mesh = None
for ob in bpy.data.objects:
    if ob.type == "MESH" and any(g.name.startswith("upper_arm") for g in ob.vertex_groups):
        mesh = ob
        break
groups = {g.index: g.name for g in mesh.vertex_groups}
print("mesh:", mesh.name)
print("upper_arm.L", tuple(round(v, 3) for v in rig.data.bones["upper_arm.L"].head_local),
      "->", tuple(round(v, 3) for v in rig.data.bones["upper_arm.L"].tail_local))
print("hand.L     ", tuple(round(v, 3) for v in rig.data.bones["hand.L"].head_local),
      "->", tuple(round(v, 3) for v in rig.data.bones["hand.L"].tail_local))

bands = {}
mixed = []
for v in mesh.data.vertices:
    w = {}
    for g in v.groups:
        name = groups[g.group]
        if name in ("upper_arm.L", "hand.L") and g.weight > 0.001:
            w[name] = round(g.weight, 3)
    if not w:
        continue
    co = mesh.matrix_world @ v.co
    key = round(co.x, 2)
    bands.setdefault(key, []).append(w)
    if len(w) > 1 and 0.02 < max(w.values()) < 0.98:
        mixed.append((round(co.x, 3), round(co.y, 3), round(co.z, 3), w))

for k in sorted(bands):
    ws = bands[k]
    n_mix = sum(1 for w in ws if len(w) > 1)
    ex = ws[len(ws) // 2]
    print(f"x={k:+.2f} n={len(ws):3d} mixed={n_mix:3d} sample={ex}")
print("mixed verts:", len(mixed))
for m in mixed[:40]:
    print("  ", m)
