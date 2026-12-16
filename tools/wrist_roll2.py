"""Try small wrist bends at an 80-degree shoulder roll to open the thumb notch."""
import bpy
import math
import os
from mathutils import Quaternion

OUT = r"D:\pydemo\zoro_ai_pet\docs\preview_new\wrist_roll2"
rig = bpy.data.objects["ZoroRig"]
scene = bpy.context.scene
rig.animation_data.action = None
os.makedirs(OUT, exist_ok=True)


def clear_pose():
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)


def world_rot(pb, rx=0.0, ry=0.0, rz=0.0):
    q = Quaternion((0, 0, 1), math.radians(rz)) @ \
        Quaternion((0, 1, 0), math.radians(ry)) @ \
        Quaternion((1, 0, 0), math.radians(rx))
    m = pb.bone.matrix_local.to_3x3()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = (m.inverted() @ q.to_matrix() @ m).to_quaternion()


def arm(side, lower, swing, twist, wrist):
    s = 1.0 if side == "L" else -1.0
    q = Quaternion((1, 0, 0), math.radians(swing)) @ \
        Quaternion((0, 1, 0), math.radians(lower * s))
    pb = rig.pose.bones["upper_arm." + side]
    m = pb.bone.matrix_local.to_3x3()
    pb.rotation_quaternion = (m.inverted() @ q.to_matrix() @ m).to_quaternion()
    pb.rotation_quaternion = pb.rotation_quaternion @ \
        Quaternion((0, 1, 0), math.radians(twist * s))
    rx, ry, rz = wrist
    if rx or ry or rz:
        world_rot(rig.pose.bones["hand." + side], rx=rx, ry=ry * s, rz=rz * s)


scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 24
scene.render.film_transparent = True
scene.render.resolution_x = 900
scene.render.resolution_y = 1100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"

CASES = [
    ("t_neg60", (0, 4, 0)),
    ("t_neg30", (0, 4, 0)),
    ("t120", (0, 4, 0)),
    ("t150", (0, 4, 0)),
    ("t180", (0, 4, 0)),
]
TWISTS = {"t_neg60": -60.0, "t_neg30": -30.0, "t120": 120.0, "t150": 150.0, "t180": 180.0}
for name, wrist in CASES:
    clear_pose()
    world_rot(rig.pose.bones["spine"], rx=10.0)
    world_rot(rig.pose.bones["chest"], rx=4.5)
    t = TWISTS[name]
    arm("L", 66.0, 20.0, t, wrist)
    arm("R", 66.0, 20.0, t, wrist)
    bpy.context.view_layer.update()
    scene.render.filepath = os.path.join(OUT, f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("POSE", name)
print("DONE")
