"""Low-res 6s run preview frames for a GIF (not the pet asset batch)."""
import bpy
import os

OUT = r"D:\pydemo\zoro_ai_pet\docs\preview_new\run6_gif"
rig = bpy.data.objects["ZoroRig"]
scene = bpy.context.scene
rig.animation_data.action = bpy.data.actions["Run"]
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 8
scene.render.film_transparent = True
scene.render.resolution_x = 300
scene.render.resolution_y = 375
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.image_settings.compression = 40
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.frame_start = 0
scene.frame_end = 143
scene.render.filepath = os.path.join(OUT, "pet_")
bpy.ops.render.render(animation=True)
print("DONE")
