"""Render quick front/side tests for seated pose variants.

Run: blender -b D:/pydemo/zoro_rigged.blend --factory-startup --python tools/pose_test.py
"""
import bpy
import math
import os
from mathutils import Quaternion, Vector

PROJECT = r"D:\pydemo\zoro_ai_pet"
OUT = os.path.join(PROJECT, "docs", "preview_new", "pose_test")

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


def legs(thigh_l, shin_l, foot_l, thigh_r, shin_r, foot_r, splay=0.0):
    world_rot(rig.pose.bones["thigh.L"], rx=thigh_l, ry=-splay)
    world_rot(rig.pose.bones["shin.L"], rx=shin_l)
    world_rot(rig.pose.bones["foot.L"], rx=foot_l)
    world_rot(rig.pose.bones["thigh.R"], rx=thigh_r, ry=splay)
    world_rot(rig.pose.bones["shin.R"], rx=shin_r)
    world_rot(rig.pose.bones["foot.R"], rx=foot_r)


def arms(ry=54, rz=-18):
    world_rot(rig.pose.bones["upper_arm.L"], ry=ry, rz=rz)
    world_rot(rig.pose.bones["upper_arm.R"], ry=-ry, rz=-rz)
    world_rot(rig.pose.bones["hand.L"], ry=4)
    world_rot(rig.pose.bones["hand.R"], ry=-4)


def torso(lean=0.0, head_rx=0.0):
    world_rot(rig.pose.bones["spine"], rx=lean)
    world_rot(rig.pose.bones["chest"], rx=lean * 0.6)
    world_rot(rig.pose.bones["neck"], rx=-lean * 0.4)
    world_rot(rig.pose.bones["head"], rx=head_rx - lean * 0.3)


def pose_a():
    world_move(rig.pose.bones["hips"], y=0.03, z=-0.175)
    legs(-92, 42, 50, -92, 42, 50, splay=6)
    torso(-6, 2)
    arms(52, 14)


def pose_b():
    world_move(rig.pose.bones["hips"], y=0.02, z=-0.175)
    world_rot(rig.pose.bones["thigh.L"], rx=-78, ry=-52, rz=10)
    world_rot(rig.pose.bones["shin.L"], rx=112, ry=45)
    world_rot(rig.pose.bones["foot.L"], rx=10)
    world_rot(rig.pose.bones["thigh.R"], rx=-78, ry=52, rz=-10)
    world_rot(rig.pose.bones["shin.R"], rx=112, ry=-45)
    world_rot(rig.pose.bones["foot.R"], rx=10)
    torso(-4, 2)
    arms(48, -28)


def pose_c():
    world_move(rig.pose.bones["hips"], z=-0.185)
    legs(-95, 92, 4, -95, 92, 4, splay=10)
    torso(-3, 3)
    arms(48, -24)


def pose_d():
    world_move(rig.pose.bones["hips"], z=-0.105)
    legs(14, 116, -12, 14, 116, -12, splay=8)
    torso(2, 0)
    arms(50, -22)


VARIANTS = [("A_legs_forward", pose_a), ("B_crossed", pose_b),
            ("C_knees_up", pose_c), ("D_seiza", pose_d)]

scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 12
scene.render.film_transparent = True
scene.render.resolution_x = 320
scene.render.resolution_y = 400
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
os.makedirs(OUT, exist_ok=True)

for name, fn in VARIANTS:
    clear_pose()
    fn()
    for view, angle in (("front", 0), ("side", 90)):
        rig.rotation_euler = (0.0, 0.0, math.radians(angle))
        scene.render.filepath = os.path.join(OUT, f"{name}_{view}.png")
        bpy.ops.render.render(write_still=True)
        print("POSE", name, view)

rig.rotation_euler = (0.0, 0.0, 0.0)
print("DONE")
