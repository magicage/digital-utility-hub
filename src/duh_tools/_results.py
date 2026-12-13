from time import perf_counter

from duh_contracts import (
    ArtifactRef,
    Contract,
    ExecutionContext,
    Provenance,
    ToolResult,
    ToolSpec,
)


def finish[T: Contract](
    spec: ToolSpec,
    context: ExecutionContext,
    start: float,
    data: T,
    artifacts: list[ArtifactRef] | None = None,
    warnings: list[str] | None = None,
    provider: str | None = None,
    provider_version: str | None = None,
) -> ToolResult[T]:
    return ToolResult[type(data)](
        data=data,
        artifacts=artifacts or [],
        warnings=warnings or [],
        provenance=Provenance(
            run_id=context.run_id,
            tool_id=spec.id,
            tool_version=spec.version,
            provider=provider or spec.providers[0],
            provider_version=provider_version,
        ),
        metrics={"elapsed_ms": (perf_counter() - start) * 1000},
    )
