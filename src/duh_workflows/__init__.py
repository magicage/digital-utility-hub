"""Local document workflows."""

from pathlib import Path
from time import perf_counter

from duh_contracts import (
    ArtifactRef,
    Contract,
    Document,
    ExecutionContext,
    Provenance,
    ToolFailure,
    ToolResult,
    ToolSpec,
)
from duh_contracts.documents import ConversionInput, FileInput, ImageInput, RenderInput
from duh_runtime import Registry, execute, registry


class AnythingToMarkdown:
    spec = ToolSpec(
        id="anything-to-markdown",
        version="0.1.0",
        description="Convert PDF, PNG or JPEG to Markdown.",
        providers=["local"],
        input_schema="ConversionInput@1",
        output_schema="ArtifactRef@1",
    )
    input_model = ConversionInput
    result_model = ToolResult[ArtifactRef]

    def __init__(self, tools: Registry) -> None:
        self.tools = tools

    def run(
        self, request: ConversionInput, context: ExecutionContext
    ) -> ToolResult[ArtifactRef]:
        start = perf_counter()
        steps = []

        def invoke(tool_id: str, payload: Contract) -> ToolResult:
            provider = request.ocr_provider if tool_id == "image.ocr" else None
            result = self.tools.invoke(tool_id, payload, context, provider=provider)
            steps.append({**result.provenance.model_dump(), "metrics": result.metrics})
            return result

        if (
            request.ocr_provider is not None
            and request.ocr_provider
            not in self.tools.resolve("image.ocr").spec.providers
        ):
            raise ToolFailure("PROVIDER_UNAVAILABLE", "Unknown OCR provider.")
        source = request.source
        warnings = []
        blocks = {}
        images = {}
        if source.media_type == "application/pdf":
            parsed = invoke("pdf.parse", FileInput(source=source))
            count = parsed.data.metadata["page_count"]
            for block in parsed.data.blocks:
                blocks.setdefault(block.page, []).append(block)
            selected = [
                n
                for n in range(1, count + 1)
                if n not in blocks
                or sum(len("".join(b.text.split())) for b in blocks[n])
                < request.min_text_chars
            ]
            warnings.extend(parsed.warnings)
            if selected:
                rendered = invoke(
                    "pdf.render", RenderInput(source=source, pages=selected)
                )
                images = {p.page: p.image for p in rendered.data.pages}
        elif source.media_type in ("image/png", "image/jpeg"):
            images = {1: source}
            count = 1
        else:
            raise ToolFailure("UNSUPPORTED_INPUT", "Expected PDF, PNG or JPEG.")

        ocr_refs = []
        for n, image in images.items():
            ocr = invoke(
                "image.ocr", ImageInput(source=image, page=n, language=request.language)
            )
            ocr_refs.append(
                context.store.put(
                    ocr.data.model_dump_json().encode(),
                    "application/json",
                    f"ocr-{n}.json",
                )
            )
            warnings.extend(ocr.warnings)
            converted = invoke("ocr.to_document", ocr.data)
            if converted.data.blocks:
                blocks[n] = converted.data.blocks
        if images:
            warnings.append("OCR can misread text and layout. Review the output.")
        document = Document(
            schema_version="1.0",
            source=source,
            warnings=warnings,
            blocks=[b for n in sorted(blocks) for b in blocks[n]],
            metadata={
                "page_count": count,
                "ocr_pages": list(images),
                "language": request.language if images else None,
                "min_text_chars": request.min_text_chars,
            },
        )
        rendered = invoke("document.render_markdown", document)
        document = document.model_copy(
            update={"metadata": {**document.metadata, "steps": steps}}
        )
        doc_ref = context.store.put(
            document.model_dump_json(indent=2).encode(),
            "application/json",
            "document.json",
        )
        return self.result_model(
            data=rendered.data,
            artifacts=[rendered.data, doc_ref, *ocr_refs],
            warnings=warnings,
            provenance=Provenance(
                run_id=context.run_id,
                tool_id=self.spec.id,
                tool_version=self.spec.version,
                provider="local",
            ),
            metrics={
                "elapsed_ms": (perf_counter() - start) * 1000,
                "pages": float(count),
                "ocr_pages": float(len(images)),
            },
        )


def anything_to_markdown(
    payload: bytes,
    output: Path,
    *,
    language: str = "eng",
    min_text_chars: int = 1,
    ocr_provider: str | None = None,
    tools: Registry = registry,
) -> ToolResult[ArtifactRef]:
    return execute(
        "anything-to-markdown",
        payload,
        output,
        tools=Registry(AnythingToMarkdown(tools)),
        options={
            "language": language,
            "min_text_chars": min_text_chars,
            "ocr_provider": ocr_provider,
        },
    )
