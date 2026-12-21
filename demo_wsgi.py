"""Render demo only. Serve the Vite build and API on one origin."""
from pathlib import Path
from flask import send_from_directory
from app import app

DIST = Path(app.root_path) / "frontend-ecommerce" / "dist"
if not (DIST / "index.html").is_file():
    raise RuntimeError("Missing Vite build")


def storefront():
    return send_from_directory(DIST, "index.html")


app.view_functions["index"] = storefront


@app.get("/assets/<path:name>", defaults={"folder": "assets"})
@app.get("/img/<path:name>", defaults={"folder": "img"})
def frontend_asset(folder, name):
    return send_from_directory(DIST / folder, name)


@app.get("/favicon.svg")
@app.get("/icons.svg")
def frontend_icon():
    from flask import request
    return send_from_directory(DIST, request.path.lstrip("/"))
