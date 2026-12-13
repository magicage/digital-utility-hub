# Digital Utility Hub — 项目构想与开发路线图

> 文档用途：作为项目的初始设计说明、开发路线图和 Codex 实施规范。可直接放入 Git 仓库根目录，作为 `PROJECT.md` 使用。  
> 版本：v0.1（初步设计，尚未实现或验证）  
> 项目代号：Digital Utility Hub（DUH）  
> 默认语言：Python；面向国际用户的产品 UI、API、代码注释及错误信息以英文为主。本文使用中文。  
> 首个部署目标：本地开发环境 + Apple Silicon Mac mini（32GB 统一内存）；后续支持 Linux worker 与云 API。

---

# Part I — 设计思路与初步构想

## 1. 项目背景与商业假设

用户在处理文档、音频、视频、图片及数据时，往往需要使用多个软件、网页服务、AI 模型或 API。这些工具的功能存在大量重叠，但输入输出不统一，文件需要反复传输，使用成本和维护成本较高。

Digital Utility Hub 的目标不是开发新的通用大模型，也不是把所有转换器塞进一个巨型库，而是建立一套**可以独立使用、任意组合、统一交付的数字化工具体系**。

项目的潜在商业价值来源于集成：用户通过一个入口、一套账户和一份订阅，获得多种常用服务，并能以工作流的方式完成复杂任务。自建计算节点主要用于降低高频任务的边际成本，不是核心卖点。第三方 AI API、本地模型及浏览器端计算应按需混合使用。

### 1.1 长期产品形态

- **Tool Library**：独立、可复用、可测试的功能单元，允许 Python 或 CLI 直接调用。
- **Hosted Tool Services**：将成熟工具包装为托管 API，用户无需安装模型或配置环境。
- **Workflow Library**：用工具组合完成有明确目的的业务流程。
- **Web Application**：面向普通用户的集成工具箱，支持上传、处理、下载、批量任务。
- **Developer Integration**：REST API、MCP、SDK、n8n 等自动化入口。
- **Commercial Platform**：统一账户、订阅、额度、用量管理、历史记录和服务质量管理。

### 1.2 与 Anything-to-Markdown 的关系

Anything-to-Markdown 不再承担所有格式解析和转换能力。它是由独立工具组成的第一个垂直应用或工作流集合。

例如：

- OCR 只负责图像文字识别，不负责生成 Markdown。
- Speech-to-Text 只负责生成结构化转录结果，不负责总结或生成字幕文件。
- Markdown Renderer 只负责把受支持的结构化内容渲染为 Markdown。
- Anything-to-Markdown 负责识别输入类型、选择合适的处理路径、组织结果，并向用户交付 Markdown 文件。

后续 EduBuddy、ThreadKeep、音视频处理工具、数据工程工具包可以复用相同的基础能力，但它们不是 MVP 的依赖。

### 1.3 核心原则

1. **Capability-first**：先识别可复用的能力，再定义产品，而不是按输入和输出格式排列组合创建转换器。
2. **独立可用**：工具在没有 Web、数据库、计费系统或工作流引擎的情况下仍可执行。
3. **组合优先**：通过明确的输入输出类型与版本化协议实现组合，允许 Python、CLI、工作流及 Agent 使用。
4. **逻辑独立、部署渐进**：采用 Monorepo + 模块化单体起步；必要时采用独立进程隔离依赖或资源。不要默认每个工具都是微服务。
5. **复用成熟实现**：优先封装可靠的开源工具和合规 API，不重复开发 OCR、FFmpeg、ASR 等底层算法。
6. **能力与实现分离**：一个工具可由不同 Provider 实现，调用方不需要了解模型细节，但结果要记录实际 Provider。
7. **数据最小化**：保留有价值的结构化结果、来源及质量信息；限制文件留存、访问范围和日志内容。
8. **逐步商业化**：先实现完整可用的小产品，随后依据真实需求增加功能，避免长期只建设平台。
9. **可替换优先于全能**：不要为了所有工具强行建立一个万能文档模型、DSL、调度器或 AI Agent 框架。

## 2. 功能目录与拆分粒度

这里的“原子工具”是具有单一明确职责的可复用能力，并不意味着每一个算法步骤都必须独立部署。允许复杂解析器内部完成多步骤处理；只有在某个子能力具有独立价值时才单独暴露。

| 能力标识（稳定 ID） | 输入 | 输出 | 优先级 | 实现候选（待测试） |
|---|---|---|---|---|
| `pdf.parse` | PDF | Document | P0 | PyMuPDF 或 pypdf；复杂布局另选 Provider |
| `pdf.render` | PDF | Image Artifact 集合 | P0 | PyMuPDF 或其他合规渲染器 |
| `image.ocr` | Image | OCRResult | P0 | Apple Vision / Tesseract / PaddleOCR |
| `media.extract_audio` | Video / Audio | Audio Artifact | P0 | FFmpeg / ffprobe |
| `audio.transcribe` | Audio | Transcript | P0 | whisper.cpp / MLX Whisper / 第三方 ASR |
| `document.render_markdown` | Document | Markdown Artifact | P0 | 自研轻量 Renderer |
| `transcript.to_document` | Transcript | Document | P0 | 确定性 Adapter |
| `ocr.to_document` | OCRResult | Document | P0 | 确定性 Adapter |
| `transcript.render_subtitles` | Transcript | SRT / VTT Artifact | P0 | 自研轻量 Renderer |
| `document.validate` | Document | QualityReport | P1 | 规则校验 |
| `document.extract_tables` | Document / Image | Table 集合 | P1 | Docling / 其他布局工具 |
| `document.analyze_layout` | Image / PDF | LayoutResult | P1 | Docling / 专用模型 |
| `office.parse` | DOCX / PPTX / XLSX | Document 或 Table | P1 | python-docx / python-pptx / openpyxl |
| `web.extract` | URL 或 HTML | Document | P1 | Trafilatura / Beautiful Soup |
| `text.translate` | Text / Segments | TranslationResult | P1 | 第三方 API / 本地模型 |
| `text.summarize` | Text / Document | SummaryResult | P1 | LLM Provider |
| `text.extract_structured` | Text + Schema | StructuredResult | P2 | LLM + Schema 校验 |
| `text.chunk` | Text / Document | TextChunk 集合 | P2 | 确定性分块 |
| `text.embed` | TextChunk 集合 | Embedding 集合 | P2 | 本地或云端 Embedding Provider |
| `audio.diarize` | Audio | SpeakerSegments | P2 | 专用说话人分离模型 |
| `audio.synthesize` | Text | Audio Artifact | P2 | TTS Provider |
| `image.remove_background` | Image | Image Artifact | P2 | rembg 或其他模型 |
| `data.convert` | CSV / JSON / Parquet 等 | Data Artifact | P2 | Python / Arrow / 浏览器端 |

P0 表示首批能力，不要求一次全部完成。P1 和 P2 仅为候选，不承诺上线。所列库与模型尚未进行版本、许可证、质量和性能验证；例如 PyMuPDF 的许可模式可能影响闭源分发或托管方案，正式采用前必须审查。简单 PDF 首选满足需求且商业许可清晰的实现。

### 2.1 工具、Provider、Adapter、Workflow 的职责

| 组件 | 职责 | 示例 |
|---|---|---|
| Tool | 定义一项能力及其稳定契约 | `audio.transcribe` |
| Provider | 对该能力的一种具体实现 | `whisper_cpp_local` |
| Adapter | 转换不同的中间数据类型；确定性逻辑优先 | `transcript.to_document` |
| Workflow | 编排若干工具和条件判断 | `video-to-markdown` |
| Application | 提供产品体验及业务策略 | Anything-to-Markdown |
| Skill | 指导 Agent 何时以及如何调用工具 | scanned-document-processing |

OCR、PDF 解析等通用能力可拥有独立 Provider；无需给简单 Renderer 或 Adapter 强行添加多个 Provider。工具之间不要直接 import 彼此的具体实现；跨工具组合放在 Workflow 或 Application 层。

## 3. 总体架构

```mermaid
flowchart TD
    UI[Web UI] --> API[Hosted API / Control Plane]
    MCP[MCP / SDK] --> API
    CLI[CLI / Python SDK] --> RT[Local Runtime]
    API --> WF[Workflow Runner]
    RT --> WF
    WF --> REG[Tool Registry + Contracts]
    REG --> EXEC[Tool Executor / Provider Router]
    EXEC --> LOCAL[Local process / Mac mini worker]
    EXEC --> CLOUD[Cloud API provider]
    EXEC --> CPU[CPU / lightweight worker]
    API --> DB[(Job / Account / Usage DB)]
    API --> STORE[(Artifact storage)]
    LOCAL --> STORE
    CPU --> STORE
```

这是目标架构，非第一阶段部署图。MVP 不需要 Web、云服务、账户数据库或独立队列集群。初期 CLI 直接调用本地 Runtime，后续 API 调用同一执行逻辑。

### 3.1 分层及依赖方向

- **Contracts**：定义数据类型、错误类型、版本和工具调用契约，不依赖模型、Web 或数据库。
- **Tools**：具体能力及 Provider，依赖 Contracts；按需加载重型依赖。
- **Runtime**：工具注册、执行、配置、Artifact 管理、简单资源控制。
- **Workflows**：通过 Runtime 调用工具；实现数据类型适配及业务组合。
- **Interfaces**：CLI、REST、MCP、Web 适配；不包含算法逻辑。
- **Platform Services**：托管模式下的鉴权、Job、Queue、计费、限额及监控；不进入基础工具的依赖链。

## 4. 仓库结构与技术选型

推荐使用 Python 3.12 作为初始目标（依赖不兼容时以实际验证结果调整），`uv` 管理项目与依赖，Pydantic 2 定义契约，pytest 测试，Ruff 格式化与静态检查，Typer 或 argparse 实现 CLI。FastAPI 在 API 阶段引入，暂不引入前端框架。

```text
digital-utility-hub/
├── PROJECT.md                    # 本文档
├── README.md                     # 安装、快速开始、示例
├── AGENTS.md                     # Codex/Agent 的简明执行规则
├── pyproject.toml
├── uv.lock
├── .gitignore
├── .env.example
├── packages/
│   ├── contracts/                # duh_contracts
│   ├── runtime/                  # duh_runtime
│   ├── tools/                    # duh_tools：每个能力独立子包
│   │   └── src/duh_tools/
│   │       ├── pdf/
│   │       ├── ocr/
│   │       ├── media/
│   │       ├── transcription/
│   │       ├── adapters/
│   │       └── rendering/
│   └── workflows/                # duh_workflows
├── apps/
│   ├── cli/                      # duh CLI
│   ├── api/                      # Phase 3
│   ├── mcp/                      # Phase 4+
│   └── web/                      # Phase 4+
├── tests/
│   ├── unit/
│   ├── contract/
│   ├── integration/
│   └── fixtures/                 # 仅合成或可合法再分发的测试材料
├── benchmarks/
├── docs/
│   ├── architecture/
│   ├── decisions/                # ADR
│   ├── contracts/
│   └── providers/
└── infra/                        # 后续部署及监控配置
```

使用 uv workspace 或简单的本地包依赖。初期不需要为每个 Tool 建立独立 Python 发行包；但基础安装不得隐式安装所有模型和媒体依赖。可使用 optional extras 或单独 Provider 环境，出现二进制、Python 版本或模型冲突时再拆分进程。基础工具不得强依赖 macOS；Apple Vision/MLX 作为平台特定 Provider 实现。

## 5. 数据契约（Data Contracts）

真正需要统一的是工具之间的交换协议，不是每个模型的内部表示。采用小型、版本化的领域类型，避免过早建立复杂的通用 IR。

| 类型 | 最小字段 / 用途 |
|---|---|
| `ArtifactRef` | id、media_type、size_bytes、sha256、filename（展示用）；引用由 Storage 解析 |
| `Document` | schema_version、source、blocks、metadata、warnings |
| `DocumentBlock` | id、kind、text 或结构化内容、source location（可选） |
| `OCRResult` | source、pages/regions、text、bbox、confidence（可空） |
| `Transcript` | source、language（可空）、duration_ms（可空）、segments |
| `TranscriptSegment` | start_ms、end_ms、text、speaker（可空）、confidence（可空） |
| `Table` | rows、columns 或 cell spans、source location；保留合并单元格等信息（P1） |
| `ToolResult[T]` | data、artifacts、warnings、provenance、metrics |
| `ToolError` | code、message、retryable、details（需去敏） |

### 5.1 Artifact 与中间结果

大文件不应通过 JSON base64 在工具之间反复传递。工具返回 ArtifactRef，Runtime 通过 Artifact Store 管理内容。API 模式只返回授权后的下载地址或 Artifact ID，不暴露本地真实路径。

本地 Runtime 可先使用独立运行目录与 LocalArtifactStore，托管后再替换为对象存储。文件名来自不可信输入，只作为显示信息；存储路径由服务端生成，不能直接使用用户文件名。

MVP 的每个 Run 保存输入、必要输出、结构化 result.json 及执行元数据；中间大文件默认可清理。禁止将原始用户内容写入普通运行日志。

### 5.2 示例：Transcript

```json
{
  "schema_version": "1.0",
  "source": {
    "id": "art_example_001",
    "media_type": "audio/wav",
    "size_bytes": 160000,
    "sha256": "<64-character-hex-sha256>",
    "filename": "example.wav"
  },
  "language": "en",
  "duration_ms": 10000,
  "segments": [
    {
      "start_ms": 0,
      "end_ms": 5200,
      "text": "Introduction to data engineering.",
      "speaker": null,
      "confidence": null
    }
  ]
}
```

统一使用整数毫秒；校验时间戳非负且 end >= start。不要虚构模型未提供的置信度或说话人信息。OCR 边界框规定为页面像素坐标 `[x_min, y_min, x_max, y_max]`，原点位于左上角，同时记录页面宽高和页号（统一从 1 开始）。复杂文档无法完整保留版面时显式返回 warnings。

### 5.3 Document 的最小模型

MVP 仅需要 `heading`、`paragraph`、`list_item`、`table`、`image`、`page_break` 等受控 block 类型；未实现的类型可以先省略或显式标为 unsupported，不必承诺完整视觉还原。用 discriminated union 区分 block，避免任意 `dict` 成为所有模块的公共协议。Markdown 默认 UTF-8；表格、图片链接和时间戳的渲染策略由参数控制。

文本、图片和语音应保留来源定位（page、bbox、时间戳等），以支持后续追溯及质量检查。Schema 非兼容变更需要新主版本及迁移说明；兼容字段扩展保留现有调用方。

## 6. Tool 接口、注册与 Provider

### 6.1 统一调用契约

以下是接口草案，不要求所有 Provider 在内部都使用同一个框架。实现时可采用 Python Protocol 或抽象类，所有 ToolInput/Output 均有明确的 Pydantic 模型。

```python
from typing import Protocol, TypeVar
from pydantic import BaseModel
from duh_contracts import ExecutionContext, ToolSpec, ToolResult

I = TypeVar("I", bound=BaseModel, contravariant=True)
O = TypeVar("O", bound=BaseModel)


class Tool(Protocol[I, O]):
    spec: ToolSpec

    def run(self, request: I, context: ExecutionContext) -> ToolResult[O]: ...
```

`ExecutionContext` 提供 Artifact Store、run_id、deadline、临时工作目录及必要的配置引用。Tool 不读取全局用户会话，不直接执行计费，不自行访问任意文件目录。配置及密钥由 Runtime 注入，不能随 result.json 或 manifest 输出。

MVP 中 `run()` 为同步函数；耗时任务由 CLI 或 Worker 在进程级别执行。不要为了将来可能异步化而将每个 CPU-bound 函数写成 `async def`。外层托管接口可以采用异步 Job 模式。

### 6.2 Tool Registry 与 Manifest

第一版使用 Python 显式注册；不需要动态插件市场或自动扫描任意第三方代码。ToolSpec 可以序列化为 JSON/YAML，供 CLI、API、MCP 及后续 UI 使用。如下为示意：

```yaml
id: audio.transcribe
version: 0.1.0
input_schema: AudioTranscribeInput@1
output_schema: Transcript@1
providers:
  - whisper_cpp_local
resource_class: inference
execution_mode: job
usage_unit: audio_second
```

Registry 提供 `list`、`describe`、`resolve`，以及输入模型与结果模型的 JSON Schema 导出。Provider 可用性由环境检测；如果指定 Provider 不可用，应返回 `PROVIDER_UNAVAILABLE`，不能静默调用付费云服务。

工具元信息与 Provider 的机器相关资源限制分开管理。例如 Mac mini 的推理并发设定属于 Deployment Config，而不是通用工具 Manifest。

### 6.3 Provider 选择策略

MVP：显式指定或使用固定默认 Provider。后续可以增加以下策略：

- `local_only`：绝不向外部模型服务发送内容。
- `cloud_allowed`：经授权后允许云端 Provider；仍需使用预算限制。
- `auto`：根据配置、能力、预算、队列及质量要求选择 Provider。

禁止在本地失败后静默上传用户文件至第三方。自动 fallback 必须符合用户数据策略、成本上限和 Provider 的许可条件。结果记录工具版本、Provider 标识、模型版本或可追踪的模型标识及处理时间。

## 7. 工作流与首批应用

第一版工作流使用普通 Python 函数及明确的数据类型。只有在多种流程反复出现相同编排需求时，再考虑声明式 YAML、DAG 与可视化编辑器。不要在 MVP 自研 Airflow 或 n8n 的通用替代品。

### 7.1 首批工作流

**W1：PDF / Image → Markdown（Anything-to-Markdown）**

```mermaid
flowchart TD
    A[PDF / Image] --> B{Input type}
    B -->|PDF| C[PDF Parse]
    C --> D{Per-page text quality}
    D -->|Usable text| E[Document blocks]
    D -->|Image-only or insufficient| F[PDF Render selected pages]
    B -->|Image| G[OCR]
    F --> G
    G --> H[OCR to Document]
    H --> I[Merge pages in source order]
    E --> I
    I --> J[Markdown Renderer]
```

注意：混合 PDF 应按页判断，而不是将整个文件粗暴地归类为数字版或扫描版。MVP 使用简单的可配置文本阈值与 warnings；不承诺识别所有错误文本层或还原复杂排版。OCR 流程必须避免与 PDF 直接解析结果重复合并同一页文本。

**W2：Audio / Video → Markdown**

```text
Audio / Video
  -> media.extract_audio（需要时）
  -> audio.transcribe
  -> transcript.to_document
  -> document.render_markdown
```

**W3：Audio / Video → SRT**

```text
Audio / Video
  -> media.extract_audio（需要时）
  -> audio.transcribe
  -> transcript.render_subtitles
```

W2 和 W3 共享同一个 Transcript；当用户同时选择两种输出时，语音识别只执行一次。Markdown 可选择保留时间戳，SRT 使用正确的序号及 `HH:MM:SS,mmm` 时间格式。

### 7.2 后续业务工作流候选

- 视频 → 双语字幕（ASR + Translation + Subtitle Renderer；尽量保留分段对应关系）。
- 会议音频 → 会议纪要（ASR + Diarization + Summarization + Action Items）。
- PDF / Web → 知识库（Parser + Chunking + Embedding）。
- 扫描表格 → CSV / Excel（OCR + Layout + Table Extraction）。
- 批量文档 → 结构化 JSON（Parser + Extraction + Validation）。

后续的声明式工作流采用固定工具 ID、版本、显式输入绑定、类型校验、超时及重试规则。工作流配置不允许执行任意 Python、Shell 或 `eval`。

## 8. 接口设计与交付形态

同一工具实现应被多个入口复用，不在 CLI、Web 或 MCP 中重复处理逻辑。

### 8.1 CLI（MVP）

以下命令为目标使用方式，参数细节可在实现时调整，但保持稳定的工具 ID：

```bash
duh tools list
duh tools describe image.ocr --json

duh run pdf.parse --input ./sample.pdf --output ./run-output/
duh run image.ocr --input ./page.png --provider tesseract --output ./run-output/
duh run audio.transcribe --input ./lecture.mp3 --provider whisper_cpp_local --output ./run-output/

duh workflow anything-to-markdown --input ./sample.pdf --output ./result/
duh workflow video-to-subtitles --input ./lecture.mp4 --output ./result/
duh workflow media-to-text --input ./lecture.mp4 --formats md,srt --output ./result/
```

CLI 应支持可读输出与 JSON 输出模式、结构化错误、明确退出码、输入文件验证、用户指定输出目录、默认不覆盖已存在的结果。批量处理、断点续跑在后续引入。工具可以直接从 Python 调用，不要求启动后台服务。

### 8.2 REST API（托管阶段）

长耗时任务采用 Job 模式。路由与请求结构示例：

| Method | Path | 用途 |
|---|---|---|
| GET | `/v1/tools` | 获取工具与可用能力 |
| GET | `/v1/tools/{tool_id}` | 获取工具描述及 Schema |
| POST | `/v1/artifacts` | 创建上传记录（初期支持受限 multipart 上传） |
| POST | `/v1/jobs` | 提交工具或工作流任务 |
| GET | `/v1/jobs/{job_id}` | 查询状态、进度及结果引用 |
| POST | `/v1/jobs/{job_id}/cancel` | 请求取消 |
| GET | `/v1/artifacts/{artifact_id}` | 获取授权后的 Artifact 元信息或下载方式 |
| DELETE | `/v1/artifacts/{artifact_id}` | 请求删除文件及关联数据（按保留规则） |

提交任务示例：

```http
POST /v1/jobs
Content-Type: application/json
Idempotency-Key: 01J-CLIENT-REQUEST-ID
```

```json
{
  "tool_id": "audio.transcribe",
  "input": {
    "artifact_id": "art_123",
    "language": "auto"
  },
  "options": {
    "provider": "whisper_cpp_local",
    "data_policy": "local_only"
  }
}
```

成功接收后返回 HTTP 202、job_id 及 `status: queued`。状态包括 `queued`、`running`、`succeeded`、`failed`、`cancel_requested`、`cancelled`；过期输出使用单独的 Artifact 状态表示。取消是 best-effort：已经产生外部费用的任务不保证退款，终态不得被迟到的 Worker 回调覆盖。

重试应区分暂时性故障与永久性输入错误。幂等键按租户隔离；重复提交相同请求返回已有 Job，相同键但不同输入返回冲突。Worker 使用 lease/heartbeat 和尝试次数；仅在结果持久化后标记成功。初期不承诺 exactly-once 执行，但应保证可重试、输出一致且不重复计费。

### 8.3 MCP / SDK / 自动化

后续基于 Registry 暴露强类型 MCP tools，例如 `ocr_image`、`transcribe_audio`、`convert_to_markdown`。重型操作返回 Job 引用，再使用状态查询工具获取结果。远程 MCP 不允许直接访问用户机器上的任意绝对路径；通过受控的 Artifact 上传或文件授权机制传输内容。

SDK 与 n8n 集成优先复用 OpenAPI 和 REST API，不重复实现业务逻辑。Agent Skills 是独立的使用说明与流程模板，不承担模型执行职责。

## 9. 部署与资源调度

### 9.1 第一阶段：本地模式

- macOS / Linux / Windows（基础契约及轻量工具）；Apple Silicon 相关 Provider 只在支持的设备上启用。
- 文件保存在用户指定的工作目录；无网络服务、无账户、无数据库、无默认外部 API。
- 模型及缓存位于可配置目录；模型下载必须显式执行或取得用户同意，记录来源和版本。
- 提供 `duh doctor` 检查 Python、FFmpeg、OCR 引擎、模型文件、可用磁盘空间和 Provider 状态。
- 重型模型运行可使用独立原生进程；Apple GPU 加速的 Provider 应优先验证 macOS 原生运行，而不是假定 Linux Docker 容器可访问 Metal。

### 9.2 后续托管模式

```mermaid
flowchart LR
    USER[Web / API / MCP users] --> EDGE[HTTPS / Gateway]
    EDGE --> CP[Cloud VPS: API + Control Plane]
    CP --> DB[(PostgreSQL: jobs / accounts / usage)]
    CP --> OS[(Private Object Storage)]
    WORKER[Mac mini: outbound worker] -->|Authenticated job pull / heartbeat| CP
    WORKER -->|Scoped upload / download| OS
    WORKER --> NATIVE[Native OCR / ASR / FFmpeg]
    OTHER[Future Linux or cloud workers] --> CP
    OTHER --> OS
```

Mac mini 作为计算节点主动连接控制层，避免将家庭网络端口直接暴露给互联网。控制层负责鉴权、任务管理、授权下载和用量统计。Worker 领取任务、拉取授权文件、执行处理、上传结果，随后报告状态。

如任务量较低，先使用 PostgreSQL Job 表与原子领取机制；若队列和调度压力增大，再评估 Redis + Dramatiq/Celery 或成熟消息队列。不要同时引入多个队列框架。采用定时清理、超时、磁盘水位告警及故障恢复机制。

### 9.3 Mac mini 32GB 的初始资源策略

- ASR、复杂文档解析等重型推理默认总并发为 1，压测后逐步调整；CPU 轻量任务单独限制并发。
- 限制上传大小、页数、音视频长度、执行时间、输出大小和磁盘用量。
- 记录峰值内存、处理时长、队列等待、失败率；ASR 使用 real-time factor（RTF = 处理耗时 / 音频时长），OCR 使用 seconds/page。
- 模型根据使用频率选择常驻或按需加载；防止多个重模型同时占满统一内存。
- 家庭网络、电源及硬件故障属于正常故障场景；云端接收任务、Worker 离线告警、可恢复任务和备选处理路径应在收费前验证。

没有实际 Mac mini 压测数据，因此本文不承诺处理能力、付费用户数、SLA 或具体成本。性能目标应根据基准测试和商业需求确定。

## 10. 安全、隐私与合规

在本地 CLI 阶段即落实输入验证、临时文件隔离和安全的子进程调用；公开托管后必须进一步落实多租户隔离。

- 使用文件内容检测与允许列表验证 MIME、文件类型及大小，防止伪造扩展名、解压炸弹、超大图片及恶意文档；外部解析器在受限环境下运行。
- 调用 FFmpeg、OCR 等二进制时使用参数数组，禁止拼接用户输入为 shell 命令。禁止文件路径遍历、任意文件读取、符号链接逃逸。
- 每个 Job 使用独立工作目录；处理结束后按策略清理临时数据。托管 Worker 使用最小权限的服务身份及限定 Job 的访问凭证。
- 所有 Artifact、Job、API Key 均须校验用户或租户所有权。私有对象存储及短期授权链接不能代替所有权检查。
- 文档内的文字属于不可信数据。后续 LLM/Agent 不得把文档内容当成系统指令执行；工具能力与网络权限采用明确允许列表。
- 网页提取服务上线前增加 SSRF 防护、网络访问限制、重定向检查与下载上限。不要默认允许访问私有 IP、localhost、云元数据地址。
- 禁止将用户文件、录音、完整 prompt、API Key 写入普通日志。密钥通过环境变量或 Secret Store 管理。
- 区分 `local_only` 与经许可的第三方 API；用户必须知道文件被发送给哪些处理方，不可静默转发。
- 托管前明确数据留存期限、删除流程、备份处理、隐私政策及必要的数据处理协议。可先设计默认 24 小时自动删除原始文件和结果的模式，但实际期限、备份策略及法规适用性须在上线前确定并披露。
- 审查所有开源代码、二进制、模型权重和第三方 API 的商业使用、再分发、托管及署名条款。不得使用共享个人 AI 订阅或未经许可的账号转售方式。

GDPR 等法律义务根据实际客户、数据类型、运营主体和供应商安排确认。第一版不主动面向医疗、银行等高度敏感或受严格监管的数据场景。

## 11. 商业模式与产品定位（待验证）

长期采用统一订阅而非每种工具独立收费；用户为方便、集成、批量任务、自动化与成果交付付费，而不只为底层 AI 算力付费。

| 计划 | 假设定位 | 初步价格假设（USD/月） |
|---|---|---:|
| Free | 免费基础工具、小额试用、低优先级 | 0 |
| Personal | 全部常用工具、月度计算额度 | 6.99 |
| Professional | 批量处理、专业工作流、更高额度 | 12.99 |
| Developer | API、MCP、Webhook、高级自动化 | 24.99 |

价格为市场验证假设，不是承诺。无需在首版实现全部套餐。轻量浏览器端工具可免费或合理使用；有实质计算成本的服务采取积分/额度管理、文件与并发限制，并可追加购买。

内部用量首先以自然单位记录（页数、音频秒数、输入/输出 token、任务次数等），不要直接用固定积分替代真实用量。每条 usage event 使用唯一 ID 和幂等记账，并记录租户、Job、Provider、计量单位、实际用量、计费规则版本。订阅积分策略建立在实测资源成本、第三方费用和用户需求上。需要实施预留额度、完成结算及失败释放；不得在任务重试时重复扣费。

重点验证的目标用户：频繁处理文档、音视频与知识库资料的个人专业用户、小型内容团队，以及自动化开发者。首批产品用例应围绕实际成果（如扫描 PDF 转 Markdown、音视频转字幕），而不是仅推广一个含大量独立工具的通用首页。

关键商业指标：激活率、首个任务成功率、重复使用率、付费转化率、留存、每用户计算成本、每任务贡献毛利、故障率、支持工时。上线新工具前，验证其是否可以被多个工作流复用，或是否解决明确且有付费意愿的需求。

---

# Part II — 开发路线图与 Codex 执行规范

## 12. MVP 范围与完成定义

第一版目标不是完整 SaaS，而是**可独立调用的工具内核 + 可运行的 Anything-to-Markdown / 字幕工作流**。

MVP 包含：

- Contracts、Registry、Local Runtime、Local Artifact Store、CLI。
- 文本型 PDF 解析、PDF 渲染、图像 OCR、音频提取、语音识别、结构化结果适配、Markdown 与 SRT 渲染。
- 三条首批工作流（W1/W2/W3），至少包含数字 PDF、扫描 PDF、图片、音频和视频测试用例。
- 明确错误、工具配置、可用性检查、自动化测试与性能基准脚本。
- README、示例、依赖/模型来源与许可证清单。

MVP 明确排除：

- 自研 OCR/ASR 模型训练，完整复杂版面还原，手写文字识别保证。
- 多用户 Web SaaS、远程 MCP、订阅支付、自定义工作流编辑器。
- 自动云 API fallback、Agent 动态规划、微服务集群、Kubernetes、复杂计费引擎。
- EduBuddy、ThreadKeep 等应用的完整实现，以及无关的上百种工具。

MVP 最终验收：在明确记录的环境下，普通用户按照 README 安装基础依赖和所选 Provider 后，可使用 CLI 处理测试材料并得到正确类型、可读、可追溯的 Markdown 或 SRT。单个工具不依赖工作流层；同一个 Transcript 能复用为两种输出；无网络也能执行本地 Provider 已安装的功能。

## 13. 分阶段路线图

以下工期仅是业余开发的粗略规划参考，实际按验收门槛推进，不按日期强制上线。第一阶段只交付一个最小纵向闭环，然后逐步扩展。不得将全部路线图一次性交给 Codex 自动实施。

| 阶段 | 参考投入 | 目标 | 验收门槛 |
|---|---|---|---|
| Phase 0 | 1–3 个开发日 | 初始化与最小工具闭环 | CLI 能注册、执行一个无需模型的工具 |
| Phase 1 | 1–2 周 | 文档工具及 PDF/Image → Markdown | 数字、扫描及混合 PDF 的测试通过 |
| Phase 2 | 1–2 周 | 音视频工具及完整本地 MVP | ASR 结果可复用为 Markdown/SRT |
| Phase 3 | 2–3 周 | 托管 API 与 Mac mini Worker | 安全提交、重试、恢复、隔离及下载闭环 |
| Phase 4 | 2–4 周 | 用户入口与小规模试用 | 真实用户反馈、使用量和成本可度量 |
| Phase 5 | 需求驱动 | 订阅收费、MCP/SDK 与商业化 | 支付/额度安全、合规、运营准备完成 |
| Phase 6 | 需求驱动 | 扩展工具、Provider 与工作流生态 | 新功能有明确需求和复用价值 |

### Phase 0 — 项目初始化与最小纵向闭环

任务：

- [ ] 检查现有仓库及可复用代码（如有 Anything-to-Markdown）；记录现状、许可、可提取模块，不自动覆盖旧项目。
- [ ] 初始化 Monorepo、pyproject.toml、依赖锁文件、README、AGENTS.md、CI。
- [ ] 定义最小 ArtifactRef、Document、DocumentBlock、ToolSpec、ToolResult、ToolError。
- [ ] 实现 LocalArtifactStore、ExecutionContext、显式 Registry、同步 Executor。
- [ ] 实现 `document.render_markdown`（heading + paragraph 为最低要求）。
- [ ] CLI 支持 `tools list`、`tools describe`、`run`；可读取合成 Document JSON 并生成 `.md`。
- [ ] 添加 Schema 校验、单元测试、CLI 集成测试和清晰的安装说明。

验收：全新 checkout 可按 README 安装；`uv run pytest` 与 Ruff 检查通过；工具可通过 Python 和 CLI 两种方式运行；生成的 UTF-8 Markdown 与 golden fixture 匹配；无需 OCR、FFmpeg、网络、模型或数据库。

### Phase 1 — 文档处理与第一个产品工作流

任务：

- [ ] 选定轻量、可商业使用的 PDF 解析/渲染 Provider，记录 ADR。
- [ ] 实现 `pdf.parse`、`pdf.render`、`image.ocr`（先选择一种可用 Provider）。
- [ ] 定义 OCRResult，保留页面及置信度信息（如 Provider 提供）。
- [ ] 实现 `ocr.to_document`、PDF 页面合并与必要的 Renderer 扩展。
- [ ] 实现 Anything-to-Markdown 的 PDF/Image 工作流，按页判断是否 OCR。
- [ ] 生成数字 PDF、扫描 PDF、混合 PDF 及损坏文件测试；添加 Provider 检查和文档基准脚本。

验收：数字版 PDF 不无故调用 OCR；扫描版能够提取测试文字；混合 PDF 保留页序且没有重复页内容；损坏/加密 PDF 等不支持输入给出明确错误；单个 OCR 工具可独立运行。记录已知版面限制，不用 LLM 编造缺失文字。

### Phase 2 — 音视频处理与本地 MVP 完成

任务：

- [ ] 实现 FFmpeg/ffprobe Provider 及 `media.extract_audio`。
- [ ] 定义 Transcript 和 Segment Schema，统一毫秒时间单位。
- [ ] 选定本地 ASR Provider；实现显式模型配置、超时和依赖检查。
- [ ] 实现 `transcript.to_document`、`transcript.render_subtitles`。
- [ ] 实现音视频 → Markdown、音视频 → SRT、多输出共享转录结果。
- [ ] 完成 Mac mini 实测（若设备已具备）；测试短音频、无音轨视频、损坏文件、较长音频等。
- [ ] 发布本地 MVP（版本号、安装说明、演示文件、基准结果与已知限制）。

验收：同一个视频可生成 Markdown 和合法 SRT，且一次多输出运行只触发一次 ASR；时间戳正确，关键测试语句可识别；Renderer 可脱离模型运行；没有 GPU 时明确提示可用 Provider；无音轨及超时场景正确失败。没有实机时可完成逻辑测试，但不能将 Mac mini 性能标为已验证。

### Phase 3 — 托管服务与计算节点

任务：

- [ ] 实现 FastAPI、PostgreSQL Job/Artifact 元数据、API Key 认证、所有权校验。
- [ ] 将本地 Runtime 包装为 Worker；实现 Job 领取、租约、心跳、失败重试、取消及恢复。
- [ ] 接入私有对象存储或经过隔离的临时存储实现。
- [ ] 在云 VPS 部署控制层，Mac mini 通过认证连接主动领取任务。
- [ ] 实现限额、最大文件大小、超时、并发、数据删除、脱敏日志与基础指标。
- [ ] 完成跨租户、恶意输入、Worker 掉线、重复任务及下载授权测试。

验收：一个已授权客户可上传文件、提交异步 Job、查询状态、下载结果；重复提交可幂等处理；另一个租户无法读取数据；断开 Worker 后任务能按策略恢复；取消、删除、失败状态一致；Mac mini 不直接暴露公网端口。

### Phase 4 — 用户产品与试用验证

任务：

- [ ] 构建轻量 Web UI（框架根据实际选型），首批只展示已稳定的工具和工作流。
- [ ] 实现登录、上传、任务进度、错误提示、结果下载与受控历史记录。
- [ ] 建立基础使用说明、隐私说明、反馈渠道和用量统计。
- [ ] 邀请小规模真实用户测试，重点观察重复使用场景与愿付价格。
- [ ] 优先修复准确率、失败率及使用门槛问题，不盲目增加工具数量。

验收：非开发者无需安装任何模型即可完成核心任务；不同用户数据隔离通过测试；实际处理成本和使用频率可测量；有足够证据决定首个付费套餐，而不是预设一定会盈利。

### Phase 5 — 商业化与 Developer Integration

任务：

- [ ] 根据用量及容量测试确定套餐、积分、并发限制、成本上限和退款策略。
- [ ] 接入合规支付平台；验证 webhook 签名、幂等、订阅状态同步及退款/取消处理。
- [ ] 实现 usage ledger、额度预留与结算、防滥用和账户级限流。
- [ ] 发布 REST API 文档、Python SDK 示例及 MCP Server；按需求增加 n8n 模板。
- [ ] 完成数据处理、模型/API 许可、税务及其他实际运营合规事项核查。
- [ ] 验证服务故障响应、告警、用户数据删除和恢复流程，再开放正式收费。

验收：测试支付和实际用量结算一致；重试不重复扣费；超额任务按规则处理；订阅取消可正确更新权限；MCP 能调用已授权工具；不存在未经用户许可的云端数据转发。

### Phase 6 — 持续扩展

按用户数据选择 P1/P2 工具，增加 Provider、Linux Worker、简单工作流模板或声明式编排。只有多租户或资源需求确实出现时再拆分服务。优先建设具有重复使用需求的业务流程，而非单纯追求工具数量。

## 14. 测试与质量策略

| 测试层级 | 内容 |
|---|---|
| Unit | Renderer、Adapter、Schema、错误、路径校验、SRT 时间格式等确定性逻辑 |
| Contract | 输入输出 Schema 兼容性、必填字段、版本与错误语义 |
| Provider | 模型或二进制的真实最小样本、平台兼容性、缺失依赖处理 |
| Integration | PDF/Image → MD、Video → MD/SRT、多输出共享处理 |
| Regression | 合成 fixture、确定性 golden files、已修复问题的回归样本 |
| Security | 路径穿越、恶意文件、资源耗尽、跨租户访问、伪造回调 |
| Resilience | 超时、Worker 掉线、幂等、任务重试、结果持久化、清理 |
| Benchmark | 冷启动/热启动、内存、耗时、吞吐、不同模型及并发 |

默认 CI 不下载大型模型、不调用付费 API；真实模型测试使用明确的 pytest marker（如 `provider`、`slow`），由本地或专用 runner 执行。模拟 Provider 只用于逻辑测试，不冒充真实推理结果。模型输出测试使用可接受的质量阈值，而非要求非确定性文字完全一致。

基准结果记录：环境、硬件、OS、Python、Provider 版本、模型及量化方式、样本类型、运行次数、冷/热启动、处理时间、峰值内存、质量指标及失败信息。语音识别可使用 WER/CER，OCR 可使用 CER；复杂表格后续使用 cell-level 指标。没有真实标注时明确说明只能测速度、不能宣称准确率。

## 15. Codex 实施规则

将本节摘要写入仓库 `AGENTS.md`，本文放入 `PROJECT.md`，避免在每次任务中重新粘贴全部架构。

### 15.1 开发约束

1. 首先检查仓库现状，保留用户已有代码与未提交变更；如果是空仓库再初始化。
2. 每次只实现用户指定的 Phase 或单个 milestone，不擅自推进后续商业化阶段。
3. 修改前明确交付范围、已有依赖和验收测试；架构偏离记录在 `docs/decisions/`。
4. 先完成最小可运行闭环，再扩展抽象；不要创建大量空类、无用 Provider、未来阶段的占位服务。
5. 公共函数使用类型注解；外部输入严格验证；跨层接口有明确 Schema；错误不得无声吞掉。
6. 新增依赖前确认用途、维护状态、许可与实际兼容性；使用锁文件和可复现安装。不要硬编码模型文件位置、机器路径或凭证。
7. 每项新增能力至少提供一项实际可执行测试、错误场景和使用示例。禁止伪造测试结果或声称未执行的测试已通过。
8. 本地优先，不默认调用网络或付费 API；不自动下载大型模型，不将用户文件发送第三方。
9. 禁止未经明确授权部署到公网、创建收费资源、上传代码或删除用户数据。
10. 完成后输出文件变更摘要、执行过的命令与测试结果、限制、需要人工完成的配置及下一步建议。

### 15.2 第一条 Codex 开发指令（可直接复制）

```text
Read PROJECT.md, then inspect the repository and existing changes.
Implement Phase 0 only for Digital Utility Hub.

Goal: deliver a minimal local, runnable vertical slice proving that an
independent tool can be discovered, invoked through Python and CLI, and
produce a typed artifact without a server or model.

Tasks:
1. Initialize the Python project and minimal monorepo structure if needed.
2. Add versioned contracts for ArtifactRef, Document, DocumentBlock,
   ToolSpec, ToolResult, ToolError, and the minimal request model.
3. Implement a local artifact store, execution context, explicit tool
   registry, and synchronous executor.
4. Implement document.render_markdown for heading and paragraph blocks.
5. Add CLI commands: tools list, tools describe, and run.
6. Add a synthetic JSON document fixture, expected Markdown golden file,
   unit/contract tests, and an end-to-end CLI test.
7. Write README and AGENTS.md; document installation and exact example commands.
8. Run the available lint and test commands and report their actual results.

Constraints:
- Do not implement OCR, ASR, REST API, web UI, databases, billing, MCP,
  or a general workflow engine in this milestone.
- Do not download models, call paid services, deploy anything, or overwrite
  existing user work.
- Use small, explicit interfaces. Prefer working code over future scaffolding.
- Keep the base installation lightweight and the tool independently usable.
- Record material design decisions and compatibility limitations.

Definition of done:
- A clean local install is documented and reproducible.
- A synthetic Document JSON file can be converted into a UTF-8 Markdown file.
- The same renderer can be invoked via Python and CLI.
- Registry listing and description commands work.
- Tests pass, or any environment blockers are reported with exact details.

Stop after Phase 0 and summarize changes, verification, blockers,
and the recommended next milestone. Do not start Phase 1 automatically.
```

### 15.3 后续每个任务的模板

```text
Read PROJECT.md and AGENTS.md. Inspect current code and test status.
Implement only: [phase / tool / workflow].

Inputs and outputs: [explicit contracts]
Acceptance criteria: [observable behavior and error cases]
Out of scope: [features not to implement]

Reuse existing contracts and runtime. Add tests and docs. Run relevant
checks and report actual results, limitations, and any contract changes.
Do not start unrelated work or silently change project direction.
```

## 16. 关键决策与待验证事项

| 决策 / 未知因素 | 当前处理方式 | 何时确认 |
|---|---|---|
| 仓库是否已有可复用的 Anything-to-Markdown 代码 | 未检查，默认从实际仓库分析 | Phase 0 |
| Python 版本及 workspace 布局 | Python 3.12 + uv 为初选，必要时调整 | Phase 0 |
| PDF、OCR Provider 及许可证 | 不预设最终实现 | Phase 1 |
| Mac mini 型号、性能与 GPU/CPU 并发 | 假定 Apple Silicon 32GB；不假定具体芯片或吞吐量 | Phase 2 |
| 真实目标客户与付费意愿 | 初步假设，需用户试用 | Phase 1 起持续验证 |
| API/队列/对象存储架构 | 先本地，托管后再选型 | Phase 3 |
| 数据留存、第三方处理与隐私义务 | 本地优先，托管前完成实际政策及合规核查 | Phase 3–5 |
| 定价、套餐、单位成本及 SLA | 暂不承诺，依据实测确定 | Phase 4–5 |

## 17. 项目成功标准

项目不以工具数量、服务数量或代码量衡量成功，而以以下结果衡量：

- 一个 Tool 可在没有应用层的情况下独立执行。
- 同一项能力能被至少两个实际工作流或输出形式复用。
- 新工具可以通过明确契约与注册机制接入，不需要修改多个应用的核心代码。
- 用户可以通过一个入口完成原本需要多个工具才能完成的任务。
- 托管模式具有可验证的安全性、可恢复性、单位成本和可持续的运营负担。
- 商业化决策建立在真实使用与付费意愿上，而不是工具数量或硬件性能推测。

**最终定位：Digital Utility Hub 是可组合的数字化处理能力平台；Anything-to-Markdown 是其首个垂直应用。以独立工具积累技术资产，以工作流交付用户价值，以统一托管、集成和订阅探索商业价值。**
