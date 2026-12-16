"""Render the run arm at several palm rolls to find a crease-free silhouette.

Twist=0 keeps the hand exactly collinear with the arm, i.e. the same round tube
as the rest/T-pose arm the user pointed at. The other rolls are compared at the
same run phase so the wrist silhouette can be judged side by side.
"""
import bpy
import json
import math
import os
from mathutils import Quaternion, Vector
from bpy_extras.object_utils import world_to_camera_view

OUT = r"D:\pydemo\zoro_ai_pet\docs\preview_new\roll_compare"
os.makedirs(OUT, exist_ok=True)
rig = bpy.data.objects["ZoroRig"]
scene = bpy.context.scene
cam = scene.camera

scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 8
scene.render.film_transparent = True
scene.render.resolution_x = 1800
scene.render.resolution_y = 2250
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
cam.data.type = "ORTHO"
print("ORTHO", cam.data.ortho_scale)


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


def snap(tag, twist):
    bpy.context.view_layer.update()
    crops = {}
    for side in ("L", "R"):
        wrist = rig.pose.bones["hand." + side].head.copy()
        crops[side] = pixel_of(wrist)
    scene.render.filepath = os.path.join(OUT, f"{tag}.png")
    bpy.ops.render.render(write_still=True)
    print("SHOT", tag, crops)
    return {tag: {"twist": twist, "crops": crops}}


rig.animation_data.action = None
meta = {}

clear_pose()
snap_at = snap("rest", 0)
meta.update(snap_at)

for frame in (0, 6):
    t = 2.0 * math.pi * frame / 144
    for twist in (0.0, -45.0, -90.0, -120.0, 90.0, 180.0):
        clear_pose()
        s = run_body(t)
        arm_pose("L", 58 + 8.0 * s, swing=-15.0 + 35.0 * s, twist=twist)
        arm_pose("R", 58 - 8.0 * s, swing=-15.0 - 35.0 * s, twist=twist)
        tag = f"f{frame:03d}_t{int(twist):+04d}"
        meta.update(snap(tag, twist))

with open(os.path.join(OUT, "crops.json"), "w") as fh:
    json.dump(meta, fh, indent=2)
print("DONE")
