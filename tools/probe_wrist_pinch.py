"""Find where the wrist silhouette still pinches.

1) Radial profile of the rest mesh from |x| 0.21 to 0.33 (98th pct per 1 mm).
2) Wrist bend (hand vs upper_arm world rotation) sampled across every action.
"""
import bpy
import numpy as np

rig = bpy.data.objects["ZoroRig"]
obj = bpy.data.objects["Zoro"]
me = obj.data
n = len(me.vertices)
co = np.empty(n * 3)
me.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)
ax = np.abs(co[:, 0])
WY, WZ = -0.02, 0.552
rad = np.hypot(co[:, 1] - WY, co[:, 2] - WZ)
sel = (ax > 0.21) & (ax < 0.33) & (rad < 0.10)
print("PROFILE bins x:r98:r50")
for lo in np.arange(0.21, 0.33, 0.002):
    m = sel & (ax >= lo) & (ax < lo + 0.002)
    if m.sum() < 20:
        continue
    print("  %.3f %.4f %.4f %d" % (lo, np.percentile(rad[m], 98),
                                   np.percentile(rad[m], 50), int(m.sum())))

scene = bpy.context.scene


def wrist_angles(action_name):
    act = bpy.data.actions[action_name]
    rig.animation_data.action = act
    worst = 0.0
    for f in range(scene.frame_start, scene.frame_end + 1, 8):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        for side in ("L", "R"):
            ua = rig.pose.bones["upper_arm." + side]
            hd = rig.pose.bones["hand." + side]
            q = ua.matrix.to_quaternion().rotation_difference(hd.matrix.to_quaternion())
            worst = max(worst, abs(q.angle))
    print("WRIST_BEND %s max=%.2f deg" % (action_name, np.degrees(worst)))


for name in ("Idle", "Talk", "Run", "Wave", "Nod", "Sit", "Smug"):
    wrist_angles(name)
print("DONE")
