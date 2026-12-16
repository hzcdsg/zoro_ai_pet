"""Save the base-colour texture to docs so it can be inspected outside Blender."""
import bpy
import os

obj = bpy.data.objects["Zoro"]
mat = obj.active_material
img = None
for nd in mat.node_tree.nodes:
    if nd.type == "TEX_IMAGE" and nd.image and nd.image.size[0] == 4096 and "Normal" not in nd.image.name:
        if img is None:
            img = nd.image
out = r"D:\pydemo\zoro_ai_pet\docs\preview_new\tex"
os.makedirs(out, exist_ok=True)
img.filepath_raw = os.path.join(out, "base.png")
img.file_format = "PNG"
img.save()
print("SAVED", img.size[:])
