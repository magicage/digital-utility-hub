import json
import subprocess
import sysconfig
from pathlib import Path

import pytest

from duh_contracts import ArtifactRef, ToolResult

FIXTURES = Path(__file__).parents[1] / "fixtures"
TOOL = "document.render_markdown"


def cli(*args):
    return subprocess.run(
        [Path(sysconfig.get_path("scripts")) / "duh", *args, "--json"],
        check=False,
        capture_output=True,
        timeout=15,
    )


def test_cli(tmp_path):
    assert json.loads(cli("tools", "list").stdout)[0]["id"] == TOOL
    assert (
        json.loads(cli("tools", "describe", TOOL).stdout)["input_schema"]
        == "Document@1"
    )
    for _ in range(2):
        proc = cli(
            "run", TOOL, "--input", FIXTURES / "document.json", "--output", tmp_path
        )
        assert proc.returncode == 0, proc.stderr
        result = ToolResult[ArtifactRef].model_validate_json(proc.stdout)
        directory = tmp_path / result.provenance.run_id
        assert json.loads((directory / "result.json").read_bytes()) == json.loads(
            proc.stdout
        )
        assert (directory / "input.json").read_bytes() == (
            FIXTURES / "document.json"
        ).read_bytes()
        assert (directory / (result.data.id + ".md")).read_bytes() == (
            FIXTURES / "document.md"
        ).read_bytes()
    assert len(list(tmp_path.iterdir())) == 2


@pytest.mark.parametrize(
    ("extra", "code"),
    [([], "INVALID_INPUT"), (["--provider", "other"], "PROVIDER_UNAVAILABLE")],
)
def test_failure(tmp_path, extra, code):
    source = tmp_path / "bad.json"
    source.write_text('{"private":"secret"}')
    proc = cli("run", TOOL, "--input", source, "--output", tmp_path / "out", *extra)
    assert proc.returncode == 1
    assert json.loads(proc.stderr)["code"] == code
    assert b"secret" not in proc.stderr
    assert not (tmp_path / "out").exists()
