import platform
from importlib import import_module
from importlib.metadata import version

from duh_runtime import Registry, registry
from duh_tools.ocr import ImageOCR


def doctor(tools: Registry = registry) -> dict[str, object]:
    info = {"python": platform.python_version()}
    for package, module in (("pypdfium2", "pypdfium2"), ("Pillow", "PIL.Image")):
        try:
            import_module(module)
            info[package] = version(package)
        except (ImportError, OSError):
            info[package] = "unavailable"
    tool = tools.resolve("image.ocr")
    if isinstance(tool, ImageOCR):
        statuses = tool.status()
        info["ocr_providers"] = {
            key: status.model_dump() for key, status in statuses.items()
        }
        default = statuses.get("tesseract")
        if default:
            info["tesseract"] = default.version or "unavailable"
            info["languages"] = default.languages or []
    return info
