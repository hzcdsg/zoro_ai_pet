import unittest

from zoro_pet.random_actions import RandomPlayer


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class PickFirst:
    def choice(self, seq):
        return seq[0]


class RandomPlayerTest(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.player = RandomPlayer(names=("wave", "nod", "sit"), interval=10.0,
                                   clock=self.clock, rng=PickFirst())

    def test_disabled_returns_nothing(self):
        self.player.set_enabled(False)
        self.clock.now = 100.0
        self.assertIsNone(self.player.tick())

    def test_fires_after_interval(self):
        self.clock.now = 9.99
        self.assertIsNone(self.player.tick())
        self.clock.now = 10.0
        self.assertEqual(self.player.tick(), "wave")

    def test_never_repeats_previous_action(self):
        self.clock.now = 10.0
        self.assertEqual(self.player.tick(), "wave")
        self.clock.now = 20.0
        self.assertEqual(self.player.tick(), "nod")
        self.clock.now = 30.0
        self.assertEqual(self.player.tick(), "wave")

    def test_busy_postpones_to_next_interval(self):
        self.clock.now = 10.0
        self.assertIsNone(self.player.tick(busy=True))
        self.clock.now = 10.5
        self.assertIsNone(self.player.tick())
        self.clock.now = 20.0
        self.assertEqual(self.player.tick(), "wave")

    def test_reset_restarts_countdown(self):
        self.clock.now = 5.0
        self.player.reset()
        self.clock.now = 14.9
        self.assertIsNone(self.player.tick())
        self.clock.now = 15.0
        self.assertEqual(self.player.tick(), "wave")

    def test_reenable_waits_full_interval(self):
        self.player.set_enabled(False)
        self.clock.now = 200.0
        self.player.set_enabled(True)
        self.clock.now = 209.0
        self.assertIsNone(self.player.tick())
        self.clock.now = 210.0
        self.assertEqual(self.player.tick(), "wave")


if __name__ == "__main__":
    unittest.main()
