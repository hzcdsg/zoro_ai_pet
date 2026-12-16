"""Check action endpoints, groups and NLA layout in zoro_animated.blend.

Run: blender -b D:/pydemo/zoro_animated.blend --factory-startup --python tools/check_actions.py
"""
import bpy
import math

rig = bpy.data.objects["ZoroRig"]
ad = rig.animation_data
scene = bpy.context.scene


def snapshot(action, frame):
    ad.action = action
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    return {pb.name: pb.rotation_quaternion.copy() for pb in rig.pose.bones}


def maxdiff(a, b):
    worst = (0.0, "")
    for name, q in a.items():
        dot = min(1.0, abs(q.dot(b[name])))
        angle = 2.0 * math.degrees(math.acos(dot))
        if angle > worst[0]:
            worst = (angle, name)
    return worst


idle0 = snapshot(bpy.data.actions["Idle"], 0)
for name, frames in (("Wave", 72), ("Nod", 48), ("Sit", 96), ("Smug", 96)):
    action = bpy.data.actions[name]
    angle, bone = maxdiff(idle0, snapshot(action, frames - 1))
    print(f"ENDPOINT {name} {angle:.2f}deg {bone}")

run0 = snapshot(bpy.data.actions["Run"], 0)
run1 = snapshot(bpy.data.actions["Run"], 47)
print(f"RUN_LOOP_STEP {maxdiff(run0, run1)[0]:.2f}deg")

for action in bpy.data.actions:
    groups = getattr(action, "groups", None)
    if not groups:
        try:
            groups = action.layers[0].strips[0].channelbag(
                action.slots[0]).groups
        except Exception:
            groups = []
    print("ACTION", action.name, len(groups), "groups",
          int(action.frame_start), int(action.frame_end))

print("NLA", [(t.name, bool(t.mute), [s.name for s in t.strips])
              for t in ad.nla_tracks])
print("ACTIVE", ad.action.name if ad.action else None)
