# Working on Yugapro

Use a fresh Python 3.11 or 3.12 environment. Run from the repository root.

## Fast checks

```sh
python -m pip install -r requirements-web.txt
python -m unittest discover -s tests/offline -v
python -m compileall -q config src python_api.py
node --check js_frontend/js/app.js
node --check js_frontend/js/api.js
```

## Video and browser checks

```sh
python -m pip install -r requirements-video.txt
python -m unittest discover -s tests/video -v
python -m pip install playwright
python -m playwright install chromium
python -m tests.browser_smoke
```

The video tests generate a short AVI, run a real detector on an empty scene and inject synthetic landmarks for the successful scoring path. The browser test starts its own loopback server with a disposable database and simulated uploads. It checks the slider, mobile layout, registration, reload, result, history and logout. Older scripts in tests may expect local media or model services.

## Reporting a problem

Include the OS, Python version, install profile, pose, expected behavior and smallest reproducible input. For video issues give the codec, dimensions, frame rate and detected frame count. Use synthetic data. Keep account details, credentials, raw video and database files private.

For scoring changes include a failing example, a mirrored example where relevant, and the resulting component scores. Keep the API keys stable or document the migration. Explain any new external data transfer and keep it opt-in.
