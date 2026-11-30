# lucas-lesage.github.io

Bilingual (French/English) portfolio of Lucas Lesage, built with a small Python static site generator and deployed on GitHub Pages: https://lucas-lesage.github.io

**En bref.** Ce dépôt contient le portfolio bilingue de Lucas Lesage. Un générateur Python (`build.py`) transforme les fichiers de `content/` en site statique dans `_site/`, publié automatiquement sur GitHub Pages à chaque push sur `main`. Le code est sous licence MIT ; les textes et images sont tous droits réservés.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
python build.py --out _site
python -m http.server 8000 -d _site
```

Then open http://localhost:8000/. To build for a sub-path, add `--base-url /sub-path/`.

The build fails on typography errors (no em or en dash; French decimal comma and no-break space before `%`; English decimal point) and on any page that exists in only one language.

## Layout

- `content/site.yaml`: interface strings, navigation, `cv` settings.
- `content/home.yaml`, `skills.yaml`, `timeline.yaml`: home, skills and background pages.
- `content/projects/<slug>.<fr|en>.md`: one file per project and language, with YAML front matter.
- `static/img/`: images. `static/files/`: downloadable files.
- `templates/`, `portfolio/`: Jinja2 templates and generator code.

## Add a project

1. Create `content/projects/<slug>.fr.md` and `content/projects/<slug>.en.md`, copying the front matter of an existing project. Both languages are required.
2. Put the images in `static/img/`.
3. To position the figures, write `<!-- figures -->` at the end of the Results section.
4. Run `python -m pytest -q` and `python build.py --out _site`.

## Edit a text

Edit the matching file in `content/` (interface strings are in `content/site.yaml`, project texts in `content/projects/`), then rebuild. Push to `main` to publish.

## Re-enable the CV

The CV is disabled (`cv.enabled: false` in `content/site.yaml`). To re-enable it, add the PDF under `static/files/` using the file name set in `cv.files`, then set `cv.enabled: true`.

## Watermark a figure

```bash
python tools/watermark.py SRC_DIR DEST_DIR
```

Keep the original figures outside this public repository, and copy only the watermarked results into `static/img/`.

## Deployment

`.github/workflows/deploy.yml` (workflow "Deploy") runs the tests, builds `_site/` and publishes it with GitHub Pages (Settings, Pages, source: GitHub Actions). It runs on every push to `main` and can be started manually.

## License

Code: MIT, see `LICENSE`. Texts, figures and images (`content/`, `static/img/`): all rights reserved.
