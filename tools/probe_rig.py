import bpy
rig = bpy.data.objects["ZoroRig"]
for n in ("upper_arm.L","hand.L","upper_arm.R","hand.R","hips","thigh.L","shin.L","foot.L"):
    b = rig.data.bones[n]
    print(n, "head", tuple(round(v,3) for v in b.head_local), "tail", tuple(round(v,3) for v in b.tail_local), "matrixY", tuple(round(v,3) for v in b.matrix_local.to_3x3().col[1]))
print("scene", bpy.context.scene.name)
cam = bpy.data.objects.get("Camera")
print("camera", tuple(round(v,3) for v in cam.location), "rot", tuple(round(v,2) for v in cam.rotation_euler))
for ob in bpy.data.objects:
    if ob.type == 'MESH':
        print("mesh", ob.name, "verts", len(ob.data.vertices), "mods", [m.type for m in ob.modifiers], "groups", [g.name for g in ob.vertex_groups][:20])
