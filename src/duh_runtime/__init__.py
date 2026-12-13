from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from pydantic import ValidationError

from duh_contracts import (
    ArtifactRef,
    Contract,
    ExecutionContext,
    Tool,
    ToolFailure,
    ToolResult,
    ToolSpec,
)
from duh_contracts.documents import FileInput, OCRProvider
from duh_tools.ocr import ImageOCR, OCRToDocument
from duh_tools.paddle_ocr import PaddleOCRProvider
from duh_tools.pdf import ParsePDF, RenderPDF
from duh_tools.rendering import MarkdownRenderer
from duh_tools.tesseract import TesseractProvider


class LocalArtifactStore:
    def read(self, ref: ArtifactRef) -> bytes:
        content = self.resolve(ref).read_bytes()
        if sha256(content).hexdigest() != ref.sha256:
            raise ToolFailure("INVALID_INPUT", "Artifact checksum mismatch.")
        return content

    def __init__(self, directory: Path) -> None:
        self.directory = directory

    def put(self, content: bytes, media_type: str, filename: str) -> ArtifactRef:
        ref = ArtifactRef(
            id=uuid4().hex,
            media_type=media_type,
            filename=filename,
            size_bytes=len(content),
            sha256=sha256(content).hexdigest(),
        )
        with self.resolve(ref).open("xb") as stream:
            stream.write(content)
        return ref

    def resolve(self, ref: ArtifactRef) -> Path:
        suffix = {
            "application/json": ".json",
            "text/markdown": ".md",
            "application/pdf": ".pdf",
            "image/png": ".png",
            "image/jpeg": ".jpg",
        }.get(ref.media_type, ".bin")
        return self.directory / (ref.id + suffix)


class Registry:
    def invoke(
        self,
        tool_id: str,
        request: Contract,
        context: ExecutionContext,
        *,
        provider: str | None = None,
    ) -> ToolResult:
        tool = self.resolve(tool_id)
        if provider is not None and provider not in tool.spec.providers:
            raise ToolFailure(
                "PROVIDER_UNAVAILABLE", "Requested provider is unavailable."
            )
        return tool.run(
            tool.input_model.model_validate(request),
            replace(context, provider=provider),
        )

    def __init__(self, *tools: Tool) -> None:
        self._tools: dict[str, Tool] = {}
        for tool in tools:
            if tool.spec.id in self._tools:
                raise ValueError("Duplicate tool ID")
            self._tools[tool.spec.id] = tool

    def list(self) -> list[ToolSpec]:
        return [tool.spec for tool in self._tools.values()]

    def resolve(self, tool_id: str) -> Tool:
        try:
            return self._tools[tool_id]
        except KeyError:
            raise ToolFailure(
                "TOOL_NOT_FOUND", "Unknown tool. Try duh tools list."
            ) from None

    def describe(self, tool_id: str) -> dict[str, object]:
        tool = self.resolve(tool_id)
        return {
            **tool.spec.model_dump(),
            "input": tool.input_model.model_json_schema(),
            "result": tool.result_model.model_json_schema(),
        }


def build_registry(*extra_ocr: OCRProvider) -> Registry:
    return Registry(
        MarkdownRenderer(),
        ParsePDF(),
        RenderPDF(),
        ImageOCR(
            TesseractProvider(),
            TesseractProvider("tesseract_auto", 3),
            PaddleOCRProvider(),
            *extra_ocr,
        ),
        OCRToDocument(),
    )


registry = build_registry()


def _media_type(payload: bytes) -> str:
    if payload.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if payload.startswith(b"\xff\xd8"):
        return "image/jpeg"
    if b"%PDF-" in payload[:1024]:
        return "application/pdf"
    return "application/octet-stream"


def execute(
    tool_id: str,
    payload: bytes,
    output: Path,
    provider: str | None = None,
    *,
    tools: Registry = registry,
    options: dict[str, object] | None = None,
) -> ToolResult:
    tool = tools.resolve(tool_id)
    if provider is not None and provider not in tool.spec.providers:
        raise ToolFailure("PROVIDER_UNAVAILABLE", "Requested provider is unavailable.")
    run_id = uuid4().hex
    directory = output / run_id
    store = LocalArtifactStore(directory)
    try:
        binary = issubclass(tool.input_model, FileInput)
        if not binary:
            if options:
                raise ToolFailure("INVALID_INPUT", "Unexpected options for JSON input.")
            request = tool.input_model.model_validate_json(payload)
        directory.mkdir(parents=True, mode=0o700)
        if binary:
            source = store.put(payload, _media_type(payload), "input")
            request = tool.input_model.model_validate(
                {**(options or {}), "source": source}
            )
        else:
            (directory / "input.json").write_bytes(payload)
        with TemporaryDirectory(dir=directory) as work:
            context = ExecutionContext(store, run_id, Path(work))
            result = tools.invoke(tool_id, request, context, provider=provider)
        (directory / "result.json").write_bytes(
            result.model_dump_json(indent=2).encode()
        )
        return result
    except ValidationError as exc:
        reason = exc.errors(include_input=False)[0]["type"]
        raise ToolFailure(
            "INVALID_INPUT", f"Input failed schema validation ({reason})."
        ) from None
    except OSError:
        raise ToolFailure("IO_ERROR", "Could not create or write run files.") from None
