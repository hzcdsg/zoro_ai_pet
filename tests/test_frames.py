import tempfile
import unittest
from pathlib import Path

from PIL import Image

from zoro_pet.config import STATES
from zoro_pet.frames import load_frames, load_states, load_turntable


def make_png(path, color, size=(4, 4)):
    Image.new("RGBA", size, color).save(path)


class FramesTest(unittest.TestCase):
    def test_premultiplied_bgra(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            make_png(folder / "pet_0000.png", (255, 0, 0, 128))
            make_png(folder / "pet_0001.png", (0, 255, 0, 255))
            buffers, size = load_frames(folder, scale=1.0)
        self.assertEqual(size, (4, 4))
        self.assertEqual(len(buffers), 2)
        self.assertEqual(len(buffers[0]), 4 * 4 * 4)
        # 50% 红的预乘 BGRA
        self.assertEqual(buffers[0][:4], bytes([0, 0, 128, 128]))
        # 不透明绿的 BGRA
        self.assertEqual(buffers[1][:4], bytes([0, 255, 0, 255]))

    def test_scale_and_sorting(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            make_png(folder / "pet_0001.png", (0, 0, 255, 255), size=(10, 20))
            make_png(folder / "pet_0000.png", (255, 0, 0, 255), size=(10, 20))
            buffers, size = load_frames(folder, scale=0.5)
        self.assertEqual(size, (5, 10))
        self.assertEqual(buffers[0][:4], bytes([0, 0, 255, 255]))   # pet_0000 红
        self.assertEqual(buffers[1][:4], bytes([255, 0, 0, 255]))   # pet_0001 蓝

    def test_empty_folder_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                load_frames(Path(tmp))

    def test_size_mismatch_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            make_png(folder / "pet_0000.png", (1, 2, 3, 255), size=(4, 4))
            make_png(folder / "pet_0001.png", (1, 2, 3, 255), size=(2, 2))
            with self.assertRaises(ValueError):
                load_frames(folder)

    def test_load_states_requires_every_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for state in STATES:
                (root / state).mkdir()
                make_png(root / state / "pet_0000.png", (255, 255, 255, 255), size=(6, 8))
            states, size = load_states(root, scale=1.0)
            self.assertEqual(set(states), set(STATES))
            self.assertEqual(size, (6, 8))

            (root / "talk" / "pet_0000.png").unlink()
            with self.assertRaises(FileNotFoundError):
                load_states(root, scale=1.0)

    def test_load_turntable_sorted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_png(root / "angle_0010.png", (0, 0, 255, 255), size=(10, 20))
            make_png(root / "angle_0000.png", (255, 0, 0, 255), size=(10, 20))
            buffers, size = load_turntable(root, scale=0.5)
        self.assertEqual(size, (5, 10))
        self.assertEqual(len(buffers), 2)
        self.assertEqual(buffers[0][:4], bytes([0, 0, 255, 255]))   # angle_0000 红
        self.assertEqual(buffers[1][:4], bytes([255, 0, 0, 255]))   # angle_0010 蓝

    def test_load_turntable_missing_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                load_turntable(Path(tmp))


if __name__ == "__main__":
    unittest.main()
