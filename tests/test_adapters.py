"""Django and Flask adapters and image variants (sprints 16-17). Unskip in the named sprint."""

import json
import subprocess
import sys

import pytest

from tests.conftest import SRC, cli, cli_json, write_page

PAGE = ("<!DOCTYPE html><html><head><title>t</title></head><body style='margin:0'>"
        "<div style='height:900px'>top</div><div style='height:400px'><p>later</p></div>"
        "</body></html>")


@pytest.mark.skip(reason="sprint 16: Django middleware")
def test_django_middleware(tmp_path, fonts_dir):
    pytest.importorskip("django")
    page = write_page(tmp_path, "p.html", PAGE)
    code = f"""
import sys
sys.path.insert(0, {str(SRC)!r})
from django.conf import settings
settings.configure(SECRET_KEY="t", ALLOWED_HOSTS=["testserver"], ROOT_URLCONF=__name__,
    INSTALLED_APPS=["foldline.adapters.django"],
    MIDDLEWARE=["foldline.adapters.django.middleware.FoldlineMiddleware"],
    FOLDLINE={{"FONTS_DIR": {str(fonts_dir)!r}, "CACHE_DIR": {str(tmp_path / "c")!r}}})
import django
from django.http import HttpResponse
from django.urls import path
urlpatterns = [path("", lambda r: HttpResponse(open({str(page)!r}, "rb").read(),
                                               content_type="text/html"))]
django.setup()
from django.test import Client
sys.stdout.buffer.write(Client().get("/", HTTP_X_FOLDLINE_BUCKET="360x800").content)
"""
    body = subprocess.run([sys.executable, "-c", code], capture_output=True, check=True).stdout
    assert b'data-foldline="' in body
    m = body.split(b'data-base="')[1].split(b'"')[0].decode()
    src = body.split(b'data-foldline-loader data-base="')[1].split(b'src="')[1].split(b'"')[0]
    want = cli("first-response", page, "--fonts", fonts_dir, "--bucket", "360x800",
               "--fragment-base", m, "--loader-src", src.decode()).stdout
    assert body == want


@pytest.mark.skip(reason="sprint 17: Flask extension")
def test_flask_extension(tmp_path, fonts_dir):
    flask = pytest.importorskip("flask")
    sys.path.insert(0, str(SRC))
    from foldline.adapters.flask.extension import Foldline

    page = write_page(tmp_path, "p.html", PAGE)
    app = flask.Flask("t")
    app.config.update(FOLDLINE_FONTS_DIR=str(fonts_dir), FOLDLINE_CACHE_DIR=str(tmp_path / "c"))
    app.add_url_rule("/", "p", lambda: flask.Response(page.read_bytes(),
                                                      content_type="text/html"))
    Foldline(app)
    client = app.test_client()
    body = client.get("/", headers={"X-Foldline-Bucket": "360x800"}).get_data()
    assert b'data-foldline="' in body
    assert client.get("/").get_data() == page.read_bytes()  # no bucket: unchanged


@pytest.mark.skip(reason="sprint 17: image variants")
def test_image_variants(tmp_path):
    image = pytest.importorskip("PIL.Image")
    src = tmp_path / "a.png"
    image.new("RGB", (1000, 500)).save(src)
    out = cli_json("image-variants", src, "--widths", "360,768,1440", "--out", tmp_path / "o")
    assert sorted((v["width"], v["height"]) for v in out["variants"]) == [(360, 180), (768, 384)]
    assert json.dumps(out)
