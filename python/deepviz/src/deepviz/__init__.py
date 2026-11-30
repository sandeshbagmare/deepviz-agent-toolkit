"""Schema-driven visualization; agent and MCP dependencies are optional.

Public names are resolved lazily so ``import deepviz`` stays light. The
``normalize``, ``render`` and ``recommend`` exports are callable and remain
the corresponding submodules, so ``from deepviz.render import render`` and
``deepviz.render(...)`` both work.
"""
from __future__ import annotations

import sys
from importlib import import_module
from importlib.metadata import PackageNotFoundError, version
from importlib.resources import files
from pathlib import Path
from types import ModuleType
from typing import TYPE_CHECKING, Any


def _version() -> str:
    here = Path(__file__).resolve().parent
    # Source checkout (repo/python/deepviz/src/deepviz): the repository's
    # pyproject is authoritative, even if a stale dist-info is installed.
    if [part.name for part in here.parents[:3]] == ["src", "deepviz", "python"]:
        pyproject = here.parents[3] / "pyproject.toml"
        if pyproject.is_file():
            import tomllib

            project = tomllib.loads(pyproject.read_text(encoding="utf-8")).get("project", {})
            if project.get("name") == "deepviz-agent-toolkit" and isinstance(project.get("version"), str):
                return str(project["version"])
    try:
        return version("deepviz-agent-toolkit")
    except PackageNotFoundError:
        return "1.0.0"


__version__ = _version()

__all__ = [
    "Artifact",
    "ChartSpec",
    "NormalizedData",
    "__version__",
    "cleanup_tools",
    "create_tools",
    "normalize",
    "read_prompt",
    "recommend",
    "render",
]

_MODELS = {"Artifact", "ChartSpec", "NormalizedData"}
# Submodule name -> function of the same name called when the module is called.
_CALLABLE_MODULES = {"normalize", "recommend", "render"}
_PROMPT_NAMES = {"system", "request"}

if TYPE_CHECKING:
    from .models import Artifact, ChartSpec, NormalizedData
    from .normalize import normalize
    from .recommend import recommend
    from .render import render


class _CallableModule(ModuleType):
    """A submodule that forwards calls to its same-named public function."""

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        return getattr(self, self.__name__.rsplit(".", 1)[-1])(*args, **kwargs)


def _make_callable(module: ModuleType) -> ModuleType:
    if not isinstance(module, _CallableModule):
        module.__class__ = _CallableModule
    return module


class _Package(ModuleType):
    # The import system binds submodules onto the package with setattr; keep
    # the callable wrapper even when ``deepviz.render`` is imported directly.
    def __setattr__(self, name: str, value: Any) -> None:
        if name in _CALLABLE_MODULES and isinstance(value, ModuleType):
            value = _make_callable(value)
        super().__setattr__(name, value)


sys.modules[__name__].__class__ = _Package
for _name in _CALLABLE_MODULES:
    _loaded = sys.modules.get(f"{__name__}.{_name}")
    if _loaded is not None:
        setattr(sys.modules[__name__], _name, _loaded)


def __getattr__(name: str) -> Any:
    if name in _MODELS:
        value = getattr(import_module(".models", __name__), name)
    elif name in _CALLABLE_MODULES:
        value = _make_callable(import_module(f".{name}", __name__))
    else:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))


def read_prompt(name: str = "system", *, version: int = 1) -> str:
    """Read a versioned system/request prompt shipped with the package."""
    if name not in _PROMPT_NAMES or version != 1:
        raise ValueError("Available prompts are 'system' and 'request', version=1")
    packaged = files("deepviz").joinpath(f"resources/prompts/v1/{name}.md")
    if packaged.is_file():
        return packaged.read_text(encoding="utf-8")
    # Source checkout: prompts live at the repository root.
    source = Path(__file__).resolve().parents[4] / "prompts" / "v1" / f"{name}.md"
    return source.read_text(encoding="utf-8")


def create_tools(output_dir: str | Path | None = None, *, data_dir: str | Path | None = None) -> list[Any]:
    """Create LangChain/Deep Agents tools; requires the ``agents`` extra."""
    from .tools import create_tools as make_tools

    return make_tools(output_dir, data_dir=data_dir)


def cleanup_tools(tools: list[Any]) -> None:
    """Remove artifacts created by tools returned from one ``create_tools`` call."""
    from .tools import cleanup_tools as clean

    clean(tools)
