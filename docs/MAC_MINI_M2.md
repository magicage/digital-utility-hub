# Mac mini M2 本地部署与验收

部署目标是原生 arm64 Python 3.12、PaddleOCR 3.4.0 和 PaddlePaddle 3.3.0。当前使用 CPU、4 个推理线程、单进程串行识别，关闭 MKL-DNN、方向分类和文档矫正。未启用 Metal 或神经网络引擎。已在 Windows 上验证真实识别，并预演 macOS ARM64 依赖解析。尚未完成 M2 真机验收。

## 1. 安装

在原生终端进入仓库根目录，确认 `uname -m` 输出 `arm64`。如果是 `x86_64`，先关闭终端的 Rosetta 模式。安装 [uv](https://docs.astral.sh/uv/)，确保用户主目录缓存可写。

```bash
uname -m
uv python install 3.12
uv sync --locked --extra paddle
uv run --extra paddle python -c 'import platform; print(platform.machine())'
```

参考 [PaddlePaddle macOS 安装说明](https://www.paddlepaddle.org.cn/documentation/docs/en/install/pip/macos-pip_en.html) 和 [3.3.0 发布文件](https://pypi.org/project/paddlepaddle/3.3.0/)。如果更换了 Python 架构，请使用新的虚拟环境目录，避免混用 Intel 与 ARM 动态库。

## 2. 准备模型

默认根目录为 `~/.cache/duh/paddle`。以下第二条命令显式联网下载。离线机器可以直接复制已校验的两个完整模型子目录，跳过下载。

```bash
export DUH_PADDLE_MODELS="$HOME/.cache/duh/paddle"
uv run --extra paddle python -m duh_tools.paddle_models "$DUH_PADDLE_MODELS" --download
uv run --offline --extra paddle python -m duh_tools.paddle_models "$DUH_PADDLE_MODELS"
uv run --offline --extra paddle duh doctor --json
```

确认 `ocr_providers.paddleocr.available` 为 `true`。检查范围包括依赖元数据和文件校验。下一步的真实识别会验证动态库加载和推理。未安装 Tesseract 不影响显式选择 PaddleOCR。

- [检测模型 PP-OCRv5_mobile_det](https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_det/tree/0d63e78e2b680928f6b1747d76a08db6e645efb7) 和[识别模型 PP-OCRv5_mobile_rec](https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_rec/tree/682f20538d8c086cb2128e5cfac775e6c4904e85) 各自包含 inference.json、inference.yml 和 inference.pdiparams。
- [模型清单](../src/duh_tools/paddle_models.py) 固定上游提交，用 Git blob ID 校验配置，SHA-256 校验权重。下载命令不会覆盖现有文件。校验失败时请改用新的空目录并重新下载。
- 两个官方模型仓库及 [PaddleOCR](https://pypi.org/project/paddleocr/3.4.0/) 均标注 Apache 2.0。模型保存在仓库外。分发前需复核软件、权重及传递依赖的许可和声明要求。

## 3. 离线验收

```bash
bash scripts/check_m2.sh
```

脚本检查 Apple Silicon 和 Python 架构、模型完整性、Provider 状态，再运行真实中英文图片和混合 PDF 测试。预期两项通过。若系统没有默认的苹方字体路径，请先执行 `export DUH_TEST_CJK_FONT="/实际路径/中文字体.ttc"`。测试中的 Python 网络拦截用于发现常见联网尝试，不能代替系统级网络隔离。

## 4. 实际使用

```bash
uv run --offline --extra paddle duh workflow anything-to-markdown --input input.pdf --output run-output --ocr-provider paddleocr --language chi_sim+eng
uv run --offline --extra paddle duh run image.ocr --input page.png --output run-output --provider paddleocr --language chi_sim+eng
```

同一套多语言权重接受 eng、chi_sim、chi_tra 及组合参数，语言标签不会强制过滤其他文字。输入建议为正向清晰扫描页。检测结果以文本行为单位，沿用[官方 OCR 输出](https://www.paddleocr.ai/main/en/version3.x/pipeline_usage/OCR.html)的文字、置信度和矩形框。工作流的 Document JSON 会保留识别页码和实际 Provider 版本。

## 5. 性能与排查

使用含扫描页的代表性文档测量。纯数字 PDF 可能完全跳过 OCR。以下命令记录首轮耗时、后三轮中位数和系统资源统计。

```bash
/usr/bin/time -l uv run --offline --extra paddle python benchmarks/documents.py input.pdf --ocr-provider paddleocr --language chi_sim+eng
```

记录机器内存、macOS 版本、模型版本、页数和 OCR 页数。结合活动监视器观察内存压力。当前进程缓存一套模型，多次单独启动 CLI 会重新加载。没有进程级超时，首次测试先用小文件。识别质量需结合人工标注评估。

- `PROVIDER_UNAVAILABLE` 时检查当前 shell 的模型路径、启动命令中的 extra、arm64 解释器和权限。可运行 `uv run --offline --extra paddle python -c 'import paddle; paddle.utils.run_check()'` 验证 CPU 运行库。
- `OCR_FAILED` 时用单页图片复现。方向错误、复杂表格和多栏阅读顺序需要人工检查。
- 使用非默认目录时，每次启动前导出相同的环境变量。按需通过 `PADDLE_PDX_CACHE_HOME` 指定 PaddleX 的可写缓存目录。保管好包含输入和中间图片的输出目录。
