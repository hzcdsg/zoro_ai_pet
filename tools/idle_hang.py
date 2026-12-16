"""Idle arms hanging at the sides, palms toward the thighs.

PREVIEW (default): render variants of the Idle frame-0 pose into
docs/preview_new/idle_hang/ without saving the blend.
    blender -b D:/pydemo/zoro_animated.blend --python tools/idle_hang.py
APPLY: re-key the Idle action in place and save zoro_animated.blend.
    set MODE=apply&& set LOWER=62&& set TWIST=90&& blender -b ... --python tools/idle_hang.py
"""
import math
import os

import bpy
from mathutils import Quaternion, Vector

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(PROJECT, "docs", "preview_new", "idle_hang")
MODE = os.environ.get("MODE", "preview")
VARIANTS = [(54, 0), (60, 90), (66, 90)]

scene = bpy.context.scene
rig = bpy.data.objects["ZoroRig"]
ANIMATED = [
    "hips", "spine", "chest", "neck", "head",
    "upper_arm.L", "hand.L", "upper_arm.R", "hand.R",
    "thigh.L", "shin.L", "foot.L", "thigh.R", "shin.R", "foot.R",
]


def world_rot(pb, rx=0.0, ry=0.0, rz=0.0):
    q = Quaternion((0, 0, 1), math.radians(rz)) @ \
        Quaternion((0, 1, 0), math.radians(ry)) @ \
        Quaternion((1, 0, 0), math.radians(rx))
    m = pb.bone.matrix_local.to_3x3()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = (m.inverted() @ q.to_matrix() @ m).to_quaternion()


def arm_pose(side, lower, swing=0.0, twist=0.0, hand_ry=4.0, rz=0.0):
    s = 1.0 if side == "L" else -1.0
    q = Quaternion((0, 0, 1), math.radians(rz)) @ \
        Quaternion((1, 0, 0), math.radians(swing)) @ \
        Quaternion((0, 1, 0), math.radians(lower * s))
    pb = rig.pose.bones["upper_arm." + side]
    m = pb.bone.matrix_local.to_3x3()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = (m.inverted() @ q.to_matrix() @ m).to_quaternion()
    if twist:
        pb.rotation_quaternion = pb.rotation_quaternion @ \
            Quaternion((0, 1, 0), math.radians(twist * s))
    world_rot(rig.pose.bones["hand." + side], ry=hand_ry * s)


def clear_pose():
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)


def idle_pose(t, lower, twist):
    s1 = math.sin(t)
    world_rot(rig.pose.bones["spine"], rx=0.7 * s1, rz=0.6 * s1)
    world_rot(rig.pose.bones["chest"], rx=-0.9 * s1, rz=0.8 * math.sin(t + 0.6))
    world_rot(rig.pose.bones["neck"], rx=0.7 * math.sin(t + 0.4))
    world_rot(rig.pose.bones["head"],
              rx=-1.6 * math.sin(t + 0.5),
              ry=1.0 * math.sin(t + 2.1),
              rz=2.2 * math.sin(t + 1.1))
    arm_pose("L", lower + 2.0 * math.sin(t + 0.3), twist=twist,
             hand_ry=4 + 1.2 * math.sin(t + 0.9), rz=-1.2 * s1)
    arm_pose("R", lower + 2.0 * math.sin(t + 0.9), twist=twist,
             hand_ry=4 + 1.2 * math.sin(t + 1.5), rz=1.2 * s1)


if MODE == "apply":
    lower = float(os.environ.get("LOWER", "60"))
    twist = float(os.environ.get("TWIST", "90"))
    action = bpy.data.actions["Idle"]
    rig.animation_data.action = action
    frames = int(action.frame_range[1]) + 1
    for f in range(frames):
        clear_pose()
        idle_pose(2 * math.pi * f / frames, lower, twist)
        for bone in ANIMATED:
            pb = rig.pose.bones[bone]
            pb.keyframe_insert("rotation_quaternion", frame=f, group=bone)
            if bone == "hips":
                pb.keyframe_insert("location", frame=f, group=bone)
    scene.frame_set(0)
    bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath, compress=True)
    print("APPLIED Idle lower=%s twist=%s frames=%d" % (lower, twist, frames))
else:
    os.makedirs(OUT, exist_ok=True)
    rig.animation_data.action = None
    cam = scene.camera
    home = (cam.location.copy(), cam.rotation_euler.copy(), cam.data.ortho_scale)

    def look(loc, target, scale):
        cam.location = loc
        cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        cam.data.ortho_scale = scale

    views = {
        "front": lambda: (setattr(cam, "location", home[0]),
                          setattr(cam, "rotation_euler", home[1]),
                          setattr(cam.data, "ortho_scale", home[2])),
        "q34": lambda: look((2.6, -3.2, 1.05), (0, 0, 0.5), 1.32),
        "armL_front": lambda: look((0.25, -4.0, 0.45), (0.25, 0, 0.45), 0.42),
        "armL_side": lambda: look((4.0, -0.02, 0.45), (0, -0.02, 0.45), 0.42),
    }
    for lower, twist in VARIANTS:
        clear_pose()
        idle_pose(0.0, lower, twist)
        bpy.context.view_layer.update()
        for vname, setup in views.items():
            setup()
            scene.render.filepath = os.path.join(OUT, "l%02d_t%02d_%s.png" % (lower, twist, vname))
            bpy.ops.render.render(write_still=True)
            print("SHOT", lower, twist, vname)
    print("PREVIEW done, blend not saved")
