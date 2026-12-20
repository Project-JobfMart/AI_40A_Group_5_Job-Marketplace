from flask import g, jsonify, request

from app.auth import role_required
from app.controllers.matching_controller import MatchingController


@role_required("seeker")
def api_skill_guidance():
    mode = request.args.get("mode", "hybrid")
    if mode not in {"rules", "semantic", "hybrid"}:
        mode = "hybrid"

    ctrl = MatchingController(g.db)
    return jsonify(
        ctrl.get_skill_guidance_for_seeker(
            int(g.current_user["id"]),
            mode=mode,
        )
    )


