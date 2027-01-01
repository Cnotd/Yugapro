# Yugapro

[**Try the live demo**](https://yugapro.steven-yy-3640.chatgpt.site) · [v1.1.0](CHANGELOG.md) · [MIT](LICENSE)

[中文说明](README.zh-CN.md) · [Tests and contributions](CONTRIBUTING.md) · [Privacy](SECURITY.md)

**Explore how joint angles affect a yoga pose score.** Move the knee in a synthetic Downward Dog, then inspect the same calculation on your own short clip. The Chinese web interface runs locally. The default rules need no API key, GPU, or hosted model.

![Yugapro demo with an adjustable knee, joint angle and rule score](docs/demo.png)

## Try the demo

From the repository root, use Python 3.11 or 3.12 in a fresh virtual environment.

```sh
python -m venv .venv
# Windows PowerShell users can activate with .\.venv\Scripts\Activate.ps1
source .venv/bin/activate
python -m pip install -r requirements-web.txt
python python_api.py
```

Open [the home page](http://127.0.0.1:5000/) and drag the slider. Compare [bend 0](http://127.0.0.1:5000/api/demo?bend=0) with [bend 12](http://127.0.0.1:5000/api/demo?bend=12) to see the points and angle statistics. Each request generates 12 synthetic frames. It creates no user or assessment record.

## Analyze video

Stop the server and run the following in the same environment. The video stack pins MediaPipe Solutions and uses a single OpenCV distribution.

```sh
python -m pip install -r requirements-video.txt
python python_api.py
```

Register locally, select a pose, and upload a short, steady, full-body MP4, MOV or AVI. Limits are 100 MiB, 120 seconds and 14,400 decoded frames. One upload runs at a time. Codec support depends on OpenCV. Use the history tab for saved results.

| Stage | Implementation |
| --- | --- |
| Decode | [Stream RGB frames](src/video_reader.py) into a new MediaPipe tracker per clip |
| Measure | [Correct for frame aspect ratio](src/services/assessment_pipeline.py) before calculating 2D angles |
| Score | [Compare measured joints](src/simple_evaluator.py) against [pose ranges](config/settings.py) |
| Inspect | Show score source, frame coverage, deviations and suggestions. Store results in SQLite |

The web app offers Downward Dog, Tree, Warrior I, Triangle and Half Moon. It assumes the selected pose. Cat Cow needs spinal motion measurements unavailable in this implementation. Perspective, occlusion, missing frames and the bent-leg heuristic can all change results. Scores are experimental and have no clinical validation.

## Configuration

Set environment variables before starting the server. See [privacy and storage](SECURITY.md) before using real footage.

| Variable | Default and behavior |
| --- | --- |
| `YOGA_API_PORT` | 5000, UI and API on the same origin |
| `YOGA_DB_PATH` | System temporary directory under `yuga_test/yoga_assessment.db`. Choose a private persistent path to retain history |
| `YOGA_UPLOAD_DIR` | `uploads/`. Set `YOGA_KEEP_UPLOADS=1` to retain originals |
| `YOGA_FEEDBACK` | `rules` by default. Optional `ollama` or `qwen` sends a frame and summary to the configured model. Qwen requires `QWEN_API_KEY`. Invalid model responses fall back to rules |
| `YOGA_TEST_MODE` | Off. Set to 1 only with a separate test database. Uploads then return a labeled fixture worth 88 points |
| `DEFAULT_ADMIN_PASSWORD` | Unset. Optional admin bootstrap requires at least 12 characters. Also rotates the legacy default password at startup |

### Local container

```sh
docker build -t yugapro .
docker run --rm -p 127.0.0.1:5000:5000 -v yugapro-data:/data yugapro
```

### API and compatibility

`GET /api/health` shows the configured mode. `GET /api/pose/standards` lists supported names. Use JSON username and password at `POST /api/auth/register` or `/api/auth/login`, then send `Authorization: Bearer <access_token>` for private routes.

1. Send multipart fields `video` and `pose_name` to `POST /api/assessment/upload`. A 202 response contains a task ID. If busy the server returns 429.
2. Poll `GET /api/assessment/<id>` until completed or failed. Read `error` on failure.
3. Read `GET /api/assessment/<id>/result` or `GET /api/user/assessments` for saved history. Task IDs are process-local.

For compatibility the wire keys remain `structure_score` (accuracy, 40), `alignment_score` (stability, 30) and `stability_score` (coordination, 30). Historical rows retain their original scoring conventions.

The instructions cover the Flask app. The earlier Python UI, [archive tools](tools/view_archive.py), Rust backend and thesis materials have separate workflows. Next steps include a consented evaluation set and more reliable side detection.

## License

Original Yugapro software and accompanying software documentation are available under the [MIT License](LICENSE). See [licensing scope](NOTICE.md) for exclusions, including thesis materials, images, data and third-party components.
