"""把各状态的 PNG 序列转成 UpdateLayeredWindow 需要的预乘 alpha BGRA 缓冲。"""
from pathlib import Path

import numpy as np
from PIL import Image

from .config import FRAMES_DIR, SCALE, STATES, TURNTABLE_DIR


def _buffers_from_paths(paths, scale):
    buffers = []
    size = None
    for path in paths:
        im = Image.open(path).convert("RGBA")
        if size is None:
            size = (int(im.width * scale), int(im.height * scale))
        elif (int(im.width * scale), int(im.height * scale)) != size:
            raise ValueError(f"{path.name} 的分辨率与其他帧不一致")
        im = im.resize(size, Image.LANCZOS)
        arr = np.asarray(im.convert("RGBa"))  # RGBa = 预乘 alpha
        buffers.append(np.ascontiguousarray(arr[..., [2, 1, 0, 3]]).tobytes())
    return buffers, size


def load_frames(frames_dir, scale=SCALE):
    files = sorted(Path(frames_dir).glob("pet_*.png"))
    if not files:
        raise FileNotFoundError(
            f"{frames_dir} 下没有 pet_*.png，先运行 tools/animate_render.py 渲染帧"
        )
    return _buffers_from_paths(files, scale)


def load_states(states_dir=FRAMES_DIR, scale=SCALE, states=STATES):
    result = {}
    size = None
    for state in states:
        frames, frame_size = load_frames(Path(states_dir) / state, scale)
        if size is None:
            size = frame_size
        elif frame_size != size:
            raise ValueError(f"状态 {state} 的帧尺寸 {frame_size} 与其他状态不一致")
        result[state] = frames
    return result, size


def load_turntable(turntable_dir=TURNTABLE_DIR, scale=SCALE):
    files = sorted(Path(turntable_dir).glob("angle_*.png"))
    if not files:
        raise FileNotFoundError(
            f"{turntable_dir} 下没有 angle_*.png，先运行 tools/animate_render.py 渲染转台"
        )
    return _buffers_from_paths(files, scale)
