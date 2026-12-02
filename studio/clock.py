"""Story clock. Film time is contiguous; scene time leaves a gap between shots so keys never interpolate across a cut
(motion blur would smear the first/last frame). Each shot's functions are evaluated PAD frames past both ends."""
from dataclasses import dataclass

GAP, PAD = 6, 2


@dataclass
class Shot:
    name: str
    n: int                 # frames
    film_start: int = 0    # 0-based film frame of the first frame
    scene_start: int = 0   # scene frame of the first frame

    def scene_frames(self, pad=False):
        a, b = (-PAD, self.n + PAD) if pad else (0, self.n)
        return [(lf, self.scene_start + lf) for lf in range(a, b)]


class Timeline:
    def __init__(self, shots, fps=24):
        self.fps, self.shots = fps, []
        film, scene = 0, 1 + PAD
        for name, n in shots:
            self.shots.append(Shot(name, n, film, scene))
            film += n
            scene += n + GAP
        self.film_frames, self.scene_end = film, scene

    def __getitem__(self, name):
        return next(s for s in self.shots if s.name == name)

    def render_list(self):
        """[(film_frame, scene_frame)] for every frame of the film, in order."""
        return [(s.film_start + lf, sf) for s in self.shots for lf, sf in s.scene_frames()]
