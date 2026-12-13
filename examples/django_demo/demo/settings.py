"""Demo settings (stub). Implemented in sprint 16."""

SECRET_KEY = "demo-only-not-secret"
DEBUG = True
ALLOWED_HOSTS = ["localhost"]
INSTALLED_APPS = ["foldline.adapters.django"]
MIDDLEWARE = ["foldline.adapters.django.middleware.FoldlineMiddleware"]
ROOT_URLCONF = "demo.urls"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
    }
]
