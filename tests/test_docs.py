"""Every python block in the README and docs runs as a reader would paste it: on its own, in a
fresh Python, from a folder outside the repository. A block followed by a ```text block must
print exactly that text."""

import re
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PAGES = sorted([ROOT / "README.md", *(ROOT / "docs").rglob("*.md")])
BLOCK = re.compile(r"^```python\n(.*?)^```\n(?:\n```text\n(.*?)^```)?", re.S | re.M)


def examples():
    for page in PAGES:
        for n, match in enumerate(BLOCK.finditer(page.read_text()), 1):
            yield pytest.param(match.group(1), match.group(2), id=f"{page.name}-{n}")


@pytest.mark.parametrize(("code", "expected"), list(examples()))
def test_python_blocks_run(code, expected, tmp_path):
    result = subprocess.run(
        [sys.executable, "-I", "-c", textwrap.dedent(code)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    if expected is not None:
        assert result.stdout == expected


def test_the_docs_have_examples():
    assert list(examples())
