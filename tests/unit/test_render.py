import hashlib
from pathlib import Path

import pytest

from duh_contracts import Document, ExecutionContext, ToolFailure
from duh_runtime import LocalArtifactStore, Registry, registry
from duh_tools.rendering import MarkdownRenderer

FIXTURES = Path(__file__).parents[1] / "fixtures"


def test_direct_tool(tmp_path):
    store = LocalArtifactStore(tmp_path)
    doc = Document.model_validate_json((FIXTURES / "document.json").read_bytes())
    result = MarkdownRenderer().run(doc, ExecutionContext(store, "test", tmp_path))
    expected = (FIXTURES / "document.md").read_bytes()
    assert store.resolve(result.data).read_bytes() == expected
    assert result.data.sha256 == hashlib.sha256(expected).hexdigest()
    assert result.data.size_bytes == len(expected)
    assert result.artifacts == [result.data]


def test_display_name_is_never_used_as_path(tmp_path):
    store = LocalArtifactStore(tmp_path)
    ref = store.put(b"text", "text/markdown", "../outside.md")
    assert store.resolve(ref).parent == tmp_path
    assert store.resolve(ref).name == ref.id + ".md"


def test_registry_errors():
    with pytest.raises(ValueError):
        Registry(MarkdownRenderer(), MarkdownRenderer())
    with pytest.raises(ToolFailure) as failure:
        registry.resolve("missing")
    assert failure.value.error.code == "TOOL_NOT_FOUND"
