"""Each UI component keeps to its own files, so components built side by side don't conflict.

A component is a module in ``ictdesignappkit/ui/`` (``live.py``) with its templates in
``templates/ictdesignappkit/<component>/``, its styles in ``css/<component>.css`` under
``static/ictdesignappkit/`` and its tests in ``tests/test_<component>.py`` (CONTRIBUTING.md, "Parallel
work")."""

import pkgutil
from pathlib import Path

from ictdesignappkit import ui

UI = Path(ui.__file__).resolve().parent
TESTS = Path(__file__).resolve().parent
NOT_COMPONENTS = {"apps", "middleware", "templatetags"}


def components() -> list[str]:
    return [
        m.name
        for m in pkgutil.iter_modules(ui.__path__)
        if m.name not in NOT_COMPONENTS and not m.name.startswith("_")
    ]


def test_there_is_a_component():
    assert "live" in components()


def test_each_component_has_its_own_templates_styles_and_tests():
    for name in components():
        assert (UI / "templates" / "ictdesignappkit" / name).is_dir(), f"templates for {name}"
        assert (UI / "static" / "ictdesignappkit" / "css" / f"{name}.css").is_file(), name
        assert (TESTS / f"test_{name}.py").is_file(), f"tests/test_{name}.py"
