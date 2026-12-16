"""Compare moderate palm rolls at the wrist vs the shoulder.

Run: blender -b D:/pydemo/zoro_rigged.blend --factory-startup --python tools/hand_check4.py
"""
import bpy
import math
import os
from mathutils import Quaternion, Vector

PROJECT = r"D:\pydemo\zoro_ai_pet"
OUT = os.path.join(PROJECT, "docs", "preview_new", "hand_check4")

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


def arm(side, lower, swing, wrist_twist=0.0, shoulder_twist=0.0):
    s = 1.0 if side == "L" else -1.0
    q = Quaternion((1, 0, 0), math.radians(swing)) @ \
        Quaternion((0, 1, 0), math.radians(lower * s))
    pb = rig.pose.bones["upper_arm." + side]
    m = pb.bone.matrix_local.to_3x3()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = (m.inverted() @ q.to_matrix() @ m).to_quaternion()
    if shoulder_twist:
        pb.rotation_quaternion = pb.rotation_quaternion @ \
            Quaternion((0, 1, 0), math.radians(shoulder_twist * s))
    hand = rig.pose.bones["hand." + side]
    world_rot(hand, ry=3.0 * s)
    if wrist_twist:
        hand.rotation_quaternion = hand.rotation_quaternion @ \
            Quaternion((0, 1, 0), math.radians(wrist_twist * s))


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

CASES = {
    "wrist45": dict(wrist_twist=45),
    "wrist55": dict(wrist_twist=55),
    "shoulder45": dict(shoulder_twist=45),
    "shoulder55": dict(shoulder_twist=55),
}
for name, kw in CASES.items():
    clear_pose()
    arm("L", 55, 36, **kw)
    arm("R", 55, -36, **kw)
    bpy.context.view_layer.update()
    for view, angle in (("front", 0), ("q34", 35)):
        rig.rotation_euler = (0.0, 0.0, math.radians(angle))
        scene.render.filepath = os.path.join(OUT, f"{name}_{view}.png")
        bpy.ops.render.render(write_still=True)
        print("HAND", name, view)
rig.rotation_euler = (0.0, 0.0, 0.0)
print("DONE")
