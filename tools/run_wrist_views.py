"""Run arm close-up from front, both sides and top at two palm rolls."""
import bpy
import math
import os
from mathutils import Quaternion, Vector

OUT = r"D:\pydemo\zoro_ai_pet\docs\preview_new\run_wrist_views"
rig = bpy.data.objects["ZoroRig"]
scene = bpy.context.scene
rig.animation_data.action = None
os.makedirs(OUT, exist_ok=True)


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


def arm_pose(side, lower, swing=0.0, twist=0.0, hand_ry=4.0):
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


rig.rotation_euler = (0.0, 0.0, 0.0)
bpy.context.view_layer.update()
world_rot(rig.pose.bones["spine"], rx=10.0)
world_rot(rig.pose.bones["chest"], rx=4.5)
world_rot(rig.pose.bones["head"], rx=-8.0)

hand = rig.pose.bones["hand.L"]
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 16
scene.render.film_transparent = True
scene.render.resolution_x = 800
scene.render.resolution_y = 800
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"

cam = scene.camera
cam.data.type = "ORTHO"
cam.data.ortho_scale = 0.34

VIEWS = {
    "front": (0.0, "side"),
    "sideL": (90.0, "side"),
    "sideR": (-90.0, "side"),
    "q34": (35.0, "side"),
    "top": (0.0, "top"),
    "back": (180.0, "side"),
}

for twist in (120.0, -120.0):
    clear_pose()
    bpy.context.view_layer.update()
    world_rot(rig.pose.bones["spine"], rx=10.0)
    world_rot(rig.pose.bones["chest"], rx=4.5)
    world_rot(rig.pose.bones["head"], rx=-8.0)
    arm_pose("L", 66.0, swing=20.0, twist=twist)
    arm_pose("R", 50.0, swing=-50.0, twist=twist)
    bpy.context.view_layer.update()
    wrist = rig.pose.bones["hand.L"].head.copy()
    cx, cz = 0.235, wrist.z - 0.03
    for name, (phi_deg, kind) in VIEWS.items():
        phi = math.radians(phi_deg)
        if kind == "top":
            cam.location = (cx, wrist.y, 4.0)
            cam.rotation_euler = (0.0, 0.0, 0.0)
        else:
            cam.location = (cx + 4.0 * math.sin(phi),
                            wrist.y - 4.0 * math.cos(phi), cz)
            cam.rotation_euler = (math.pi / 2, 0.0, phi)
        scene.render.filepath = os.path.join(
            OUT, f"t{int(twist)}_{name}.png")
        bpy.ops.render.render(write_still=True)
        print("POSE", twist, name)
print("DONE")
