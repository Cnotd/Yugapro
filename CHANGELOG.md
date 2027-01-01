# Yugapro v1.1.0 · Local assessment and interactive demo

[中文使用说明](README.zh-CN.md) · [English guide](README.md)

## Highlights

- Try the interactive Downward Dog example without an account or camera. The slider drives the same angle and rule calculations as the upload pipeline.
- Analyze five static poses with streamed video decoding and local rule feedback by default. The results show frame coverage and the source of the score.
- Run the web interface and Flask API from a single local server. Start with the lightweight demo or install the video dependencies.
- Reproduce API, scoring, MediaPipe and Chromium checks using the [test guide](CONTRIBUTING.md).

## Upgrading

Back up your SQLite database and any originals you need. The worker now removes uploaded videos after processing by default. Set `YOGA_KEEP_UPLOADS=1` to retain them. Set `DEFAULT_ADMIN_PASSWORD` to a new password of at least 12 characters if upgrading a database with the legacy default admin password.

The score fields retain their API names. Their displayed scales are now accuracy /40, stability /30 and coordination /30. Historical results are unchanged. Cat Cow is excluded from the web selector until spinal movement can be measured. Experimental scores have no clinical validation.

## 下载与启动

下载 Yugapro-1.1.0.zip，解压后进入项目目录。使用 Python 3.11 或 3.12 执行 `python -m pip install -r requirements-web.txt` 和 `python python_api.py`，访问 http://127.0.0.1:5000/ 。分析视频请安装 requirements-video.txt。升级前请备份数据库和需要保留的视频，默认处理结束后删除上传原件。

The application archive excludes thesis_documents/, images/ and data/. See LICENSE and NOTICE.md for the MIT terms and exclusions.
