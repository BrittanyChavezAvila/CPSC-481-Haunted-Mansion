"""The explorer. One successful keypress is one turn."""


class Player:
    REQUIRED_ARTIFACTS = 3

    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.dx = 0
        self.dy = 0
        self.collected = 0

    @property
    def pos(self):
        return (self.x, self.y)

    def face(self, dx, dy):
        self.dx = dx
        self.dy = dy

    def exit_unlocked(self):
        return self.collected >= self.REQUIRED_ARTIFACTS
