import pytest
from pydantic import ValidationError

from duh_contracts import Document
from duh_runtime import registry


@pytest.mark.parametrize(
    "changes",
    [
        {"schema_version": "2.0"},
        {"blocks": None},
        {"extra": True},
        {"blocks": [{"kind": "image", "id": "a", "text": "x"}]},
        *[
            {"blocks": [{"kind": "heading", "id": "a", "text": "x", "level": level}]}
            for level in (0, 7, "2")
        ],
    ],
)
def test_invalid_document(changes):
    with pytest.raises(ValidationError):
        Document.model_validate({"schema_version": "1.0", "blocks": [], **changes})


def test_manifest():
    manifest = registry.describe("document.render_markdown")
    assert (
        manifest["input"]["properties"]["blocks"]["items"]["discriminator"][
            "propertyName"
        ]
        == "kind"
    )
    assert "provenance" in manifest["result"]["required"]
