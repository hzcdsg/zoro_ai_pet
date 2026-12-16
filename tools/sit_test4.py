"""Round 3: seated poses aimed in world space (V-sit / legs forward / knees up).

Run: blender -b D:/pydemo/zoro_rigged.blend --factory-startup --python tools/sit_test4.py
"""
import bpy
import math
import os
from mathutils import Quaternion, Vector

PROJECT = r"D:\pydemo\zoro_ai_pet"
OUT = os.path.join(PROJECT, "docs", "preview_new", "sit_test4")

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


def aim_bone(name, direction, roll=0.0):
    """Point the bone along a world-space direction without changing its head."""
    pb = rig.pose.bones[name]
    d = Vector(direction).normalized()
    rest = pb.bone.matrix_local.to_3x3()
    rest_dir = (pb.bone.tail_local - pb.bone.head_local).normalized()
    q = rest_dir.rotation_difference(d)
    if roll:
        q = Quaternion(d, math.radians(roll)) @ q
    if pb.parent is not None:
        wp = pb.parent.matrix.to_3x3().normalized()
        a = pb.parent.bone.matrix_local.to_3x3().inverted() @ rest
        m0 = wp @ a
    else:
        m0 = rest
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = (m0.inverted() @ (q.to_matrix() @ rest)).to_quaternion()
    bpy.context.view_layer.update()


def arms_to(side, target, twist=0.0, hand_ry=3.0):
    s = 1.0 if side == "L" else -1.0
    shoulder = rig.pose.bones["upper_arm." + side].head
    direction = Vector(target) - shoulder
    aim_bone("upper_arm." + side, direction)
    hand = rig.pose.bones["hand." + side]
    world_rot(hand, ry=hand_ry * s)
    if twist:
        hand.rotation_quaternion = hand.rotation_quaternion @ \
            Quaternion((0, 1, 0), math.radians(twist * s))
    bpy.context.view_layer.update()


def seated(legs, hips_z, lean, arm_targets, twist=55.0):
    world_move(rig.pose.bones["hips"], y=0.01, z=hips_z)
    bpy.context.view_layer.update()
    for name, direction in legs:
        aim_bone(name, direction)
    world_rot(rig.pose.bones["spine"], rx=lean)
    world_rot(rig.pose.bones["chest"], rx=lean * 0.5)
    world_rot(rig.pose.bones["neck"], rx=-lean * 0.3)
    world_rot(rig.pose.bones["head"], rx=-lean * 0.4 - 1.0)
    bpy.context.view_layer.update()
    arms_to("L", arm_targets[0], twist)
    arms_to("R", arm_targets[1], twist)


def v_sit():
    seated([
        ("thigh.L", (0.72, -0.69, -0.02)), ("shin.L", (0.58, -0.81, 0.02)),
        ("foot.L", (0.15, -0.86, -0.48)),
        ("thigh.R", (-0.72, -0.69, -0.02)), ("shin.R", (-0.58, -0.81, 0.02)),
        ("foot.R", (-0.15, -0.86, -0.48)),
    ], -0.225, -3.0, ((0.255, 0.0, 0.13), (-0.255, 0.0, 0.13)))


def legs_forward():
    seated([
        ("thigh.L", (0.14, -0.99, -0.02)), ("shin.L", (0.08, -0.99, -0.04)),
        ("foot.L", (0.05, -0.80, -0.60)),
        ("thigh.R", (-0.14, -0.99, -0.02)), ("shin.R", (-0.08, -0.99, -0.04)),
        ("foot.R", (-0.05, -0.80, -0.60)),
    ], -0.235, -3.0, ((0.245, 0.02, 0.12), (-0.245, 0.02, 0.12)))


def knees_up():
    seated([
        ("thigh.L", (0.24, -0.62, 0.75)), ("shin.L", (0.10, -0.30, -0.95)),
        ("foot.L", (0.05, -0.92, -0.38)),
        ("thigh.R", (-0.24, -0.62, 0.75)), ("shin.R", (-0.10, -0.30, -0.95)),
        ("foot.R", (-0.05, -0.92, -0.38)),
    ], -0.135, -6.0, ((0.145, -0.13, 0.20), (-0.145, -0.13, 0.20)))


VARIANTS = [("v_sit", v_sit), ("legs_forward", legs_forward),
            ("knees_up", knees_up)]

scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 16
scene.render.film_transparent = True
scene.render.resolution_x = 400
scene.render.resolution_y = 500
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
os.makedirs(OUT, exist_ok=True)

for name, fn in VARIANTS:
    clear_pose()
    bpy.context.view_layer.update()
    fn()
    for tag, bone in (("handL", "hand.L"), ("footL", "foot.L")):
        pb = rig.pose.bones[bone]
        print("POS", name, tag, tuple(round(v, 3) for v in pb.head),
              tuple(round(v, 3) for v in pb.tail))
    for view, angle in (("front", 0), ("side", 90), ("q34", 35)):
        rig.rotation_euler = (0.0, 0.0, math.radians(angle))
        scene.render.filepath = os.path.join(OUT, f"{name}_{view}.png")
        bpy.ops.render.render(write_still=True)
        print("POSE", name, view)

rig.rotation_euler = (0.0, 0.0, 0.0)
print("DONE")
