# Digital Utility Hub 开发日志

按日期倒序追加。每次更新记录已交付功能、验证环境与结果、未解决的问题和下一步。问题解决后，在新条目中注明对应日期和验证方式。

完整路线图见 [PROJECT.md](../PROJECT.md)，安装和运行示例见 [README.md](../README.md)。

## 2026-12-13 · 接入 PaddleOCR，准备 Mac mini M2 部署

- 新增第二种真实引擎 `paddleocr`。通过 `paddle` 可选依赖安装，按需加载和复用 PP-OCRv5 移动版检测、识别模型。默认仍为 Tesseract。模型版本和校验信息见[部署指南](MAC_MINI_M2.md)。
- Windows x64、Python 3.12.16 实测通过 35 项默认测试、3 项真实 Tesseract 测试和 2 项真实 PaddleOCR 测试。Ruff 两项检查通过。独立基础环境 23 项通过、5 项跳过、4 项排除。
- 三页混合 PDF 只识别第 2 页，英文关键词 ORANGE 仅出现一次。中英文图片识别包含“中文”和“2026”，返回置信度，测试未捕获 Python 层联网尝试。未安装 ccache，Paddle 发出编译缓存警告，推理成功。
- macOS ARM64 Python 3.12 二进制安装预演成功解析 63 项运行依赖，M2 脚本语法检查通过。尚未在 M2 真机运行，下一步执行离线验收，记录首次加载、热运行、内存压力和真实文档质量。其他 OCR 引擎待调研。

## 2026-12-13 · Phase 1.1 OCR 实现切换

- 将 Tesseract 适配器从 `image.ocr` 拆出。支持按次选择 Provider，独立工具用 `--provider`，工作流和基准脚本用 `--ocr-provider`。详见[接入说明](OCR_PROVIDERS.md)。
- 默认 `tesseract` 使用单文本块模式，`tesseract_auto` 使用自动版面分析。两者共用一个引擎。独立结果及工作流步骤记录实际 Provider 和版本，`duh doctor` 显示注册项、可用性和语言。缺少依赖或语言时停止，不自动回退。
- Windows 本地验证通过 29 项默认测试和 3 项真实英文 OCR 测试。纯基础环境通过 17 项，跳过 5 项，排除 2 项真实引擎测试。Ruff 检查和格式校验通过。
- 已用测试替身验证不同实现间的切换。尚未接入第二种真实引擎。下一步建议用相同的中英文样本对比候选引擎的准确率、耗时和资源占用。

## 2026-12-13 · Phase 1 本地 PDF / 图片转 Markdown

### 本次交付

- 新增独立工具 `pdf.parse`、`pdf.render`、`image.ocr`、`ocr.to_document` 和本地工作流 `anything-to-markdown`。通过 `duh doctor` 查看依赖和语言包。
- 数字页直接提取文字，低于阈值的页面单独渲染并识别。按页码合并，同页只保留一份内容。支持 PNG 和 JPEG 输入。
- 保存 Markdown、合并后的 Document、逐页 OCRResult 和执行结果。可检查识别页码、词框、置信度、处理步骤和耗时。详见[选型记录](decisions/0002-local-pdf.md)。

### 实测结果

Windows 11 x64、Python 3.12.16。基础环境 16 项通过，跳过 PDF 测试模块。安装 PDF 扩展后默认测试 24 项通过，另行运行真实英文 OCR 测试 1 项通过。Ruff 检查和格式校验通过。

- 数字 PDF 未调用 OCR。三页混合 PDF 只识别第 2 页，输出依次为 First page、SCANNED ORANGE、Last page，无重复。损坏文件和模拟加密样本分别返回 INVALID_PDF 和 ENCRYPTED_PDF。
- [基准脚本](../benchmarks/documents.py)对同一份 6570 字节的混合样本运行 4 次，首次 252.51 毫秒，后 3 次中位数 223.47 毫秒。Python 分配峰值 1193541 字节，不含原生库及 OCR 子进程。该结果仅代表本次合成样本。

### 已知问题和下一步

- 默认阈值为 1，带页码的扫描页可能被当作数字页。可调高 `--min-text-chars`，并检查短文本页是否被误判。
- 暂不还原多栏、表格或标题层级。建议下一步先用真实中英文文档检查阅读顺序、中文间距和错误文字层。
- 仅在临时环境验证了英文 Tesseract。中文语言包、macOS 和 Linux 待验证。原始文件和页面图片会留在运行目录，批量使用前需评估磁盘占用。

## 2026-12-13 · Phase 0 完成

目前可以通过 Python 或 CLI 将符合 `Document 1.0` 契约的 JSON 文件转换为 UTF-8 Markdown。安装完成后可离线运行，无需模型、数据库或后台服务。当前唯一注册的工具是 `document.render_markdown`。

### 已实现

| 模块 | 功能 |
| --- | --- |
| 工程与依赖 | 使用 Python 3.12 和 uv，提交所需的依赖版本记录在 `uv.lock`。四个 Python 包共用一个发行包，详见[架构决策](decisions/0001-local-layout.md)。 |
| 数据契约 | 使用 Pydantic 2 校验文档、内容块、文件引用、工具描述、执行结果和错误。直接使用 `Document` 作为渲染请求。 |
| 工具与运行时 | 显式注册和查询工具，导出输入与结果的 JSON Schema，同步执行工具。每次运行使用独立目录，保留输入、输出和 `result.json`。 |
| Markdown 渲染 | 按原顺序输出 1–6 级标题和段落，返回文件引用、字节数、SHA-256、警告、工具版本、实现标识和耗时。 |
| CLI | 支持 `duh tools list`、`duh tools describe` 和 `duh run`，可用 `--json` 获取机器可读结果。 |

### 验证记录

Phase 0 在 Windows、Python 3.12.16 下完成本地验证。

- `uv sync --locked`、`uv run ruff check` 和 `uv run ruff format --check` 均通过。
- `uv run pytest` 离线运行通过 14 项测试，用时 5.63 秒。覆盖契约校验、工具注册、文件命名、重复运行、无效输入和不可用的 Provider。
- Python 直接调用和 CLI 均将[合成文档](../tests/fixtures/document.json)转换为与[预期 Markdown](../tests/fixtures/document.md)逐字节一致的文件。
- 已添加 [GitHub Actions 配置](../.github/workflows/checks.yml)。尚未确认 Linux CI 运行结果，也未在 macOS 上验证。

### 已知限制与潜在问题

| 问题 | 影响与建议 |
| --- | --- |
| 内容块仅支持标题和段落 | 表格、图片等类型会被拒绝。扩展契约时补充兼容性测试和预期输出样例。 |
| 文本原样写入 Markdown | 内嵌 HTML 或 Markdown 标记可能被查看器解释。预览不可信内容时使用安全模式。 |
| 整份文档在内存中处理 | 大文档可能占用较多内存。接入 PDF 前先测量代表性样本的峰值内存。 |
| 运行目录持续保留 | 输入副本可能包含敏感内容，重复运行也会占用磁盘。限制目录访问权限，按需手动清理。 |
| Windows 测试目录权限 | 切换执行环境后曾因 pytest 临时目录权限出现 5 项初始化错误。回到原沙箱并指定可写的 uv 缓存后，全部测试通过。复现时优先检查临时目录和缓存权限。 |

### 下一步 · Phase 1（尚未开始）

建议先打通**数字版 PDF → Document → Markdown**，用现有渲染器验证解析结果，再接入扫描件识别。

- [ ] 评估 PDF 解析与渲染库的商业许可、平台兼容性和实际效果，记录选型依据。
- [ ] 实现可独立调用的 `pdf.parse`，验证数字版 PDF 能直接提取文字，损坏或不支持的加密文件返回明确错误。
- [ ] 实现 `pdf.render`、`image.ocr`、`OCRResult` 和 `ocr.to_document`，保留页码及识别引擎提供的置信度。
- [ ] 组合 PDF 和图片转 Markdown 的工作流，按页判断是否需要 OCR。验证混合 PDF 页序正确、内容不重复。
- [ ] 补齐合成样本、依赖检查和基准脚本，记录识别质量与版面还原限制。
