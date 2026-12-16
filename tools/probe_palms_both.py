import bpy
from mathutils import Vector
rig = bpy.data.objects["ZoroRig"]
scene = bpy.context.scene
rig.animation_data.action = bpy.data.actions["Run"]
for frame in (0, 6, 18):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    for side in ("L", "R"):
        hand = rig.pose.bones["hand." + side]
        d = hand.matrix.to_3x3() @ hand.bone.matrix_local.to_3x3().inverted()
        palm = (d @ Vector((0, -1, 0))).normalized()
        thumb = (d @ Vector((0, 0, 1))).normalized()
        print(f"f{frame:03d} {side} palm=({palm.x:+.2f},{palm.y:+.2f},{palm.z:+.2f}) thumb=({thumb.x:+.2f},{thumb.y:+.2f},{thumb.z:+.2f})")
