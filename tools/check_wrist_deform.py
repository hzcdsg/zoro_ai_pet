"""At Run f0, compare each wrist with its own rigid upper-arm transform."""
import bpy
import numpy as np

rig = bpy.data.objects["ZoroRig"]
obj = bpy.data.objects["Zoro"]
scene = bpy.context.scene
rig.animation_data.action = bpy.data.actions["Run"]
scene.frame_set(0)
bpy.context.view_layer.update()

me = obj.data
n = len(me.vertices)
co = np.empty(n * 3)
me.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)

dg = bpy.context.evaluated_depsgraph_get()
ev = obj.evaluated_get(dg)
ev_me = ev.to_mesh()
evco = np.empty(n * 3)
ev_me.vertices.foreach_get("co", evco)
evco = evco.reshape(-1, 3)

ax = np.abs(co[:, 0])
z = co[:, 2]
sel = (ax > 0.24) & (ax < 0.30) & (z > 0.49) & (z < 0.62)
print("WRIST VERTS", int(sel.sum()))

for side in ("L", "R"):
    m = sel & ((co[:, 0] > 0) if side == "L" else (co[:, 0] < 0))
    pb = rig.pose.bones["upper_arm." + side]
    rigid = np.array(rig.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted())
    h = np.concatenate([co[m], np.ones((m.sum(), 1))], axis=1)
    rigid_pos = (h @ rigid.T)[:, :3]
    err = np.linalg.norm(evco[m] - rigid_pos, axis=1)
    print("SIDE %s verts %d RIGID ERROR max=%.6f mean=%.6f" % (side, m.sum(), err.max(), err.mean()))

# deformed radial profile along each posed arm axis, palm-in run pose
for side in ("L", "R"):
    pb = rig.pose.bones["upper_arm." + side]
    M = np.array(rig.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted())
    m = sel & ((co[:, 0] > 0) if side == "L" else (co[:, 0] < 0))
    p = (np.concatenate([co[m], np.ones((m.sum(), 1))], axis=1) @ M.T)[:, :3]
    axis0 = np.array(rig.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted() @ pb.bone.matrix_local.translation.to_4d())[:3]
    d = p - axis0
    # principal direction of the wrist patch = arm axis
    _, _, vt = np.linalg.svd(d - d.mean(axis=0))
    u = vt[0]
    t = (d - d.mean(axis=0)) @ u
    r = np.linalg.norm((d - d.mean(axis=0)) - np.outer(t, u), axis=1)
    order = np.argsort(t)
    t, r = t[order], r[order]
    bins = np.linspace(t.min(), t.max(), 13)
    prof = []
    for lo in bins[:-1]:
        k = (t >= lo) & (t < lo + (bins[1] - bins[0]))
        prof.append(np.percentile(r[k], 98) if k.sum() else float("nan"))
    print("PROFILE", side, " ".join("%.4f" % v for v in prof))

groups = {g.index: g.name for g in obj.vertex_groups}
arm = {"upper_arm.L", "hand.L", "upper_arm.R", "hand.R"}
bad = 0
for v in me.vertices:
    if not (0.24 < abs(v.co.x) < 0.30 and 0.49 < v.co.z < 0.62):
        continue
    others = [(groups[g.group], round(g.weight, 2)) for g in v.groups
              if groups[g.group] not in arm and g.weight > 0.01]
    if others:
        bad += 1
        if bad < 4:
            print("  other groups", tuple(round(c, 3) for c in v.co), others)
print("VERTS WITH NON-ARM GROUPS", bad)
ev.to_mesh_clear()
print("DONE")
