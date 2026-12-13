# OCR Provider 开发与对比

## 两种本地引擎

默认的 `tesseract` 和 `tesseract_auto` 共用 Tesseract。`paddleocr` 使用独立的 PaddlePaddle CPU 推理引擎和 PP-OCRv5 移动版检测、识别模型，无需安装 Tesseract。请先按 [M2 部署指南](MAC_MINI_M2.md) 准备可选依赖和模型。Windows 同样可用，模型目录用 PowerShell 的 `$env:DUH_PADDLE_MODELS` 指定。

对比时使用同一个环境、样本和语言参数。以下命令使用英文样本，Tesseract 需要安装 eng 数据。

```sh
uv run --extra paddle python benchmarks/documents.py run-output/samples/mixed.pdf --ocr-provider tesseract
uv run --extra paddle python benchmarks/documents.py run-output/samples/mixed.pdf --ocr-provider paddleocr
```

首次调用包含 PaddleOCR 加载模型的时间。后续运行会复用同一进程内的模型。基准脚本只统计 Python 分配的内存，评估统一内存用量时还需观察进程常驻内存。

## 直接比较已有配置

按 [README](../README.md) 安装 PDF 扩展、Tesseract 和语言包，生成一次合成样本。先运行 `uv run --extra pdf duh doctor --json` 检查环境。下面两条命令只改变识别配置。

```sh
uv run --extra pdf duh workflow anything-to-markdown --input run-output/samples/mixed.pdf --output run-output --ocr-provider tesseract
uv run --extra pdf duh workflow anything-to-markdown --input run-output/samples/mixed.pdf --output run-output --ocr-provider tesseract_auto
```

两种配置分别使用 Tesseract PSM 6 和 PSM 3。每次输出第一行是 Markdown 路径，第二行是 Document JSON 路径。先比较 `metadata.ocr_pages` 是否一致，再检查 `metadata.steps` 中的 `image.ocr` 步骤、识别文本和耗时。若希望所有图片都执行识别，直接运行 `image.ocr`。纯文字 PDF 通常不会触发 OCR。

## Python 临时注册

以下示例给 Tesseract 增加一个稀疏文本配置，仅影响传入该注册表的调用。用 `uv run --extra pdf python` 运行。

```python
from pathlib import Path
from duh_runtime import build_registry, execute
from duh_tools.tesseract import TesseractProvider
from duh_workflows import anything_to_markdown

tools = build_registry(TesseractProvider(id="sparse", psm=11))
out = Path("run-output")
image = Path("run-output/samples/scan.png").read_bytes()
result = execute("image.ocr", image, out, provider="sparse", tools=tools)
print(result.provenance, result.data.regions)
pdf = Path("run-output/samples/mixed.pdf").read_bytes()
converted = anything_to_markdown(pdf, out, ocr_provider="sparse", tools=tools)
print(converted.provenance.run_id)
```

## 接入另一种引擎

1. 在 `src/duh_tools/` 下实现 [OCRProvider](../src/duh_contracts/documents.py)，提供唯一非空 `id`。参考 [TesseractProvider](../src/duh_tools/tesseract.py)。可选库延迟导入，避免其他引擎运行时加载其依赖。
2. `check() -> ProviderStatus` 检查本地依赖，报告版本、语言列表和可用性。无法枚举语言时使用 `None` 并在识别时校验。不可用时返回安全的错误原因。每次运行首次识别时检查一次。
3. `recognize(png: bytes, language: str) -> list[Region]` 接收灰度 PNG 和语言标识，例如 `chi_sim+eng`。适配器负责语言映射、超时和错误转换。按阅读顺序返回词或文本行，行号从 1 开始。坐标为左上角原点的像素元组 `(x_min, y_min, x_max, y_max)`。置信度归一到 0–1，未知时保留 `None`。识别失败抛出 `ToolFailure`，不要返回伪造文字。
4. 将上例中的实例替换为新适配器，并更新调用中的 ID。需要命令行使用时，在 [运行时](../src/duh_runtime/__init__.py) 的模块级注册语句中显式加入实例，例如 `registry = build_registry(MyOCR())`，并导入对应类。重启 CLI 后用 `duh tools describe image.ocr --json` 检查注册结果。不会自动扫描或加载插件。
5. 参考[切换测试](../tests/integration/test_providers.py)，覆盖独立调用、混合 PDF、依赖缺失和无回退行为。真实引擎测试使用 `provider` 标记。
