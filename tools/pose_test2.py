"""Render quick variants for run arm swing / palm twist and seated poses.

Run: blender -b D:/pydemo/zoro_rigged.blend --factory-startup --python tools/pose_test2.py
"""
import bpy
import math
import os
from mathutils import Quaternion, Vector

PROJECT = r"D:\pydemo\zoro_ai_pet"
OUT = os.path.join(PROJECT, "docs", "preview_new", "pose_test2")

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
    """lower: degrees down from T-pose; swing: +back / -forward; twist: palm roll."""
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


def torso(lean=0.0, head_rx=0.0, head_rz=0.0):
    world_rot(rig.pose.bones["spine"], rx=lean)
    world_rot(rig.pose.bones["chest"], rx=lean * 0.55)
    world_rot(rig.pose.bones["neck"], rx=-lean * 0.35 + head_rx * 0.35)
    world_rot(rig.pose.bones["head"], rx=-lean * 0.4 + head_rx, rz=head_rz)


def run_variant(twist, lower=74.0, swing_amp=32.0, hand_ry=0.0):
    s = math.sin(2 * t_ref)
    world_move(rig.pose.bones["hips"], z=-0.012 + 0.012 * math.cos(4 * t_ref))
    world_rot(rig.pose.bones["hips"], rz=-6.0 * s, ry=2.0 * s)
    world_rot(rig.pose.bones["spine"], rx=9.0, rz=2.5 * s)
    world_rot(rig.pose.bones["chest"], rx=4.0, rz=4.0 * s)
    world_rot(rig.pose.bones["neck"], rx=-4.0)
    world_rot(rig.pose.bones["head"], rx=-7.0, ry=-1.5 * s, rz=2.0 * s)
    world_rot(rig.pose.bones["thigh.L"], rx=2.0 - 38.0 * s, ry=-3.0)
    world_rot(rig.pose.bones["shin.L"], rx=8.0 + 48.0 * max(0.0, -math.sin(2 * t_ref + 0.6)))
    world_rot(rig.pose.bones["foot.L"], rx=-4.0)
    world_rot(rig.pose.bones["thigh.R"], rx=2.0 + 38.0 * s, ry=3.0)
    world_rot(rig.pose.bones["shin.R"], rx=8.0 + 48.0 * max(0.0, -math.sin(2 * t_ref + math.pi + 0.6)))
    world_rot(rig.pose.bones["foot.R"], rx=-4.0)
    arm("L", lower, swing=+swing_amp * s, twist=twist, inward=0.0)
    arm("R", lower, swing=-swing_amp * s, twist=twist, inward=0.0)


def sit_crossed(arms_lower=78.0):
    world_move(rig.pose.bones["hips"], y=0.02, z=-0.215)
    world_rot(rig.pose.bones["hips"], rz=0.0)
    world_rot(rig.pose.bones["thigh.L"], rx=-85, rz=45)
    world_rot(rig.pose.bones["shin.L"], rx=115, ry=-12)
    world_rot(rig.pose.bones["foot.L"], rx=6)
    world_rot(rig.pose.bones["thigh.R"], rx=-85, rz=-45)
    world_rot(rig.pose.bones["shin.R"], rx=115, ry=12)
    world_rot(rig.pose.bones["foot.R"], rx=6)
    world_rot(rig.pose.bones["spine"], rx=2.0)
    world_rot(rig.pose.bones["chest"], rx=1.5)
    world_rot(rig.pose.bones["neck"], rx=-0.5)
    world_rot(rig.pose.bones["head"], rx=-2.0)
    arm("L", arms_lower, swing=10, twist=0)
    arm("R", arms_lower, swing=10, twist=0)


def sit_legs_out(arms_lower=70.0):
    world_move(rig.pose.bones["hips"], y=0.02, z=-0.235)
    world_rot(rig.pose.bones["thigh.L"], rx=-96, rz=10)
    world_rot(rig.pose.bones["shin.L"], rx=12)
    world_rot(rig.pose.bones["foot.L"], rx=-55)
    world_rot(rig.pose.bones["thigh.R"], rx=-96, rz=-10)
    world_rot(rig.pose.bones["shin.R"], rx=12)
    world_rot(rig.pose.bones["foot.R"], rx=-55)
    world_rot(rig.pose.bones["spine"], rx=1.0)
    world_rot(rig.pose.bones["chest"], rx=1.0)
    world_rot(rig.pose.bones["head"], rx=-2.0)
    arm("L", arms_lower, swing=18, twist=0, inward=-8)
    arm("R", arms_lower, swing=18, twist=0, inward=-8)


def sit_knees_up(arms_lower=84.0):
    world_move(rig.pose.bones["hips"], y=0.04, z=-0.2)
    world_rot(rig.pose.bones["thigh.L"], rx=-100, rz=18)
    world_rot(rig.pose.bones["shin.L"], rx=100)
    world_rot(rig.pose.bones["foot.L"], rx=2)
    world_rot(rig.pose.bones["thigh.R"], rx=-100, rz=-18)
    world_rot(rig.pose.bones["shin.R"], rx=100)
    world_rot(rig.pose.bones["foot.R"], rx=2)
    world_rot(rig.pose.bones["spine"], rx=3.0)
    world_rot(rig.pose.bones["chest"], rx=2.0)
    world_rot(rig.pose.bones["head"], rx=-3.0)
    arm("L", arms_lower, swing=-22, twist=70, inward=6)
    arm("R", arms_lower, swing=-22, twist=70, inward=6)


VARIANTS = [
    ("run_twistL90", lambda: run_variant(90)),
    ("run_twistL60", lambda: run_variant(60)),
    ("run_twistR90", lambda: run_variant(-90)),
    ("sit_crossed", sit_crossed),
    ("sit_legsout", sit_legs_out),
    ("sit_kneesup", sit_knees_up),
]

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

t_ref = math.pi / 4.0  # left leg forward, left arm back
for name, fn in VARIANTS:
    clear_pose()
    fn()
    bpy.context.view_layer.update()
    for tag, bone in (("handL", "hand.L"), ("footL", "foot.L"), ("hips", "hips")):
        pb = rig.pose.bones[bone]
        h = rig.matrix_world @ pb.head
        tl = rig.matrix_world @ pb.tail
        print("POS", name, tag, tuple(round(v, 3) for v in h),
              tuple(round(v, 3) for v in tl))
    for view, angle in (("front", 0), ("side", 90), ("q34", 35)):
        rig.rotation_euler = (0.0, 0.0, math.radians(angle))
        scene.render.filepath = os.path.join(OUT, f"{name}_{view}.png")
        bpy.ops.render.render(write_still=True)
        print("POSE", name, view)

rig.rotation_euler = (0.0, 0.0, 0.0)
print("DONE")
