import argparse
import json
import sys
from pathlib import Path

from duh_contracts import ToolFailure
from duh_runtime import LocalArtifactStore, execute, registry
from duh_runtime.diagnostics import doctor
from duh_workflows import anything_to_markdown


def main() -> int:
    parser = argparse.ArgumentParser(prog="duh")
    commands = parser.add_subparsers(required=True, dest="command")
    diagnostics = commands.add_parser("doctor")
    tools = commands.add_parser("tools").add_subparsers(required=True, dest="action")
    listing = tools.add_parser("list")
    describe = tools.add_parser("describe")
    describe.add_argument("tool_id")
    run = commands.add_parser("run")
    run.add_argument("tool_id")
    workflow = commands.add_parser("workflow")
    workflow.add_argument("name", choices=["anything-to-markdown"])
    workflow.add_argument("--min-text-chars", type=int, default=1)
    workflow.add_argument(
        "--ocr-provider", help="Registered OCR provider ID (see duh doctor)"
    )
    run.add_argument("--pages", type=int, nargs="+")
    for action in (run, workflow):
        action.add_argument("--input", type=Path, required=True)
        action.add_argument("--output", type=Path, required=True)
        action.add_argument("--language")
    run.add_argument("--provider")
    for command in (listing, describe, run, workflow, diagnostics):
        command.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        if args.command in ("run", "workflow"):
            try:
                if not args.input.is_file():
                    raise OSError
                payload = args.input.read_bytes()
            except (OSError, ValueError):
                raise ToolFailure(
                    "INVALID_INPUT", "Provide a readable input file."
                ) from None
            if args.command == "workflow":
                result = anything_to_markdown(
                    payload,
                    args.output,
                    language=args.language or "eng",
                    min_text_chars=args.min_text_chars,
                    ocr_provider=args.ocr_provider,
                )
            else:
                options = {
                    key: value
                    for key, value in vars(args).items()
                    if key in ("language", "pages") and value is not None
                }
                result = execute(
                    args.tool_id, payload, args.output, args.provider, options=options
                )
            store = LocalArtifactStore(args.output / result.provenance.run_id)
            data = result.model_dump(mode="json")
            readable = "\n".join(
                str(store.resolve(ref)) for ref in result.artifacts
            ) or result.data.model_dump_json(indent=2)
            if not args.json:
                for warning in result.warnings:
                    print(warning, file=sys.stderr)
        elif args.command == "doctor":
            data = doctor()
            readable = json.dumps(data, indent=2)
        elif args.action == "list":
            specs = registry.list()
            data = [spec.model_dump() for spec in specs]
            readable = "\n".join(f"{spec.id}  {spec.description}" for spec in specs)
        else:
            data = registry.describe(args.tool_id)
            readable = json.dumps(data, indent=2)
        print(json.dumps(data) if args.json else readable)
        return 0
    except ToolFailure as failure:
        error = failure.error
        print(
            json.dumps(error.model_dump())
            if args.json
            else f"{error.code}: {error.message}",
            file=sys.stderr,
        )
        return 1
