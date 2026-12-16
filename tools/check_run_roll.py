"""Verify the rebuilt Run: length, seamless cycle, straight wrist, NLA tracks."""
import bpy
import math

rig = bpy.data.objects["ZoroRig"]
scene = bpy.context.scene
action = bpy.data.actions["Run"]
print("RANGE", tuple(action.frame_range))
rig.animation_data.action = action
print("NLA", [t.name for t in rig.animation_data.nla_tracks])


def snapshot(frame):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    return [tuple(round(v, 5) for v in pb.rotation_quaternion) +
            tuple(round(v, 5) for v in pb.location)
            for pb in rig.pose.bones]


base = snapshot(0)
for f in (48, 96, 143):
    snap = snapshot(f)
    diff = max(abs(a - b) for ra, rb in zip(base, snap) for a, b in zip(ra, rb))
    print(f"CYCLE f{f} maxdiff_vs_f0={diff:.6f}")

worst = 0.0
for f in range(0, 144):
    scene.frame_set(f)
    bpy.context.view_layer.update()
    for side in ("L", "R"):
        up = rig.pose.bones["upper_arm." + side]
        hand = rig.pose.bones["hand." + side]
        rel = (up.matrix.to_3x3().inverted() @ hand.matrix.to_3x3()).to_quaternion()
        worst = max(worst, math.degrees(rel.angle))
print("HAND_VS_UPPERARM_MAX_DEG", round(worst, 3))

# palm normal (rest -Y in the hand bone's local frame) for the left hand at f0
scene.frame_set(0)
bpy.context.view_layer.update()
hand = rig.pose.bones["hand.L"]
normal = hand.matrix.to_3x3() @ (hand.bone.matrix_local.to_3x3().inverted() @
                                 __import__("mathutils").Vector((0, -1, 0)))
normal.normalize()
print("PALM_NORMAL_WORLD", tuple(round(v, 3) for v in normal))
print("END")
