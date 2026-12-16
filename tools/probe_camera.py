import bpy
s = bpy.context.scene
c = s.camera
print("CAM", c.name, c.type, c.data.type, tuple(round(v,3) for v in c.location),
      tuple(round(v,3) for v in c.rotation_euler), c.data.lens if c.data.type=='PERSP' else "")
print("RES", s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage)
print("ENGINE", s.render.engine)
for o in bpy.data.objects:
    if o.type == "CAMERA":
        print("OBJ", o.name, tuple(round(v,3) for v in o.location))
print("CONSTRAINTS", [(o.name, [c.type for c in o.constraints]) for o in bpy.data.objects if o.constraints])
