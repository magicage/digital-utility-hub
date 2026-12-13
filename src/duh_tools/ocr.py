from io import BytesIO
from itertools import groupby
from time import perf_counter

from duh_contracts import (
    Document,
    ExecutionContext,
    Paragraph,
    ProviderStatus,
    ToolFailure,
    ToolResult,
    ToolSpec,
)
from duh_contracts.documents import ImageInput, OCRProvider, OCRResult

from ._results import finish


class ImageOCR:
    def __init__(self, *providers: OCRProvider) -> None:
        self.providers = {p.id: p for p in providers}
        if (
            not providers
            or len(self.providers) != len(providers)
            or not all(self.providers)
        ):
            raise ValueError("Provide unique nonempty OCR provider IDs.")
        self.spec = ToolSpec(
            id="image.ocr",
            version="0.2.0",
            description="Recognize a PNG or JPEG with a registered local OCR provider.",
            input_schema="ImageInput@1",
            output_schema="OCRResult@1",
            providers=list(self.providers),
        )

    def status(self) -> dict[str, ProviderStatus]:
        return {key: provider.check() for key, provider in self.providers.items()}

    input_model = ImageInput
    result_model = ToolResult[OCRResult]

    def run(
        self, request: ImageInput, context: ExecutionContext
    ) -> ToolResult[OCRResult]:
        start = perf_counter()
        name = (
            context.provider if context.provider is not None else self.spec.providers[0]
        )
        provider = self.providers.get(name)
        if provider is None:
            raise ToolFailure("PROVIDER_UNAVAILABLE", "Unknown OCR provider.")

        try:
            from PIL import Image
        except ImportError:
            raise ToolFailure(
                "PROVIDER_UNAVAILABLE", "Install the pdf extra."
            ) from None
        try:
            with Image.open(
                BytesIO(context.store.read(request.source)), formats=["PNG", "JPEG"]
            ) as image:
                w, h = image.size
                if w * h > 25_000_000:
                    raise ToolFailure("LIMIT_EXCEEDED", "Image exceeds 25 megapixels.")
                png = BytesIO()
                image.convert("L").save(png, format="PNG")
        except (OSError, ValueError, Image.DecompressionBombError):
            raise ToolFailure(
                "INVALID_IMAGE", "Provide a readable PNG or JPEG."
            ) from None
        try:
            key = (self.spec.id, name)
            if key not in context.provider_status:
                context.provider_status[key] = provider.check()
            status = context.provider_status[key]
            if not status.available:
                raise ToolFailure(
                    "PROVIDER_UNAVAILABLE", status.reason or "OCR provider unavailable."
                )
            if status.languages is not None and not set(
                request.language.split("+")
            ).issubset(status.languages):
                raise ToolFailure(
                    "PROVIDER_UNAVAILABLE", "Requested OCR language is unavailable."
                )
            regions = provider.recognize(png.getvalue(), request.language)
            data = OCRResult(
                source=request.source,
                page=request.page,
                width=w,
                height=h,
                regions=regions,
            )
        except (ValueError, IndexError):
            raise ToolFailure("OCR_FAILED", "Invalid recognition output.") from None
        warnings = [] if regions else [f"No text recognized on page {request.page}."]
        return finish(
            self.spec,
            context,
            start,
            data,
            warnings=warnings,
            provider=name,
            provider_version=status.version,
        )


class OCRToDocument:
    spec = ToolSpec(
        id="ocr.to_document",
        version="0.1.0",
        description="Convert OCR words to document lines.",
        input_schema="OCRResult@1",
        output_schema="Document@1",
        providers=["builtin"],
    )
    input_model = OCRResult
    result_model = ToolResult[Document]

    def run(
        self, request: OCRResult, context: ExecutionContext
    ) -> ToolResult[Document]:
        start = perf_counter()
        blocks = [
            Paragraph(
                id=f"p{request.page}-l{line}",
                kind="paragraph",
                page=request.page,
                text=" ".join(region.text for region in words),
            )
            for line, words in groupby(request.regions, key=lambda r: r.line)
        ]
        data = Document(schema_version="1.0", source=request.source, blocks=blocks)
        return finish(self.spec, context, start, data)
