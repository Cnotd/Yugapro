"""Public health, stats, and pose-standard routes."""

from __future__ import annotations

from config.settings import POSE_NAME_ALIASES, WEB_POSES
from src import __version__
from flask import Blueprint, current_app, jsonify


system_bp = Blueprint("system", __name__)


@system_bp.get("/health")
def health_check():
    context = current_app.config["YOGA_CONTEXT"]
    return jsonify(
        {
            "service": "yoga-assessment-api",
            "status": "ok",
            "version": __version__,
            "backend": "Python Flask",
            "test_mode": context.test_mode,
            "keep_uploads": context.keep_uploads and not context.test_mode,
            "feedback": "test_mode" if context.test_mode else context.assessment_pipeline.feedback,
        }
    )


@system_bp.get("/stats")
def public_stats():
    context = current_app.config["YOGA_CONTEXT"]
    stats = context.db.get_system_overview()
    return jsonify(
        {
            "total_assessments": stats.get("total_assessments", 0),
            "total_users": stats.get("total_users", 0),
            "avg_score": stats.get("average_score", 0),
            "pose_types": len(WEB_POSES),
        }
    )


@system_bp.get("/pose/standards")
def get_pose_standards():
    rows = []
    for index, (cn, standard) in enumerate(WEB_POSES.items(), start=1):
        name = next(alias for alias, target in POSE_NAME_ALIASES.items() if target == cn)
        rows.append({
            "id": index,
            "pose_name": name,
            "pose_name_cn": cn,
            "angles": standard["angles"],
            "description": standard["description"],
            "difficulty_level": "初级" if cn == "下犬式" else "中级",
        })
    return jsonify(rows)


@system_bp.get("/demo")
def demo():
    """Run the same angle/statistics/rule path on synthetic, normalized points."""
    from flask import request
    from src.services.assessment_pipeline import measure, rule_result

    try:
        bend = int(request.args.get("bend", "4"))
    except ValueError:
        return jsonify(error="bend must be an integer"), 400
    if not 0 <= bend <= 12:
        return jsonify(error="bend must be between 0 and 12"), 400
    sequence = []
    for i in range(12):
        points = []
        for side in (0, 1):
            joints = {15: (.08, .80), 13: (.20, .66), 11: (.32, .52),
                      23: (.52, .28), 25: (.72 - bend / 100, .53), 27: (.92, .8)}
            for joint, (x, y) in joints.items():
                points.append({"id": joint + side, "x": x + side * .02,
                               "y": y + .002 * (i % 3)})
        sequence.append(points)
    stats, stability = measure(sequence)
    result = rule_result(stats, stability, "下犬式", WEB_POSES["下犬式"])
    return jsonify(**result, points=sequence[0], synthetic=True, frame_count=len(sequence), pose_name="Downward Dog")
