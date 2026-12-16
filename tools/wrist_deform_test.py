"""Is the wrist notch from the hand rotation, the thumb shape, or LBS collapse?"""
import bpy
import math
import os
from mathutils import Quaternion

OUT = r"D:\pydemo\zoro_ai_pet\docs\preview_new\wrist_deform"
rig = bpy.data.objects["ZoroRig"]
mesh = bpy.data.objects["Zoro"]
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


def arm(side, lower, swing, twist, hand_ry):
    s = 1.0 if side == "L" else -1.0
    q = Quaternion((1, 0, 0), math.radians(swing)) @ \
        Quaternion((0, 1, 0), math.radians(lower * s))
    pb = rig.pose.bones["upper_arm." + side]
    m = pb.bone.matrix_local.to_3x3()
    pb.rotation_quaternion = (m.inverted() @ q.to_matrix() @ m).to_quaternion()
    if twist:
        pb.rotation_quaternion = pb.rotation_quaternion @ \
            Quaternion((0, 1, 0), math.radians(twist * s))
    if hand_ry:
        world_rot(rig.pose.bones["hand." + side], ry=hand_ry * s)


scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 24
scene.render.film_transparent = True
scene.render.resolution_x = 1100
scene.render.resolution_y = 1400
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"

CASES = [
    ("t80_ry4", 80.0, 4.0, False),
    ("t80_ry0", 80.0, 0.0, False),
    ("t80_ry0_dq", 80.0, 0.0, True),
    ("t55_ry4", 55.0, 4.0, False),
]
mod = mesh.modifiers.get("Armature")
print("MOD", mod.name, "preserve_volume", getattr(mod, "use_deform_preserve_volume", None))
for name, twist, hand_ry, dq in CASES:
    clear_pose()
    mod.use_deform_preserve_volume = dq
    world_rot(rig.pose.bones["spine"], rx=10.0)
    world_rot(rig.pose.bones["chest"], rx=4.5)
    arm("L", 66.0, 20.0, twist, hand_ry)
    arm("R", 66.0, 20.0, twist, hand_ry)
    bpy.context.view_layer.update()
    scene.render.filepath = os.path.join(OUT, f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("POSE", name)
mod.use_deform_preserve_volume = False
print("DONE")
