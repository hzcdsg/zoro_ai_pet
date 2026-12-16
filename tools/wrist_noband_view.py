"""Diagnostic: delete dark-textured cuff faces in the wrist box, then render."""
import bpy
import bmesh
import os
import numpy as np
from mathutils import Vector

OUT = r"D:\pydemo\zoro_ai_pet\docs\preview_new\wrist_noband"
os.makedirs(OUT, exist_ok=True)

obj = bpy.data.objects["Zoro"]
me = obj.data
mat = obj.active_material
img = None
for nd in mat.node_tree.nodes:
    if nd.type == "TEX_IMAGE" and nd.image and nd.image.size[0] == 4096 and "Normal" not in nd.image.name:
        if img is None:
            img = nd.image
w, h = img.size
buf = np.empty(w * h * 4, dtype=np.float32)
img.pixels.foreach_get(buf)
px = buf.reshape(h, w, 4)

uv_layer = me.uv_layers["UVMap"].data
loops = me.loops
loop_col = np.empty(len(loops), dtype=np.float32)
uv = np.empty(len(loops) * 2, dtype=np.float32)
uv_layer.foreach_get("uv", uv)
uv = uv.reshape(-1, 2)
u = np.clip(uv[:, 0], 0, 0.9999)
v = np.clip(uv[:, 1], 0, 0.9999)
ix = (u * (w - 1)).astype(int)
iy = (v * (h - 1)).astype(int)
loop_lum = px[iy, ix, :3].mean(axis=1)

bm = bmesh.new()
bm.from_mesh(me)
bm.faces.ensure_lookup_table()
kill = []
for f in bm.faces:
    c = f.calc_center_median()
    if not (0.185 < c.x < 0.250 and 0.47 < c.z < 0.63 and -0.09 < c.y < 0.09):
        continue
    vals = [loop_lum[l.index] for l in f.loops]
    if np.mean(vals) < 0.14:
        kill.append(f)
print("KILL faces", len(kill))
bmesh.ops.delete(bm, geom=kill, context="FACES")
bm.to_mesh(me)
bm.free()
me.update()

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 24
scene.render.film_transparent = True
scene.render.resolution_x = 900
scene.render.resolution_y = 900
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"

cam_data = bpy.data.cameras.new("WristCam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = 0.20
cam = bpy.data.objects.new("WristCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
target = Vector((0.30, -0.02, 0.552))
views = {
    "front": Vector((0.30, -1.0, 0.552)),
    "out": Vector((1.30, -0.02, 0.552)),
    "diag": Vector((1.0, -1.0, 0.9)),
    "top": Vector((0.30, -0.02, 1.552)),
}
for name, loc in views.items():
    cam.location = loc
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (target - loc).normalized().to_track_quat("-Z", "Y")
    scene.render.filepath = os.path.join(OUT, f"noband_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("SHOT", name)
print("DONE")
