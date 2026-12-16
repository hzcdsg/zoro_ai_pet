"""空闲时按固定间隔随机挑选一次性动作。"""
import random
import time

from .config import RANDOM_ACTIONS, RANDOM_INTERVAL


class RandomPlayer:
    """每 interval 秒返回一个动作名；忙、暂停或关闭时返回 None。

    busy 期间如果已经到点，会把下一次往后推一个间隔，避免说话/拖动结束后
    立刻叠一个动作。
    """

    def __init__(self, names=RANDOM_ACTIONS, interval=RANDOM_INTERVAL,
                 enabled=True, clock=time.monotonic, rng=None):
        self.names = tuple(names)
        self.interval = float(interval)
        self.clock = clock
        self.rng = rng or random.Random()
        self.last = None
        self.enabled = bool(enabled)
        self.next_at = self.clock() + self.interval if self.enabled else None

    def set_enabled(self, enabled):
        self.enabled = bool(enabled)
        self.next_at = self.clock() + self.interval if self.enabled else None

    def reset(self):
        if self.enabled:
            self.next_at = self.clock() + self.interval

    def tick(self, busy=False):
        if not self.enabled or not self.names:
            return None
        now = self.clock()
        if busy:
            if now >= self.next_at:
                self.next_at = now + self.interval
            return None
        if now < self.next_at:
            return None
        choices = [n for n in self.names if n != self.last] or list(self.names)
        name = self.rng.choice(choices)
        self.last = name
        self.next_at = now + self.interval
        return name
