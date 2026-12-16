"""多状态逐帧动画的播放状态机。"""


class StateMachine:
    def __init__(self, states, initial="idle"):
        if not states:
            raise ValueError("没有可播放的动画状态")
        for name, frames in states.items():
            if not frames:
                raise ValueError(f"状态 {name} 没有帧")
        self.states = states
        self.current = initial if initial in states else next(iter(states))
        self.positions = {name: 0 for name in states}

    def set_state(self, name):
        if name not in self.states:
            return False
        if name == self.current:
            return False
        self.current = name
        self.positions[name] = 0
        return True

    def advance(self):
        frames = self.states[self.current]
        self.positions[self.current] = (self.positions[self.current] + 1) % len(frames)

    def frame(self):
        return self.states[self.current][self.positions[self.current]]

    @property
    def count(self):
        return len(self.states[self.current])
