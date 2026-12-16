import bpy, sys

print("=" * 70)
print("FILE:", bpy.data.filepath)
print("=" * 70)

print("\n--- OBJECTS ---")
for ob in bpy.data.objects:
    parent = ob.parent.name if ob.parent else None
    mods = [(m.type, getattr(m, "object", None).name if getattr(m, "object", None) else None) for m in ob.modifiers]
    info = ""
    if ob.type == 'MESH':
        info = "verts=%d groups=%s" % (len(ob.data.vertices), [g.name for g in ob.vertex_groups])
    print("%-28s type=%-9s parent=%-16s mods=%s %s" % (ob.name, ob.type, parent, mods, info))

print("\n--- ARMATURES ---")
for arm in bpy.data.armatures:
    print("armature:", arm.name, "bones:", len(arm.bones))
    for b in arm.bones:
        if any(k in b.name for k in ("arm", "hand", "shoulder", "clavicle", "finger", "thumb", "wrist", "spine", "chest")):
            print("   %-22s parent=%-20s head=%s tail=%s roll=%s" % (
                b.name,
                b.parent.name if b.parent else None,
                tuple(round(v, 3) for v in b.head_local),
                tuple(round(v, 3) for v in b.tail_local),
                round(b.matrix_local.to_euler().y, 3),
            ))

print("\n--- ACTIONS ---")
for a in bpy.data.actions:
    print("action:", a.name, "frames:", tuple(round(v, 1) for v in a.frame_range), "fcurves:", len(a.fcurves))

print("\n--- MATERIALS ---")
for m in bpy.data.materials:
    print("mat:", m.name)
