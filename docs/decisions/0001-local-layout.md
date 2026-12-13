# Phase 0 local layout

The initial repository contained the MIT license, a README heading, ignore rules and the project brief. There was no Anything-to-Markdown code to extract.

One uv distribution installs four packages under src/ to keep installation and locking simple. The packages preserve the contracts, tools, runtime and CLI boundaries from PROJECT.md. Separate distributions can follow if dependencies diverge.

Document itself is the versioned request. The renderer returns ToolResult[ArtifactRef]. Argparse handles command syntax and Pydantic 2 handles validation and schema export. Only Pydantic is a direct runtime dependency. pytest and Ruff are development tools. All three report MIT in installed metadata.

Each execution owns a generated directory. Artifact IDs determine storage names and the original filename is display metadata. This supports repeat runs without overwrites. Local input and output persist until the caller removes them.
