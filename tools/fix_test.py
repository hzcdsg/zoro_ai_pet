"""Verify the shoulder-roll fix (no wrist shear) and a legs-forward sit.

Run: blender -b D:/pydemo/zoro_rigged.blend --factory-startup --python tools/fix_test.py
"""
import bpy
import math
import os
from mathutils import Quaternion, Vector

PROJECT = r"D:\pydemo\zoro_ai_pet"
OUT = os.path.join(PROJECT, "docs", "preview_new", "fix_test")

rig = bpy.data.objects["ZoroRig"]
scene = bpy.context.scene
rig.animation_data.action = None


def world_rot(pb, rx=0.0, ry=0.0, rz=0.0):
    q = Quaternion((0, 0, 1), math.radians(rz)) @ \
        Quaternion((0, 1, 0), math.radians(ry)) @ \
        Quaternion((1, 0, 0), math.radians(rx))
    m = pb.bone.matrix_local.to_3x3()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = (m.inverted() @ q.to_matrix() @ m).to_quaternion()


def world_move(pb, x=0.0, y=0.0, z=0.0):
    m = pb.bone.matrix_local.to_3x3()
    pb.location = m.inverted() @ Vector((x, y, z))


def clear_pose():
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)


def aim_bone(name, direction):
    pb = rig.pose.bones[name]
    d = Vector(direction).normalized()
    rest = pb.bone.matrix_local.to_3x3()
    rest_dir = (pb.bone.tail_local - pb.bone.head_local).normalized()
    q = rest_dir.rotation_difference(d)
    if pb.parent is not None:
        wp = pb.parent.matrix.to_3x3().normalized()
        a = pb.parent.bone.matrix_local.to_3x3().inverted() @ rest
        m0 = wp @ a
    else:
        m0 = rest
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = (m0.inverted() @ (q.to_matrix() @ rest)).to_quaternion()
    bpy.context.view_layer.update()


def arm_pose(side, lower, swing=0.0, twist=0.0, hand_ry=4.0):
    s = 1.0 if side == "L" else -1.0
    q = Quaternion((1, 0, 0), math.radians(swing)) @ \
        Quaternion((0, 1, 0), math.radians(lower * s))
    pb = rig.pose.bones["upper_arm." + side]
    m = pb.bone.matrix_local.to_3x3()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = (m.inverted() @ q.to_matrix() @ m).to_quaternion()
    if twist:
        pb.rotation_quaternion = pb.rotation_quaternion @ \
            Quaternion((0, 1, 0), math.radians(twist * s))
    hand = rig.pose.bones["hand." + side]
    world_rot(hand, ry=hand_ry * s)


def arms_to(side, target, twist=0.0, hand_ry=3.0):
    s = 1.0 if side == "L" else -1.0
    shoulder = rig.pose.bones["upper_arm." + side].head
    aim_bone("upper_arm." + side, Vector(target) - shoulder)
    pb = rig.pose.bones["upper_arm." + side]
    if twist:
        pb.rotation_quaternion = pb.rotation_quaternion @ \
            Quaternion((0, 1, 0), math.radians(twist * s))
    world_rot(rig.pose.bones["hand." + side], ry=hand_ry * s)
    bpy.context.view_layer.update()


def run(sh_twist):
    world_rot(rig.pose.bones["spine"], rx=10.0, rz=2.5)
    world_rot(rig.pose.bones["chest"], rx=4.5, rz=4.5)
    world_rot(rig.pose.bones["neck"], rx=-4.5)
    world_rot(rig.pose.bones["head"], rx=-8.0, rz=2.0)
    arm_pose("L", 66.0, swing=20.0, twist=sh_twist)
    arm_pose("R", 50.0, swing=-50.0, twist=sh_twist)


def sit(sh_twist):
    world_move(rig.pose.bones["hips"], y=0.01, z=-0.225)
    bpy.context.view_layer.update()
    for name, d in (
        ("thigh.L", (0.22, -0.97, -0.03)), ("shin.L", (0.16, -0.98, -0.06)),
        ("foot.L", (0.30, -0.86, -0.40)),
        ("thigh.R", (-0.22, -0.97, -0.03)), ("shin.R", (-0.16, -0.98, -0.06)),
        ("foot.R", (-0.30, -0.86, -0.40)),
    ):
        aim_bone(name, d)
    world_rot(rig.pose.bones["spine"], rx=-3.0)
    world_rot(rig.pose.bones["chest"], rx=-1.5)
    world_rot(rig.pose.bones["neck"], rx=1.0)
    world_rot(rig.pose.bones["head"], rx=0.5)
    bpy.context.view_layer.update()
    arms_to("L", (0.255, 0.02, 0.12), sh_twist)
    arms_to("R", (-0.255, 0.02, 0.12), sh_twist)


CASES = [
    ("run_t55", lambda: run(55.0)),
    ("sit_t0", lambda: sit(0.0)),
    ("sit_t55", lambda: sit(55.0)),
    ("sit_t75", lambda: sit(75.0)),
]

scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 16
scene.render.film_transparent = True
scene.render.resolution_x = 960
scene.render.resolution_y = 1200
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
os.makedirs(OUT, exist_ok=True)

for name, fn in CASES:
    clear_pose()
    bpy.context.view_layer.update()
    fn()
    for tag, bone in (("handL", "hand.L"), ("footL", "foot.L")):
        pb = rig.pose.bones[bone]
        print("POS", name, tag, tuple(round(v, 3) for v in pb.head),
              tuple(round(v, 3) for v in pb.tail))
    for view, angle in (("front", 0), ("q34", 35), ("side", 90)):
        rig.rotation_euler = (0.0, 0.0, math.radians(angle))
        scene.render.filepath = os.path.join(OUT, f"{name}_{view}.png")
        bpy.ops.render.render(write_still=True)
        print("POSE", name, view)

rig.rotation_euler = (0.0, 0.0, 0.0)
print("DONE")
