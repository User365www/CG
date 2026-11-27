from flask import Flask, jsonify, request

from .geometry import build_mesh
from .transformations import transformation_matrix


def create_app() -> Flask:
    """Создаёт Flask-приложение и регистрирует маршруты."""
    app = Flask(__name__, static_folder="static", static_url_path="/static")

    # Генерация сетки при старте также создаёт файл текстуры.
    mesh_data = build_mesh()

    @app.get("/")
    def index():
        return app.send_static_file("index.html")

    @app.get("/api/mesh")
    def get_mesh():
        return jsonify(mesh_data)

    @app.post("/api/transform")
    def transform():
        params = request.get_json(silent=True) or {}
        matrix = transformation_matrix(params)
        return jsonify({"matrix": matrix.tolist()})

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    return app
