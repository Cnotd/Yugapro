# Yugapro pose lab

[Open the demo](https://yugapro.steven-yy-3640.chatgpt.site)

The bilingual web demo uses 451 combinations of knee bend (0–40 degrees) and sway (0–10). Each combination uses 12 synthetic frames and the same Python measurement and rule engine as local video analysis. The browser looks up results without uploading media. The diagram illustrates the central pose, while the reported joint angles are averages over the frames.

From the repository root with Python 3.11 or 3.12, run

```sh
python -m pip install -r requirements-web.txt
python -m demo.build
python -m http.server 8080 --bind 127.0.0.1 --directory demo
```

Open http://127.0.0.1:8080/ and try the three presets. In each scores.json entry, indexed by sway then bend, the values are accuracy, stability, coordination, mean knee angle, mean hip angle and mean shoulder angle in that order. For a static deployment copy index.html, app.js, style.css, scores.json and the root LICENSE into the public directory. Republish after regenerating the data.
