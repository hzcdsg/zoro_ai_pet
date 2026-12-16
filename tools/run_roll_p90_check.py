"""Verify the +90 degree palm-inward roll across a full run cycle.

Renders one 2 s cycle at 1440x1800 and records wrist screen positions so the
crops can be assembled outside Blender.
"""
import bpy
import json
import math
import os
from mathutils import Quaternion, Vector
from bpy_extras.object_utils import world_to_camera_view

OUT = r"D:\pydemo\zoro_ai_pet\docs\preview_new\roll90"
os.makedirs(OUT, exist_ok=True)
rig = bpy.data.objects["ZoroRig"]
scene = bpy.context.scene
cam = scene.camera

scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 12
scene.render.film_transparent = True
scene.render.resolution_x = 1440
scene.render.resolution_y = 1800
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"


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


def arm_pose(side, lower, swing=0.0, twist=0.0, hand_ry=0.0):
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
    world_rot(rig.pose.bones["hand." + side], ry=hand_ry * s)


def run_body(t):
    p = 3.0 * t
    s = math.sin(2 * p)
    thigh_l = 2.0 - 44.0 * s
    thigh_r = 2.0 + 44.0 * s
    shin_l = 8.0 + 55.0 * max(0.0, -math.sin(2 * p + 0.6))
    shin_r = 8.0 + 55.0 * max(0.0, -math.sin(2 * p + math.pi + 0.6))
    world_move(rig.pose.bones["hips"], z=-0.018 + 0.018 * math.cos(4 * p))
    world_rot(rig.pose.bones["hips"], rz=-7.0 * s, ry=2.5 * s)
    world_rot(rig.pose.bones["spine"], rx=10.0 + 1.2 * math.sin(4 * p), rz=2.5 * s)
    world_rot(rig.pose.bones["chest"], rx=4.5 + 1.2 * math.sin(4 * p + 0.3), rz=4.5 * s)
    world_rot(rig.pose.bones["neck"], rx=-4.5)
    world_rot(rig.pose.bones["head"], rx=-8.0 - 1.5 * math.sin(4 * p),
              ry=-1.5 * s, rz=2.0 * s)
    world_rot(rig.pose.bones["thigh.L"], rx=thigh_l, ry=-3.0)
    world_rot(rig.pose.bones["shin.L"], rx=shin_l)
    world_rot(rig.pose.bones["foot.L"],
              rx=max(-15.0, min(8.0, -0.30 * (thigh_l + shin_l))))
    world_rot(rig.pose.bones["thigh.R"], rx=thigh_r, ry=3.0)
    world_rot(rig.pose.bones["shin.R"], rx=shin_r)
    world_rot(rig.pose.bones["foot.R"],
              rx=max(-15.0, min(8.0, -0.30 * (thigh_r + shin_r))))
    return s


def pixel_of(world_pt):
    co = world_to_camera_view(scene, cam, world_pt)
    return [co.x * scene.render.resolution_x,
            (1.0 - co.y) * scene.render.resolution_y]


rig.animation_data.action = None
meta = {}
for frame in (0, 6, 12, 18, 24, 30, 36, 42):
    clear_pose()
    bpy.context.view_layer.update()
    t = 2.0 * math.pi * frame / 144
    s = run_body(t)
    arm_pose("L", 58 + 8.0 * s, swing=-15.0 + 35.0 * s, twist=+90.0)
    arm_pose("R", 58 - 8.0 * s, swing=-15.0 - 35.0 * s, twist=+90.0)
    bpy.context.view_layer.update()
    tag = f"f{frame:03d}"
    meta[tag] = {side: pixel_of(rig.pose.bones["hand." + side].head.copy())
                 for side in ("L", "R")}
    scene.render.filepath = os.path.join(OUT, tag + ".png")
    bpy.ops.render.render(write_still=True)
    print("SHOT", tag, meta[tag])

with open(os.path.join(OUT, "crops.json"), "w") as fh:
    json.dump(meta, fh)
print("DONE")
