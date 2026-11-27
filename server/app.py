"""Flask 应用工厂与 REST 接口。"""

from __future__ import annotations

import os
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

from codonopt import __version__
from codonopt.constraints import (
    Constraint,
    GlobalGC,
    Homopolymer,
    WindowGC,
    restriction_sites,
)
from codonopt.sequence import SequenceError
from codonopt.solvers import InfeasibleError, design
from codonopt.tables import available_hosts
from codonopt.validate import validate_design

from . import db

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WEB_DIST = PROJECT_ROOT / "web" / "dist"


def _constraints_from_payload(payload: dict) -> list[Constraint]:
    constraints: list[Constraint] = []
    if not payload.get("no_gc", False):
        constraints.append(
            GlobalGC(
                float(payload.get("gc_min", 0.40)),
                float(payload.get("gc_max", 0.60)),
            )
        )
    if not payload.get("no_window", False):
        constraints.append(
            WindowGC(
                window=int(payload.get("window", 60)),
                low=float(payload.get("window_min", 0.30)),
                high=float(payload.get("window_max", 0.70)),
            )
        )
    constraints.append(Homopolymer(int(payload.get("max_run", 5))))
    if not payload.get("no_restriction", False):
        constraints.append(restriction_sites())
    return constraints


def create_app(db_path: str | Path | None = None, serve_frontend: bool = True) -> Flask:
    app = Flask(__name__, static_folder=None)
    app.config["DB_PATH"] = str(
        db_path or os.environ.get("CODONOPT_DB", PROJECT_ROOT / "data" / "codonopt.db")
    )
    db.init_db(app.config["DB_PATH"])

    @app.after_request
    def enable_cors(response):
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, DELETE, OPTIONS"
        return response

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "version": __version__})

    @app.get("/api/hosts")
    def hosts():
        return jsonify(
            [
                {"key": host.key, "label": host.label, "weights": host.weights}
                for host in available_hosts()
            ]
        )

    @app.post("/api/design")
    def design_endpoint():
        payload = request.get_json(silent=True) or {}
        protein = str(payload.get("protein", ""))
        host = str(payload.get("host", "ecoli_k12"))
        constraints = _constraints_from_payload(payload)
        try:
            result = design(
                protein,
                host=host,
                constraints=constraints,
                seed=int(payload.get("seed", 0)),
                iterations=int(payload.get("iterations", 4000)),
            )
        except InfeasibleError as exc:
            return jsonify({"error": str(exc), "kind": "infeasible"}), 409
        except (SequenceError, ValueError) as exc:
            return jsonify({"error": str(exc), "kind": "invalid_input"}), 400

        design_id = db.save_design(
            app.config["DB_PATH"],
            host=result.host,
            protein=result.protein,
            nt=result.nt,
            cai_value=result.cai,
            gc=result.gc,
            feasible=result.feasible,
            params=payload,
        )
        return jsonify({**result.as_dict(), "id": design_id, "params": payload})

    @app.post("/api/validate")
    def validate_endpoint():
        payload = request.get_json(silent=True) or {}
        try:
            report = validate_design(
                str(payload.get("nt", "")),
                str(payload.get("protein", "")),
                str(payload.get("host", "ecoli_k12")),
                _constraints_from_payload(payload),
            )
        except (SequenceError, ValueError) as exc:
            return jsonify({"error": str(exc), "kind": "invalid_input"}), 400
        return jsonify(report.as_dict())

    @app.get("/api/history")
    def history():
        limit = min(int(request.args.get("limit", 20)), 100)
        return jsonify(db.list_designs(app.config["DB_PATH"], limit=limit))

    @app.get("/api/history/<int:design_id>")
    def history_item(design_id: int):
        record = db.get_design(app.config["DB_PATH"], design_id)
        if record is None:
            return jsonify({"error": "记录不存在"}), 404
        return jsonify(record)

    if serve_frontend and WEB_DIST.exists():

        @app.get("/")
        def index():
            return send_from_directory(WEB_DIST, "index.html")

        @app.get("/<path:path>")
        def spa(path: str):
            if path.startswith("api/"):
                return jsonify({"error": "接口不存在"}), 404
            target = WEB_DIST / path
            if target.is_file():
                return send_from_directory(WEB_DIST, path)
            return send_from_directory(WEB_DIST, "index.html")

    return app


if __name__ == "__main__":  # pragma: no cover
    create_app().run(host="127.0.0.1", port=5050, debug=True)
