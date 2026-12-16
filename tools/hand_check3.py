"""Check whether the palm twist is better applied at the shoulder.

Run: blender -b D:/pydemo/zoro_rigged.blend --factory-startup --python tools/hand_check3.py
"""
import bpy
import math
import os
from mathutils import Quaternion, Vector

PROJECT = r"D:\pydemo\zoro_ai_pet"
OUT = os.path.join(PROJECT, "docs", "preview_new", "hand_check3")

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


def clear_pose():
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)


def arm_shoulder_twist(side, lower, swing, twist):
    s = 1.0 if side == "L" else -1.0
    q = Quaternion((1, 0, 0), math.radians(swing)) @ \
        Quaternion((0, 1, 0), math.radians(lower * s))
    pb = rig.pose.bones["upper_arm." + side]
    m = pb.bone.matrix_local.to_3x3()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = (m.inverted() @ q.to_matrix() @ m).to_quaternion()
    # twist about the arm's own axis, at the shoulder
    pb.rotation_quaternion = pb.rotation_quaternion @ \
        Quaternion((0, 1, 0), math.radians(twist * s))
    hand = rig.pose.bones["hand." + side]
    world_rot(hand, ry=3.0 * s)


scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 24
scene.render.film_transparent = True
scene.render.resolution_x = 960
scene.render.resolution_y = 1200
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
os.makedirs(OUT, exist_ok=True)

for twist in (0, 60, 75, 85):
    clear_pose()
    arm_shoulder_twist("L", 55, 36, twist)
    arm_shoulder_twist("R", 55, -36, twist)
    bpy.context.view_layer.update()
    for view, angle in (("front", 0), ("q34", 35)):
        rig.rotation_euler = (0.0, 0.0, math.radians(angle))
        scene.render.filepath = os.path.join(OUT, f"shoulder_twist{twist:02d}_{view}.png")
        bpy.ops.render.render(write_still=True)
        print("HAND", twist, view)
rig.rotation_euler = (0.0, 0.0, 0.0)
print("DONE")
