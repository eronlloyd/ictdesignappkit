"""Forms for the commands of ``ictutils``: each command's options, read from its parser.

The parser says what a command takes, so a new option appears on the form by itself. What it
can't say is which options are files: :data:`OFFERED` does, and lists the commands an app may run
at all. Any other command is refused, and one that the installed ``ictdesign`` doesn't have is
left out. The app shows the forms, keeps the files and runs the command (``docs/commands.md``).

>>> [f.dest for f in form("grid").fields]
['kind', 'spacing', 'band']
>>> arguments("grid", {"kind": "cwdm"})
['grid', 'cwdm']
"""

import argparse
import os
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from importlib.util import find_spec
from pathlib import Path
from typing import Any

RESULTS = "results"  # the folder in a job's own that a command writes to


class FormError(ValueError):
    """An answer on a form that its command can't take."""


_RESERVED = re.compile(r"(con|prn|aux|nul|com\d|lpt\d)(\..*)?", re.IGNORECASE)  # on Windows


def safe_path(name: str) -> str:
    """A browser's name for a file, as a path that stays inside the folder it is joined to.

    Parameters
    ----------
    name
        The name, with the folders above it when a folder was picked.

    Returns
    -------
    str
        The path, with forward slashes.

    >>> safe_path("sets/Building 1.pdf"), safe_path("../../etc/passwd"), safe_path("C:\\\\a?.pdf")
    ('sets/Building 1.pdf', 'etc/passwd', 'C_/a_.pdf')
    """
    parts = []
    for part in re.split(r"[\\/]", name):
        part = re.sub(r'[<>:"|?*\x00-\x1f]', "_", part).rstrip(". ")
        if part:
            parts.append(f"_{part}" if _RESERVED.fullmatch(part) else part)
    if not parts:
        raise FormError(f"{name!r} is not a file name")
    return "/".join(parts)


@dataclass(frozen=True, slots=True)
class FileSlot:
    """An option that is a file. ``kind`` is ``file`` or ``files`` for what a command reads,
    ``folder`` for a folder of files it reads, and ``write`` for what it writes, which gets
    ``name`` in the results. ``on`` ticks a file that is written only if asked for, and
    ``always`` is one the command is no use without. ``in_project`` is a file that reads others
    beside it, so a copy of it alone won't do: an app picks it from a project's folder, or puts
    the others beside it. ``label`` and ``hint`` replace
    the parser's words, which are about paths."""

    kind: str
    accept: str = ""
    name: str = ""
    on: bool = False
    needs: tuple[str, ...] = ()
    label: str = ""
    hint: str = ""
    always: bool = False
    in_project: bool = False


@dataclass(frozen=True, slots=True)
class Offer:
    """A command the page may run: its title there, its files, the options left out because they
    are for scripts, the optional packages it needs, and ``hints`` in place of the parser's
    where those are about typing a command. ``areas`` are the options that take places on a sheet,
    by the file whose sheets they are drawn on, and ``defaults`` replace the parser's.
    ``processes`` is the option for how many processes to run, which a shared server sets itself."""

    title: str
    files: Mapping[str, FileSlot] = field(default_factory=dict)
    hide: tuple[str, ...] = ()
    needs: tuple[str, ...] = ()
    hints: Mapping[str, str] = field(default_factory=dict)
    areas: Mapping[str, str] = field(default_factory=dict)
    defaults: Mapping[str, str] = field(default_factory=dict)
    processes: str = ""


_PDF = ".pdf"
_READS = ("pypdf",)
_IFC = ("ifcopenshell",)
_CROPS = ("pypdf", "pypdfium2", "PIL")
# Which extra of ictdesign installs a package.
_EXTRA = {
    "pypdf": "markups",
    "pypdfium2": "markups",
    "PIL": "markups",
    "reportlab": "pdf",
    "ifcopenshell": "ifc",
}
# Never on a form: the page shows text, and problems rather than exit codes.
_SCRIPTS = ("help", "json", "quiet")

OFFERED: dict[str, Offer] = {
    "plan": Offer(
        "Plan a data hall from a case",
        {
            "case": FileSlot(
                "file",
                ".toml",
                label="Planning case",
                hint="As the data hall planner's page takes it",
            ),
            "out": FileSlot("write", name="plan", always=True, label="Plan, options and drawings"),
        },
        hints={"pdf": "Also write the review set as one PDF"},
    ),
    "hall-brief": Offer(
        "Start a hall's file",
        {
            "folder": FileSlot(
                "write",
                name="hall",
                label="The hall's file and its rules",
                hint="hall.toml and rules.toml, to lay out next",
            ),
        },
        hints={
            "door": "A door's wall and how far along it, as west 0.8 m. A hall needs one to be "
            "laid out"
        },
    ),
    "hall-plan": Offer(
        "Lay out a hall",
        {
            "hall": FileSlot(
                "file",
                ".toml",
                label="Hall file",
                always=True,
                in_project=True,
                hint="hall.toml, with its rules and any building model beside it",
            ),
            "out": FileSlot(
                "write",
                name="layouts",
                always=True,
                label="Layouts and drawings",
                hint="The best layouts, a plan of the first and its bill of cables",
            ),
        },
        hide=("example",),
        hints={
            "target": "Also test which rule change would bring the first goal to this number",
            "together": "With a target, the most rules to change at once",
            "workers": "How many of this computer's cores to search with",
            "model": "Also write the best layout's parts list (CSV) and building model (IFC)",
            "assemblies": "Also write the schedule of cable assemblies, by fabric (PDF)",
            "study": "Also write the file for a tray study, with the cables of these cabinets: "
            "P01-* for pod 1, * for all",
        },
        defaults={"workers": str(os.process_cpu_count() or 1)},
        processes="workers",
    ),
    "markups": Offer(
        "Punch list from a marked-up PDF",
        {
            "file": FileSlot(
                "file",
                ".pdf,.xfdf",
                label="Marked-up PDF",
                hint="The set with the comments, or an XFDF file of them",
            ),
            "on": FileSlot(
                "file", _PDF, label="PDF the comments are on", hint="Only for an XFDF file"
            ),
            "clean": FileSlot("file", _PDF, label="Clean PDF"),
            "xfdf": FileSlot("write", name="comments.xfdf", label="Comments (XFDF)"),
            "csv": FileSlot("write", name="punch-list.csv", on=True, label="Punch list (CSV)"),
            "pdf": FileSlot(
                "write",
                name="report.pdf",
                on=True,
                needs=("reportlab", *_CROPS),
                label="Report (PDF)",
            ),
            "crops": FileSlot("write", name="crops", needs=_CROPS, label="Pictures (PNG)"),
        },
        needs=_READS,
    ),
    "markups-clone": Offer(
        "Copy markups onto other sets",
        {
            "file": FileSlot("file", _PDF, label="Marked-up PDF", hint="The set to copy from"),
            "targets": FileSlot(
                "folder",
                _PDF,
                label="Other sets",
                hint="The PDFs to copy the markups onto; yours are not changed",
            ),
            "out": FileSlot(
                "write",
                name="marked",
                label="Marked copies",
                hint="A copy of each of the other sets, with the markups on it",
            ),
        },
        needs=_READS,
    ),
    "markups-diff": Offer(
        "Compare two issues of a set",
        {
            "old": FileSlot("file", _PDF, label="Earlier set"),
            "new": FileSlot("file", _PDF, label="Later set"),
            "pdf": FileSlot(
                "write",
                name="changes.pdf",
                on=True,
                needs=_CROPS,
                label="Changed sheets (PDF)",
                hint="Old in blue, new in red",
            ),
            "marked": FileSlot(
                "write",
                name="clouded.pdf",
                on=True,
                needs=_CROPS,
                label="Later set, clouded (PDF)",
                hint="A cloud and a comment on each change",
            ),
            "csv": FileSlot("write", name="changes.csv", label="Changes (CSV)"),
        },
        needs=_CROPS,
        hints={
            "ignore": "Places not to compare, such as a title block's date or a stamp",
            "rename": "Sheets that were renumbered, as T-101=T-201",
        },
        areas={"ignore": "new"},
    ),
    "markups-scan": Offer(
        "Read the markups of many PDFs",
        {
            "paths": FileSlot(
                "folder",
                _PDF,
                label="PDFs",
                hint="The files, or a folder of them and its subfolders",
            ),
            "db": FileSlot(
                "write",
                name="markups.sqlite",
                always=True,
                label="Markup database",
                hint="Every markup in one file, to make a punch list from",
            ),
        },
        hide=("force", "retry_failed"),  # each run starts from an empty database
        processes="jobs",
        needs=_READS,
    ),
    "markups-export": Offer(
        "Punch list from a markup database",
        {
            "db": FileSlot(
                "file",
                ".sqlite",
                label="Markup database",
                always=True,
                hint="The file that “Read the markups of many PDFs” made",
            ),
            "csv": FileSlot("write", name="punch-list.csv", on=True, label="Punch list (CSV)"),
            "jsonl": FileSlot("write", name="markups.jsonl", label="Every detail (JSON)"),
        },
    ),
    "channel": Offer("Check a channel", {"file": FileSlot("file", ".toml", label="Channel file")}),
    "budget": Offer("Check an optical power budget"),
    "otdr": Offer(
        "Accept a link from its OTDR traces",
        {
            "traces": FileSlot("files", ".sor", label="Traces from the A end"),
            "channel": FileSlot("file", ".toml", label="Channel file"),
            "b_to_a": FileSlot("files", ".sor", label="Traces from the B end"),
        },
    ),
    "grid": Offer("List WDM channels"),
    "catalog": Offer(
        "Build a cable assembly catalog",
        {
            "skus": FileSlot("file", ".toml,.csv", label="SKU list"),
            "out": FileSlot(
                "write",
                name="catalog",
                on=True,
                label="Catalog",
                hint="An index, a sheet for each assembly and the PDF",
            ),
        },
    ),
}
"""The commands an app may run, in the order it lists them."""


@dataclass(frozen=True, slots=True)
class Field:
    """One question on a form. ``kind`` is one of ``file``, ``files``, ``folder``, ``write``,
    ``check``, ``choice``, ``number``, ``text``, ``lines`` (one answer to a line) and ``areas``
    (lines that are places on the sheets of the file ``drawn_on``)."""

    dest: str
    label: str
    kind: str
    hint: str = ""
    required: bool = False
    default: str = ""
    choices: tuple[str, ...] = ()
    accept: str = ""
    on: bool = False
    missing: str = ""  # how to install what it needs, if that isn't installed
    drawn_on: str = ""
    in_project: bool = False


@dataclass(frozen=True, slots=True)
class Form:
    """A command as the page shows it."""

    command: str
    title: str
    about: str
    fields: tuple[Field, ...]
    missing: str = ""


def _install(needs: Sequence[str]) -> str:
    extras = sorted({_EXTRA[n] for n in needs if find_spec(n) is None})
    return f'pip install "ictdesign[{",".join(extras)}]"' if extras else ""


def _words(dest: str) -> str:
    text = dest.replace("_", " ")
    return text[:1].upper() + text[1:]


def _hint(text: str) -> str:
    text = re.sub(r" ?\(- for standard input\)", "", text)
    text = re.sub(r",? repeatable$", "", text)
    text = re.sub(r"--([a-z][a-z-]*)", lambda m: f"“{_words(m[1].replace('-', '_'))}”", text)
    return text[:1].upper() + text[1:]


def _commands() -> dict[str, argparse.ArgumentParser]:
    from ictdesign.cli import parser

    subs = next(a for a in parser()._actions if isinstance(a, argparse._SubParsersAction))
    return dict(subs.choices)


def _offered(command: str) -> tuple[Offer, list[argparse.Action]]:
    if command not in OFFERED:
        raise FormError(f"{command!r} can't be run here")
    offer, commands = OFFERED[command], _commands()
    if command not in commands:
        raise FormError(f"this version of ictdesign has no {command!r}")
    actions = commands[command]._actions
    return offer, [
        a
        for a in actions
        if a.dest not in (*_SCRIPTS, *offer.hide) and not a.dest.startswith("fail_on_")
    ]


def _required(a: argparse.Action, slot: FileSlot | None = None) -> bool:
    if slot and slot.always:
        return True
    return a.required if a.option_strings else a.nargs not in ("?", "*")


def _field(
    a: argparse.Action,
    slot: FileSlot | None,
    own_hint: str = "",
    drawn_on: str = "",
    own_default: str = "",
) -> Field:
    label, hint, required = _words(a.dest), own_hint or _hint(a.help or ""), _required(a, slot)
    if slot:
        return Field(
            a.dest,
            slot.label or label,
            slot.kind,
            slot.hint or hint,
            required,
            accept=slot.accept,
            on=slot.on or required,
            missing=_install(slot.needs),
            in_project=slot.in_project,
        )
    if a.nargs == 0:
        return Field(a.dest, label, "check", hint)
    default = own_default or ("" if a.default in (None, [], "") else str(a.default))
    if a.choices is not None:
        return Field(
            a.dest, label, "choice", hint, required, default, tuple(str(c) for c in a.choices)
        )
    if drawn_on:
        return Field(a.dest, label, "areas", hint, required, default, drawn_on=drawn_on)
    if isinstance(a, argparse._AppendAction) or a.nargs in ("+", "*"):
        return Field(a.dest, label, "lines", hint, required, default)
    kind = "number" if a.type in (int, float) else "text"
    return Field(a.dest, label, kind, hint, required, default)


def form(command: str) -> Form:
    """The form of one command.

    Parameters
    ----------
    command
        Its name in :data:`OFFERED`.

    Returns
    -------
    Form
        The form, its fields in the parser's order.
    """
    offer, actions = _offered(command)
    about = _commands()[command].description or ""
    fields = tuple(
        _field(
            a,
            offer.files.get(a.dest),
            offer.hints.get(a.dest, ""),
            offer.areas.get(a.dest, ""),
            offer.defaults.get(a.dest, ""),
        )
        for a in actions
    )
    return Form(command, offer.title, about, fields, _install(offer.needs))


def all_forms() -> list[Form]:
    """The form of every command in :data:`OFFERED` that the installed ``ictdesign`` has.

    Returns
    -------
    list[Form]
        The forms, in the order of :data:`OFFERED`.
    """
    commands = _commands()
    return [form(c) for c in OFFERED if c in commands]


def _typed(a: argparse.Action, value: Any) -> str:
    text = str(value).strip()
    if "\0" in text or "\n" in text:
        raise FormError(f"{_words(a.dest)}: give one line")
    if a.choices is not None and text not in [str(c) for c in a.choices]:
        raise FormError(f"{_words(a.dest)}: choose one of {', '.join(map(str, a.choices))}")
    if callable(a.type):
        try:
            a.type(text)
        except TypeError, ValueError:
            raise FormError(f"{_words(a.dest)}: {text!r} is not a number") from None
    return text


def _given(
    a: argparse.Action,
    slot: FileSlot | None,
    answers: Mapping[str, Any],
    uploads: Mapping[str, Sequence[str]],
) -> list[str]:
    """The values of one option, empty when it is left out."""
    if slot and slot.kind == "write":
        wanted = _required(a, slot) or answers.get(a.dest) is True
        return [f"{RESULTS}/{slot.name}"] if wanted else []
    if slot:
        files = list(uploads.get(a.dest, ()))
        if not files or slot.kind != "folder" or Path(files[0]).is_absolute():
            return files  # a whole path is one in the project's folder
        return [a.dest]  # as one name, since a command line can't hold a thousand
    value = answers.get(a.dest)
    if value in (None, "", False):
        return []
    many = isinstance(a, argparse._AppendAction) or a.nargs in ("+", "*")
    lines = str(value).splitlines() if many else [value]
    return [t for t in (_typed(a, x) for x in lines) if t]


def arguments(
    command: str, answers: Mapping[str, Any], uploads: Mapping[str, Sequence[str]] | None = None
) -> list[str]:
    """The arguments that run a command as its form was answered.

    Only the command's own options are read from ``answers``, and each value is joined to its
    option (``--title=-x``), so an answer can't add an option of its own.

    Parameters
    ----------
    command
        Its name in :data:`OFFERED`.
    answers
        The answers by field: text, or true for a box that is ticked.
    uploads
        The files given for each field, as paths in the job's folder or whole paths.

    Returns
    -------
    list[str]
        The arguments for ``ictdesign.cli.main``.
    """
    offer, actions = _offered(command)
    positional: list[str] = []
    options: list[str] = []
    for a in actions:
        slot = offer.files.get(a.dest)
        if a.option_strings and a.nargs == 0:
            if answers.get(a.dest) is True:
                options.append(a.option_strings[-1])
            continue
        values = _given(a, slot, answers, uploads or {})
        if not values and _required(a, slot):
            raise FormError(f"{slot.label if slot else _words(a.dest)} is needed")
        if not a.option_strings:
            if any(v.startswith("-") for v in values):
                raise FormError(f"{_words(a.dest)}: can't start with a hyphen")
            positional += values
        elif a.nargs in ("+", "*"):
            options += [a.option_strings[-1], *values] if values else []
        else:
            options += [f"{a.option_strings[-1]}={v}" for v in values]
    return [command, *positional, *options]


__all__ = [
    "OFFERED",
    "RESULTS",
    "Field",
    "FileSlot",
    "Form",
    "FormError",
    "Offer",
    "all_forms",
    "arguments",
    "form",
    "safe_path",
]
