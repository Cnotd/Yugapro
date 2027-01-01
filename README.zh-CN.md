# Yugapro 瑜伽动作评估

[**在线体验**](https://yugapro.steven-yy-3640.chatgpt.site) · [v1.1.0](CHANGELOG.md) · [MIT](LICENSE)

[English](README.md) · [测试与贡献](CONTRIBUTING.md) · [数据与隐私](SECURITY.md)

首页可以直接拖动下犬式的膝关节，观察角度和得分的变化。示例用 12 帧合成坐标计算，无需注册或上传视频。默认规则评分在本机完成。

![下犬式交互演示](docs/demo.png)

## Windows 快速体验

在项目根目录打开 PowerShell，使用 Python 3.11 或 3.12。以下命令不需要修改脚本执行策略。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-web.txt
.\.venv\Scripts\python.exe python_api.py
```

使用 Python 3.11 时将第一行的版本号换成 3.11。打开 [本机首页](http://127.0.0.1:5000/)，拖动滑块。也可以对照 [初始坐标](http://127.0.0.1:5000/api/demo?bend=0) 和 [弯曲坐标](http://127.0.0.1:5000/api/demo?bend=12) 的 JSON 结果。

## 分析自己的练习视频

按 Ctrl+C 关闭服务，在同一目录执行以下命令。

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-video.txt
$env:YOGA_DB_PATH = "$env:LOCALAPPDATA\Yugapro\history.db"
.\.venv\Scripts\python.exe python_api.py
```

1. 注册本机账号，选择下犬式、树式、战士一式、三角式或半月式。选择的体式决定了参考角度范围。
2. 选择全身入镜、机位固定的 MP4、MOV 或 AVI。上限为 100 MiB、120 秒和 14,400 帧，同时只处理一个任务。
3. 先核对结果中的评分来源和检测帧数，再看准确性（40 分）、稳定性（30 分）和协调性（30 分）。历史页可查看已保存记录。

默认数据库位于系统临时目录。上面的数据库设置仅在当前 PowerShell 会话生效。再次启动时请指定同一路径。重启后需重新登录。旧数据库如仍使用初始管理员密码，请先通过环境变量 DEFAULT_ADMIN_PASSWORD 设置至少 12 位的新密码。

## 结果与隐私

- 默认使用本地规则，正常处理结束后删除原视频，数据库仍保存文件名和分析记录。程序异常退出可能留下临时文件。
- 如启用 Ollama 或 Qwen，系统会向配置的模型服务发送一帧画面和统计摘要。使用前请取得画面中所有人的同意。具体开关见[配置表](README.md#configuration)。
- 摄像角度、身体遮挡、前后腿判断和检测缺帧都会影响分数。猫牛式所需的脊柱屈伸尚无法测量。当前得分只适合实验和学习，不具备临床验证。
- 旧版 Python 界面及[归档脚本](tools/archive_results.py)独立保留。本文只介绍 Flask 版本。

Yugapro 自有软件和配套文档采用 [MIT 许可证](LICENSE)。论文、图片、数据和第三方组件等除外，详见[授权范围](NOTICE.md)。
