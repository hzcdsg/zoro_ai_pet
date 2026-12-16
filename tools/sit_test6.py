"""Round 5: asymmetric ground sit (one knee up, one leg folded).

Run: blender -b D:/pydemo/zoro_rigged.blend --factory-startup --python tools/sit_test6.py
"""
import bpy
import math
import os
from mathutils import Quaternion, Vector

PROJECT = r"D:\pydemo\zoro_ai_pet"
OUT = os.path.join(PROJECT, "docs", "preview_new", "sit_test6")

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


def arms_to(side, target, twist=45.0, hand_ry=3.0):
    s = 1.0 if side == "L" else -1.0
    shoulder = rig.pose.bones["upper_arm." + side].head
    aim_bone("upper_arm." + side, Vector(target) - shoulder)
    hand = rig.pose.bones["hand." + side]
    world_rot(hand, ry=hand_ry * s)
    if twist:
        hand.rotation_quaternion = hand.rotation_quaternion @ \
            Quaternion((0, 1, 0), math.radians(twist * s))
    bpy.context.view_layer.update()


def casual_sit(hips_z, knee_height, turn, lean):
    world_move(rig.pose.bones["hips"], y=0.02, z=hips_z)
    bpy.context.view_layer.update()
    # right knee up, foot planted
    aim_bone("thigh.R", (-0.30, -0.60, knee_height))
    aim_bone("shin.R", (-0.06, -0.16, -0.98))
    aim_bone("foot.R", (-0.04, -0.82, -0.57))
    # left leg folded across the front on the floor
    aim_bone("thigh.L", (0.30, -0.95, 0.02))
    aim_bone("shin.L", (-0.52, -0.85, 0.02))
    aim_bone("foot.L", (0.10, -0.98, -0.12))
    world_rot(rig.pose.bones["hips"], rz=turn * 0.4)
    world_rot(rig.pose.bones["spine"], rx=lean, rz=turn)
    world_rot(rig.pose.bones["chest"], rx=lean * 0.5, rz=turn * 0.6)
    world_rot(rig.pose.bones["neck"], rx=-lean * 0.3, rz=-turn * 0.3)
    world_rot(rig.pose.bones["head"], rx=-lean * 0.4 - 1.0, rz=-turn * 0.6)
    bpy.context.view_layer.update()
    # right hand rests on the raised knee, left hand on the floor behind
    arms_to("R", (-0.13, -0.11, 0.17), twist=35.0)
    arms_to("L", (0.215, 0.03, 0.14), twist=55.0)


VARIANTS = [
    ("casual_a", lambda: casual_sit(-0.20, 0.72, 6.0, -4.0)),
    ("casual_b", lambda: casual_sit(-0.22, 0.85, 10.0, -5.0)),
    ("casual_c", lambda: casual_sit(-0.20, 0.72, 0.0, -4.0)),
]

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
    for tag, bone in (("kneeR", "shin.R"), ("footL", "foot.L"),
                      ("handR", "hand.R"), ("handL", "hand.L")):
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
