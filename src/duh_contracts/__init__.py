from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, JsonValue


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    schema_version: Literal["1.0"] = "1.0"


class ArtifactRef(Contract):
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]+$")
    media_type: str = Field(min_length=1)
    size_bytes: int = Field(ge=0)
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    filename: str = Field(min_length=1)


class TextBlock(Contract):
    id: str = Field(min_length=1)
    text: str = Field(min_length=1)
    page: int | None = Field(default=None, ge=1)


class Heading(TextBlock):
    kind: Literal["heading"]
    level: int = Field(default=1, ge=1, le=6)


class Paragraph(TextBlock):
    kind: Literal["paragraph"]


DocumentBlock = Annotated[Heading | Paragraph, Field(discriminator="kind")]


class Document(Contract):
    schema_version: Literal["1.0"]
    source: ArtifactRef | None = None
    blocks: list[DocumentBlock]
    metadata: dict[str, JsonValue] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)


class ToolSpec(Contract):
    id: str
    version: str
    description: str
    input_schema: str
    output_schema: str
    providers: list[str]


class Provenance(Contract):
    run_id: str
    tool_id: str
    tool_version: str
    provider: str
    provider_version: str | None = None


class ToolResult[T: Contract](Contract):
    data: T
    artifacts: list[ArtifactRef]
    warnings: list[str]
    provenance: Provenance
    metrics: dict[str, float]


class ToolError(Contract):
    code: str
    message: str
    retryable: bool = False
    details: dict[str, str] = Field(default_factory=dict)


class ToolFailure(Exception):
    def __init__(self, code: str, message: str) -> None:
        self.error = ToolError(code=code, message=message)
        super().__init__(message)


class ArtifactStore(Protocol):
    def read(self, ref: ArtifactRef) -> bytes: ...

    def put(self, content: bytes, media_type: str, filename: str) -> ArtifactRef: ...


class ProviderStatus(Contract):
    available: bool
    version: str | None = None
    languages: list[str] | None = None
    reason: str | None = None


@dataclass(frozen=True)
class ExecutionContext:
    store: ArtifactStore
    run_id: str
    work_dir: Path
    deadline: float | None = None
    provider: str | None = None
    provider_status: dict[tuple[str, str], ProviderStatus] = field(
        default_factory=dict, compare=False
    )


class Tool[I: Contract, O: Contract](Protocol):
    spec: ToolSpec
    input_model: type[I]
    result_model: type[ToolResult[O]]

    def run(self, request: I, context: ExecutionContext) -> ToolResult[O]: ...
