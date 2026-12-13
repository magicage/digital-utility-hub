from time import perf_counter

from duh_contracts import (
    ArtifactRef,
    Document,
    ExecutionContext,
    Heading,
    Provenance,
    ToolResult,
    ToolSpec,
)


class MarkdownRenderer:
    spec = ToolSpec(
        id="document.render_markdown",
        version="0.1.0",
        description="Render headings and paragraphs as UTF-8 Markdown.",
        input_schema="Document@1",
        output_schema="ArtifactRef@1",
        providers=["builtin"],
    )
    input_model = Document
    result_model = ToolResult[ArtifactRef]

    def run(
        self, request: Document, context: ExecutionContext
    ) -> ToolResult[ArtifactRef]:
        start = perf_counter()
        lines = [
            "#" * block.level + " " + block.text
            if isinstance(block, Heading)
            else block.text
            for block in request.blocks
        ]
        content = "\n\n".join(lines) + ("\n" if lines else "")
        artifact = context.store.put(
            content.encode("utf-8"), "text/markdown", "document.md"
        )
        return self.result_model(
            data=artifact,
            artifacts=[artifact],
            warnings=request.warnings,
            provenance=Provenance(
                run_id=context.run_id,
                tool_id=self.spec.id,
                tool_version=self.spec.version,
                provider="builtin",
            ),
            metrics={"elapsed_ms": (perf_counter() - start) * 1000},
        )
