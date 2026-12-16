import bpy
rig = bpy.data.objects["ZoroRig"]
ad = rig.animation_data
print("ACTIVE", ad.action.name if ad.action else None, "frame", bpy.context.scene.frame_current)
print("TRACKS", [(t.name, [s.name for s in t.strips], t.mute) for t in ad.nla_tracks])
print("TEXTS", [t.name for t in bpy.data.texts])
for t in bpy.data.texts:
    if t.name == "动作说明":
        print("NOTES\n" + t.as_string())
print("ACTIONS", [(a.name, tuple(a.frame_range)) for a in bpy.data.actions])
