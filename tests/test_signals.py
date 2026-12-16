import time
import unittest

from zoro_pet.signals import TalkBeacon, TalkSignal, send_talk


def wait_for(predicate, timeout=2.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.01)
    return False


class TalkSignalTest(unittest.TestCase):
    def test_receives_talk_and_idle(self):
        sig = TalkSignal(port=0, timeout=1.0)
        try:
            if sig.sock is None:
                self.skipTest("UDP 端口不可用")
            self.assertFalse(sig.active())
            send_talk(True, sig.port)
            self.assertTrue(wait_for(sig.active))
            send_talk(False, sig.port)
            self.assertTrue(wait_for(lambda: not sig.active()))
        finally:
            sig.close()

    def test_heartbeat_times_out(self):
        sig = TalkSignal(port=0, timeout=0.25)
        try:
            if sig.sock is None:
                self.skipTest("UDP 端口不可用")
            send_talk(True, sig.port)
            self.assertTrue(wait_for(sig.active))
            time.sleep(0.4)
            self.assertFalse(sig.active())
        finally:
            sig.close()

    def test_beacon_keeps_signal_alive(self):
        sig = TalkSignal(port=0, timeout=0.8)
        beacon = None
        try:
            if sig.sock is None:
                self.skipTest("UDP 端口不可用")
            beacon = TalkBeacon(port=sig.port, interval=0.1)
            beacon.set(True)
            self.assertTrue(wait_for(sig.active))
            time.sleep(0.5)  # 超过单次心跳也应仍存活
            self.assertTrue(sig.active())
            beacon.set(False)
            self.assertTrue(wait_for(lambda: not sig.active()))
        finally:
            if beacon is not None:
                beacon.close()
            sig.close()


if __name__ == "__main__":
    unittest.main()
