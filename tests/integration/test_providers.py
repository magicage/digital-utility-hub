import json
import subprocess
import sysconfig
from dataclasses import dataclass
from pathlib import Path

import pytest

from duh_contracts import ProviderStatus, ToolFailure
from duh_contracts.documents import Region
from duh_runtime import LocalArtifactStore, build_registry, execute
from duh_runtime.diagnostics import doctor
from duh_workflows import anything_to_markdown


@dataclass
class ExampleOCR:
    id: str = "example"
    available: bool = True
    calls: int = 0

    def check(self) -> ProviderStatus:
        return ProviderStatus(
            available=self.available, version="test-1", languages=["eng"]
        )

    def recognize(self, png: bytes, language: str) -> list[Region]:
        self.calls += 1
        assert png.startswith(b"\x89PNG") and language == "eng"
        return [Region(text="Example", line=1, bbox=(0, 0, 10, 10))]


def test_registration():
    with pytest.raises(ValueError):
        build_registry(ExampleOCR("tesseract"))
    tools = build_registry(ExampleOCR())
    assert tools.describe("image.ocr")["providers"] == [
        "tesseract",
        "tesseract_auto",
        "paddleocr",
        "example",
    ]
    assert doctor(tools)["ocr_providers"]["example"]["version"] == "test-1"


@pytest.fixture
def image(tmp_path):
    pytest.importorskip("PIL")
    from fixtures.make_pdf import scan

    path = tmp_path / "test.png"
    scan().save(path)
    return path


def test_switch(image, tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", "")
    provider = ExampleOCR()
    tools = build_registry(provider)
    result = execute(
        "image.ocr", image.read_bytes(), tmp_path, provider="example", tools=tools
    )
    assert result.provenance.provider == "example"
    assert result.provenance.provider_version == "test-1"
    workflow = anything_to_markdown(
        image.read_bytes(), tmp_path, ocr_provider="example", tools=tools
    )
    store = LocalArtifactStore(tmp_path / workflow.provenance.run_id)
    assert store.read(workflow.data) == b"Example\n"
    step = json.loads(store.read(workflow.artifacts[1]))["metadata"]["steps"][0]
    assert (step["provider"], step["provider_version"]) == ("example", "test-1")
    assert provider.calls == 2
    with pytest.raises(ToolFailure) as error:
        execute("image.ocr", image.read_bytes(), tmp_path, tools=tools)
    assert error.value.error.code == "PROVIDER_UNAVAILABLE"
    assert provider.calls == 2


@pytest.mark.parametrize(
    ("provider", "language"),
    [("missing", "eng"), ("disabled", "eng"), ("example", "fra")],
)
def test_no_fallback(image, tmp_path, provider, language, monkeypatch):
    monkeypatch.setattr(
        "duh_tools.tesseract._query", lambda option: pytest.fail("Unexpected fallback")
    )
    custom = ExampleOCR()
    tools = build_registry(custom, ExampleOCR("disabled", False))
    with pytest.raises(ToolFailure) as error:
        anything_to_markdown(
            image.read_bytes(),
            tmp_path,
            tools=tools,
            ocr_provider=provider,
            language=language,
        )
    assert error.value.error.code == "PROVIDER_UNAVAILABLE"
    assert custom.calls == 0


@pytest.mark.provider
@pytest.mark.parametrize(
    "command",
    [
        ["run", "image.ocr", "--provider"],
        ["workflow", "anything-to-markdown", "--ocr-provider"],
    ],
)
def test_cli_auto(image, tmp_path, command):
    proc = subprocess.run(
        [
            Path(sysconfig.get_path("scripts")) / "duh",
            *command,
            "tesseract_auto",
            "--input",
            image,
            "--output",
            tmp_path,
            "--json",
        ],
        timeout=30,
        capture_output=True,
        check=True,
    )
    data = json.loads(proc.stdout)
    provenance = data["provenance"]
    if command[0] == "workflow":
        directory = tmp_path / provenance["run_id"]
        doc = json.loads(
            (directory / (data["artifacts"][1]["id"] + ".json")).read_bytes()
        )
        provenance = doc["metadata"]["steps"][0]
    assert provenance["provider"] == "tesseract_auto"
    assert provenance["provider_version"]
