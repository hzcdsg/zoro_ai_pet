"""Confirm Run is 144 frames, 3 identical 2s cycles, same cadence as before."""
import bpy
import math

rig = bpy.data.objects["ZoroRig"]
scene = bpy.context.scene
action = bpy.data.actions["Run"]
print("RANGE", tuple(action.frame_range))
rig.animation_data.action = action

def snapshot(frame):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    return [tuple(round(v, 5) for v in pb.rotation_quaternion) +
            tuple(round(v, 5) for v in pb.location)
            for pb in rig.pose.bones]

base = snapshot(0)
for f in (48, 96, 144 - 1):
    snap = snapshot(f)
    diff = max(abs(a - b) for ra, rb in zip(base, snap) for a, b in zip(ra, rb))
    print(f"CYCLE f{f} maxdiff_vs_f0={diff:.6f}")
# old 2s run frame 6 -> new frame 18
scene.frame_set(18)
print("F18 head rq", [round(v, 4) for v in rig.pose.bones["head"].rotation_quaternion])
scene.frame_set(54)
print("F54 head rq", [round(v, 4) for v in rig.pose.bones["head"].rotation_quaternion])
