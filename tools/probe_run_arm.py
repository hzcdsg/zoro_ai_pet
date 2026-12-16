"""Print upper-arm vs hand world directions in the run pose."""
import bpy
import math

rig = bpy.data.objects["ZoroRig"]
scene = bpy.context.scene
rig.animation_data.action = bpy.data.actions["Run"]
for frame in (0, 6, 12, 18, 24, 30, 36, 42):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    for side in ("L", "R"):
        ua = rig.pose.bones["upper_arm." + side]
        h = rig.pose.bones["hand." + side]
        ua_v = (ua.tail - ua.head).normalized()
        h_v = (h.tail - h.head).normalized()
        ang = math.degrees(ua_v.angle(h_v))
        print(f"f{frame:02d} {side} arm=({ua_v.x:+.2f},{ua_v.y:+.2f},{ua_v.z:+.2f}) "
              f"hand=({h_v.x:+.2f},{h_v.y:+.2f},{h_v.z:+.2f}) angle={ang:.2f}")
    # bone head coords
    ua = rig.pose.bones["upper_arm.L"]
    h = rig.pose.bones["hand.L"]
    print(f"   L joint upper_head={tuple(round(v,3) for v in ua.head)} "
          f"wrist={tuple(round(v,3) for v in h.head)} "
          f"hand_tip={tuple(round(v,3) for v in h.tail)}")
