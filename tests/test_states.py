import unittest

from zoro_pet.states import StateMachine


class StateMachineTest(unittest.TestCase):
    def setUp(self):
        self.machine = StateMachine({
            "idle": ["i0", "i1", "i2"],
            "talk": ["t0", "t1"],
        })

    def test_defaults_to_idle(self):
        self.assertEqual(self.machine.current, "idle")
        self.assertEqual(self.machine.frame(), "i0")

    def test_advance_loops(self):
        self.machine.advance()
        self.assertEqual(self.machine.frame(), "i1")
        self.machine.advance()
        self.machine.advance()
        self.assertEqual(self.machine.frame(), "i0")

    def test_switch_resets_position(self):
        self.machine.advance()
        self.assertTrue(self.machine.set_state("talk"))
        self.assertEqual(self.machine.frame(), "t0")
        self.machine.advance()
        self.assertTrue(self.machine.set_state("idle"))
        self.assertEqual(self.machine.frame(), "i0")

    def test_same_state_is_not_reset(self):
        self.machine.advance()
        self.assertFalse(self.machine.set_state("idle"))
        self.assertEqual(self.machine.frame(), "i1")

    def test_unknown_state_is_ignored(self):
        self.assertFalse(self.machine.set_state("dance"))
        self.assertEqual(self.machine.current, "idle")

    def test_empty_frames_rejected(self):
        with self.assertRaises(ValueError):
            StateMachine({"idle": []})


if __name__ == "__main__":
    unittest.main()
