"""从渲染帧生成聊天头像、静态预览和 GIF。"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES = os.path.join(ROOT, "assets", "frames")
TURNTABLE = os.path.join(ROOT, "assets", "turntable")
DOCS = os.path.join(ROOT, "docs")
os.makedirs(DOCS, exist_ok=True)


def load(state, index):
    return Image.open(os.path.join(FRAMES, state, f"pet_{index:04d}.png")).convert("RGBA")


def load_angle(angle):
    return Image.open(os.path.join(TURNTABLE, f"angle_{angle:04d}.png")).convert("RGBA")


def head_avatar():
    frame = load("idle", 0)
    bbox = frame.getchannel("A").getbbox()
    w, h = frame.size
    cx = (bbox[0] + bbox[2]) // 2
    size = int(h * 0.46)
    top = max(0, bbox[1] - 6)
    left = max(0, cx - size // 2)
    crop = frame.crop((left, top, min(w, left + size), min(h, top + size)))
    crop.resize((256, 256), Image.LANCZOS).save(os.path.join(DOCS, "avatar.png"))
    print("avatar", crop.size)


def compose(frame, bg=(243, 240, 232, 255)):
    canvas = Image.new("RGBA", frame.size, bg)
    canvas.alpha_composite(frame)
    return canvas.convert("RGB")


def clip_gif(name, count, path, duration=42):
    frames = [compose(load(name, i)).resize((240, 300), Image.LANCZOS)
              for i in range(count)]
    frames[0].save(path, save_all=True, append_images=frames[1:],
                   duration=duration, loop=0, optimize=True)
    print(os.path.basename(path), len(frames))


def previews():
    idle = [load("idle", i) for i in range(72)]
    talk = [load("talk", i) for i in range(48)]
    wave = [load("wave", i) for i in range(72)]
    nod = [load("nod", i) for i in range(48)]
    sit = [load("sit", i) for i in range(96)]
    run = [load("run", i) for i in range(144)]
    smug = [load("smug", i) for i in range(96)]
    turntable = [load_angle(a) for a in range(0, 360, 10)]
    compose(idle[0]).resize((240, 300), Image.LANCZOS).save(
        os.path.join(DOCS, "preview.png"))

    clip_gif("sit", 96, os.path.join(DOCS, "preview_sit.gif"))
    clip_gif("run", 144, os.path.join(DOCS, "preview_run.gif"))
    clip_gif("smug", 96, os.path.join(DOCS, "preview_smug.gif"))

    seq = (idle[::2] + talk + wave + nod + sit + run + smug + turntable)
    small = [compose(frame).resize((240, 300), Image.LANCZOS) for frame in seq]
    small[0].save(os.path.join(DOCS, "preview.gif"), save_all=True,
                  append_images=small[1:], duration=42, loop=0, optimize=True)
    print("gif frames", len(small))


if __name__ == "__main__":
    head_avatar()
    previews()
