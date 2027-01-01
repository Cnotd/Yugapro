"""Run from the project root with python -m demo.build after installing requirements-web.txt."""
import json
from math import sin, cos, tan, radians, pi
from pathlib import Path
from config.settings import POSE_STANDARDS
from src.services.assessment_pipeline import measure, rule_result


def sample(bend, sway):
    frames = []
    for frame in range(12):
        phase = frame * pi / 6
        hip_x = 398 + sway * 3 * sin(phase)
        hip_y = 102 + sway * 2 * cos(phase)
        t = tan(radians(bend + sway * 1.6 * sin(phase)) / 2)
        knee_x = (hip_x + 662 - (390 - hip_y) * t) / 2
        knee_y = (hip_y + 390 + (662 - hip_x) * t) / 2
        joints = {15: (83, 390), 13: (163, 317), 11: (245, 243),
                  23: (hip_x, hip_y), 25: (knee_x, knee_y), 27: (662, 390)}
        frames.append([dict(id=i + side, x=x / 760, y=y / 760)
                       for side in [0, 1] for i, (x, y) in joints.items()])
    stats, stability = measure(frames)
    result = rule_result(stats, stability, "下犬式", POSE_STANDARDS["下犬式"])
    return [result[key] for key in ("structure_score", "alignment_score", "stability_score")] + [
        round(stats["mean"]["left_" + part], 1) for part in ("knee", "hip", "shoulder")]


if __name__ == "__main__":
    data = [[sample(b, s) for b in range(41)] for s in range(11)]
    Path(__file__).with_name("scores.json").write_text(json.dumps(data, separators=(",", ":")) + "\n")
