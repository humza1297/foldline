"""Flask demo app (stub). Implemented in sprint 17."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))


def create_app():
    from flask import Flask

    from foldline.adapters.flask.extension import Foldline

    app = Flask(__name__)
    Foldline(app)
    return app


if __name__ == "__main__":
    create_app().run(host="localhost", port=5000)
