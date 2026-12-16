"""把桌面版 PNG 序列压成安卓悬浮窗用的帧。

输出到 android/uni_modules/zoro-float/utssdk/app-android/assets/pet/
以及首页预览、应用图标。源帧是 24fps，这里隔帧取样，手机上按 12fps 播放，时长不变。
"""
import io
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC_FRAMES = ROOT / "assets" / "frames"
SRC_TURN = ROOT / "assets" / "turntable"
OUT = ROOT / "android" / "uni_modules" / "zoro-float" / "utssdk" / "app-android" / "assets" / "pet"
STATIC = ROOT / "android" / "static"
STATIC_PET = STATIC / "pet"
ICONS = ROOT / "android" / "unpackage" / "res" / "icons"
AVATAR = ROOT / "docs" / "avatar.png"

TARGET_W = 400
STATES = ("idle", "talk", "wave", "nod", "sit", "run", "smug")
try:
    LANCZOS = Image.Resampling.LANCZOS
except AttributeError:
    LANCZOS = Image.LANCZOS


def webp_ok():
    probe = Image.new("RGBA", (4, 4), (0, 0, 0, 0))
    buf = io.BytesIO()
    try:
        probe.save(buf, "WEBP", quality=50, method=0)
        return True
    except Exception:
        return False


USE_WEBP = webp_ok()
EXT = "webp" if USE_WEBP else "png"


def save_frame(im, dest):
    if USE_WEBP:
        im.save(dest, "WEBP", quality=68, method=2)
    else:
        im.save(dest, "PNG", optimize=True)


def convert(src, dest, width):
    with Image.open(src) as im:
        rgba = im.convert("RGBA")
        height = max(1, round(rgba.height * width / rgba.width))
        resized = rgba.resize((width, height), LANCZOS)
        dest.parent.mkdir(parents=True, exist_ok=True)
        save_frame(resized, dest)
        return dest.stat().st_size, resized.size


def jobs_for(folder, pattern, dest_dir, step):
    files = sorted(folder.glob(pattern))
    picked = files[::step]
    jobs = []
    for index, src in enumerate(picked):
        jobs.append((src, dest_dir / f"f_{index:03d}.{EXT}", TARGET_W))
    return jobs


def icon(size, dest):
    canvas = Image.new("RGBA", (size, size), (27, 34, 38, 255))
    if AVATAR.exists():
        with Image.open(AVATAR) as av:
            avatar = av.convert("RGBA")
            side = int(size * 0.86)
            avatar.thumbnail((side, side), LANCZOS)
            x = (size - avatar.width) // 2
            y = (size - avatar.height) // 2
            canvas.alpha_composite(avatar, (x, y))
    dest.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(dest, "PNG")


def main():
    if not USE_WEBP:
        print("Pillow 写不出 WebP，改用 PNG")
    jobs = []
    for name in STATES:
        jobs.extend(jobs_for(SRC_FRAMES / name, "pet_*.png", OUT / name, 2))
    jobs.extend(jobs_for(SRC_TURN, "angle_*.png", OUT / "turntable", 1))
    if not jobs:
        raise SystemExit(f"没有找到源帧：{SRC_FRAMES}")

    total = 0
    size = None
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(convert, src, dest, width) for src, dest, width in jobs]
        for future in as_completed(futures):
            nbytes, size = future.result()
            total += nbytes
    print(f"frames {len(jobs)}  {size[0]}x{size[1]}  {total / 1024 / 1024:.1f} MB  -> {OUT}")
    if STATIC_PET.exists():
        shutil.rmtree(STATIC_PET)
    shutil.copytree(OUT, STATIC_PET)
    print(f"copied to {STATIC_PET}")

    STATIC.mkdir(parents=True, exist_ok=True)
    idle0 = sorted((SRC_FRAMES / "idle").glob("pet_*.png"))[0]
    with Image.open(idle0) as im:
        preview = im.convert("RGBA")
        height = round(preview.height * 420 / preview.width)
        preview = preview.resize((420, height), LANCZOS)
        preview.save(STATIC / "preview.png", "PNG")
    if AVATAR.exists():
        with Image.open(AVATAR) as av:
            avatar = av.convert("RGBA")
            avatar.thumbnail((256, 256), LANCZOS)
            avatar.save(STATIC / "avatar.png", "PNG")

    for px in (72, 96, 144, 192):
        icon(px, ICONS / f"{px}x{px}.png")
    print("preview, avatar, icons ok")


if __name__ == "__main__":
    main()
