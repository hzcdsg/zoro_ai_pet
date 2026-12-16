import bpy
import math

rig = bpy.data.objects["ZoroRig"]
scene = bpy.context.scene
act = bpy.data.actions["Run"]
print("RUN_RANGE", tuple(act.frame_range), "SECONDS", (act.frame_range[1] + 1) / scene.render.fps)
rig.animation_data.action = act

def snap(frame):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    return [tuple(round(v, 6) for v in pb.rotation_quaternion) +
            tuple(round(v, 6) for v in pb.location) for pb in rig.pose.bones]

base = snap(0)
for f in (48, 96):
    d = max(abs(a - b) for ra, rb in zip(base, snap(f)) for a, b in zip(ra, rb))
    print(f"RUN_CYCLE f{f} diff={d:.6f}")
for f in (0, 6, 18, 30):
    scene.frame_set(f)
    bpy.context.view_layer.update()
    for side in ("L", "R"):
        ua = rig.pose.bones["upper_arm." + side]
        h = rig.pose.bones["hand." + side]
        ang = math.degrees((ua.tail - ua.head).normalized().angle((h.tail - h.head).normalized()))
        print(f"ARM_HAND f{f} {side} {ang:.3f}")
print("NLA", [(t.name, t.mute) for t in rig.animation_data.nla_tracks])

# one-shot endpoints
def endpoint(name):
    a = bpy.data.actions[name]
    rig.animation_data.action = a
    snap0 = snap(0)
    snap1 = snap(int(a.frame_range[1]))
    worst = 0.0
    for rq0, rq1 in zip(snap0, snap1):
        q0 = rq0[:4]; q1 = rq1[:4]
        dot = abs(sum(x * y for x, y in zip(q0, q1)))
        worst = max(worst, math.degrees(2 * math.acos(min(1.0, dot))))
    print(f"ENDPOINT {name} {worst:.2f}deg")

for n in ("Wave", "Nod", "Sit", "Smug"):
    endpoint(n)
rig.animation_data.action = bpy.data.actions["Idle"]
scene.frame_set(0)
print("ACTIVE", rig.animation_data.action.name)
