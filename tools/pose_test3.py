"""Round 2: run arm height / seated leg-forward variants.

Run: blender -b D:/pydemo/zoro_rigged.blend --factory-startup --python tools/pose_test3.py
"""
import bpy
import math
import os
from mathutils import Quaternion, Vector

PROJECT = r"D:\pydemo\zoro_ai_pet"
OUT = os.path.join(PROJECT, "docs", "preview_new", "pose_test3")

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


def arm(side, lower, swing=0.0, twist=0.0, inward=0.0):
    s = 1.0 if side == "L" else -1.0
    q = Quaternion((0, 0, 1), math.radians(inward * s)) @ \
        Quaternion((1, 0, 0), math.radians(swing)) @ \
        Quaternion((0, 1, 0), math.radians(lower * s))
    pb = rig.pose.bones["upper_arm." + side]
    m = pb.bone.matrix_local.to_3x3()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = (m.inverted() @ q.to_matrix() @ m).to_quaternion()
    hand = rig.pose.bones["hand." + side]
    world_rot(hand, ry=3.0 * s)
    hand.rotation_quaternion = hand.rotation_quaternion @ \
        Quaternion((0, 1, 0), math.radians(twist * s))


def torso(lean=0.0, head_rx=0.0):
    world_rot(rig.pose.bones["spine"], rx=lean)
    world_rot(rig.pose.bones["chest"], rx=lean * 0.55)
    world_rot(rig.pose.bones["neck"], rx=-lean * 0.35 + head_rx * 0.35)
    world_rot(rig.pose.bones["head"], rx=-lean * 0.4 + head_rx)


def run_variant(lower, twist, swing_amp=36.0):
    s = math.sin(2 * T)
    world_move(rig.pose.bones["hips"], z=-0.012 + 0.012 * math.cos(4 * T))
    world_rot(rig.pose.bones["hips"], rz=-6.0 * s, ry=2.0 * s)
    world_rot(rig.pose.bones["spine"], rx=9.0, rz=2.5 * s)
    world_rot(rig.pose.bones["chest"], rx=4.0, rz=4.0 * s)
    world_rot(rig.pose.bones["neck"], rx=-4.0)
    world_rot(rig.pose.bones["head"], rx=-7.0, ry=-1.5 * s, rz=2.0 * s)
    world_rot(rig.pose.bones["thigh.L"], rx=2.0 - 38.0 * s, ry=-3.0)
    world_rot(rig.pose.bones["shin.L"], rx=8.0 + 48.0 * max(0.0, -math.sin(2 * T + 0.6)))
    world_rot(rig.pose.bones["foot.L"], rx=-4.0)
    world_rot(rig.pose.bones["thigh.R"], rx=2.0 + 38.0 * s, ry=3.0)
    world_rot(rig.pose.bones["shin.R"], rx=8.0 + 48.0 * max(0.0, -math.sin(2 * T + math.pi + 0.6)))
    world_rot(rig.pose.bones["foot.R"], rx=-4.0)
    arm("L", lower, swing=+swing_amp * s, twist=twist)
    arm("R", lower, swing=-swing_amp * s, twist=twist)


def teddy(arms_lower, arm_swing, arm_twist=0.0, splay=16.0, hips=-0.235,
          toe_up=-65.0, lean=-2.0):
    world_move(rig.pose.bones["hips"], y=0.015, z=hips)
    world_rot(rig.pose.bones["thigh.L"], rx=-100, rz=splay)
    world_rot(rig.pose.bones["shin.L"], rx=16)
    world_rot(rig.pose.bones["foot.L"], rx=toe_up)
    world_rot(rig.pose.bones["thigh.R"], rx=-100, rz=-splay)
    world_rot(rig.pose.bones["shin.R"], rx=16)
    world_rot(rig.pose.bones["foot.R"], rx=toe_up)
    torso(lean, -1.0)
    arm("L", arms_lower, swing=arm_swing, twist=arm_twist)
    arm("R", arms_lower, swing=arm_swing, twist=arm_twist)


VARIANTS = [
    ("run_lower55_t90", lambda: run_variant(55, 90)),
    ("run_lower60_t90", lambda: run_variant(60, 90)),
    ("run_lower55_t45", lambda: run_variant(55, 45)),
    ("teddy_hands_hips", lambda: teddy(64, 6, 90, 16)),
    ("teddy_hands_thigh", lambda: teddy(78, -30, 60, 16)),
    ("teddy_v24", lambda: teddy(64, 6, 90, 24)),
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

T = math.pi / 4.0
for name, fn in VARIANTS:
    clear_pose()
    fn()
    bpy.context.view_layer.update()
    for view, angle in (("front", 0), ("side", 90), ("q34", 35)):
        rig.rotation_euler = (0.0, 0.0, math.radians(angle))
        scene.render.filepath = os.path.join(OUT, f"{name}_{view}.png")
        bpy.ops.render.render(write_still=True)
        print("POSE", name, view)

rig.rotation_euler = (0.0, 0.0, 0.0)
print("DONE")
