# testpages/

The 30+ pages everything is measured on. Every page is listed in `manifest.json` (format in
`docs/interfaces.md` section 2) with its source, license and categories.

Allowed sources:

- **your own pages** (license `own`),
- **the Django admin** (BSD-3-Clause; record the Django version as the origin),
- **open-source template sites with permissive licenses** (MIT, BSD, Apache-2.0, CC0, CC-BY-4.0,
  Unlicense, ISC, 0BSD). Record the license and the source URL **per site**.

No third-party application code without permission. Pages must load nothing from the network:
copy stylesheets, images and fonts next to the page and use relative URLs.

Folders: `handwritten/` (pages written to cover layout cases), `golden/` (pages with
hand-computed geometry), `django-admin/`, `template-sites/<site>/`.

Empty until Sprint 0; frozen with the fixtures afterwards.
