# Native install and offline qualification

Supported envelope: Windows and Ubuntu, Python 3.11/3.12, CPU. No sibling repository is required. Source acquisition and dependency/browser acquisition require connectivity; operation of the installed workstation does not.

## Normal install

In a Python 3.11 or 3.12 virtual environment, run `python -m pip install .`, then `aetherworkflow doctor`. Start the browser workstation with `aetherworkflow serve --root research --port 8765` and open http://127.0.0.1:8765 in a local browser. Browser launch is manual, no CDN. The Playwright browser binary is only needed for automated tests, not normal operation.

## Offline wheel install

On a connected computer with the same OS, architecture and interpreter version:
```sh
python -m pip install build
python -m build --wheel --sdist
python -m pip download --only-binary=:all: --dest wheelhouse dist/aetherworkflow-0.1.0-py3-none-any.whl
```
Transfer the wheelhouse. Create a new venv (`python -m venv .venv`), use its Python (Windows `.venv\\Scripts\\python.exe`, Ubuntu `.venv/bin/python`) and run `-m pip install --no-index --find-links wheelhouse aetherworkflow`, `-m pip check`, and `-m aetherworkflow.cli doctor`.

## Qualification

`python scripts/qualify.py --out qualification-evidence --sha <exact-source-sha>` builds sdist/wheel, acquires a platform wheelhouse, clean-installs using --no-index, acquires the native test browser and then exercises the installed wheel outside the checkout with a Python socket guard and browser-page request interception. The resulting evidence contains the wheel/sdist hashes, wheelhouse inventory, resolved dependency versions, command vectors, test XML and genuine browser screenshots. The guard is application-level qualification evidence, not OS-level network isolation. Full native matrix is reserved for F5; no tag or merge implied.
