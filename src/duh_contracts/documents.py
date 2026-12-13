from typing import Protocol, Self

from pydantic import Field, PositiveInt, model_validator

from duh_contracts import ArtifactRef, Contract, ProviderStatus


class FileInput(Contract):
    source: ArtifactRef


class RenderInput(FileInput):
    pages: list[PositiveInt] | None = Field(default=None, min_length=1)


class PageImage(Contract):
    page: PositiveInt
    image: ArtifactRef


class PageImages(Contract):
    pages: list[PageImage]


class LanguageInput(FileInput):
    language: str = Field(
        default="eng", pattern=r"^[a-zA-Z0-9_]+(\+[a-zA-Z0-9_]+)*$", max_length=80
    )


class ImageInput(LanguageInput):
    page: PositiveInt = 1


class ConversionInput(LanguageInput):
    ocr_provider: str | None = None
    min_text_chars: PositiveInt = 1


class Region(Contract):
    text: str = Field(min_length=1)
    bbox: tuple[int, int, int, int]
    confidence: float | None = Field(default=None, ge=0, le=1)
    line: PositiveInt


class OCRProvider(Protocol):
    id: str

    def check(self) -> ProviderStatus: ...

    def recognize(self, png: bytes, language: str) -> list[Region]: ...


class OCRResult(Contract):
    source: ArtifactRef
    page: PositiveInt
    width: PositiveInt
    height: PositiveInt
    regions: list[Region]

    @model_validator(mode="after")
    def check_bounds(self) -> Self:
        for region in self.regions:
            x, y, right, bottom = region.bbox
            if not (0 <= x < right <= self.width and 0 <= y < bottom <= self.height):
                raise ValueError("Invalid pixel bounds")
        return self
