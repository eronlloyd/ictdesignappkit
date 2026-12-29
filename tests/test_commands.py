"""The forms of the commands (``ictdesignappkit.commands.forms``). ictdesigntools and
ictdesigntoolbox check every command they run against their own version of the library."""

import argparse
import re

import pytest
from ictdesign import cli

from ictdesignappkit.commands import forms
from ictdesignappkit.commands.forms import (
    OFFERED,
    RESULTS,
    FileSlot,
    FormError,
    Offer,
    all_forms,
    arguments,
    form,
)

SUBS = next(a for a in cli.parser()._actions if isinstance(a, argparse._SubParsersAction)).choices
HERE = [command for command in OFFERED if command in SUBS]


@pytest.fixture
def newer(monkeypatch):
    """A command that a newer library has: it reads a file that names others."""
    p = argparse.ArgumentParser(description="Plan it.")
    p.add_argument("hall", nargs="?", help="the hall's file")
    p.add_argument("-o", "--out", metavar="FOLDER")
    p.add_argument("--target", type=float, metavar="N", help="with --out, a goal; repeatable")
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--example")
    commands = forms._commands() | {"hall-plan": p}
    monkeypatch.setattr(forms, "_commands", lambda: commands)


def test_only_commands_this_library_has_are_listed():
    assert [f.command for f in all_forms()] == HERE
    assert "budget" in HERE
    for command in set(OFFERED) - set(HERE):
        with pytest.raises(FormError, match="this version"):
            form(command)


@pytest.mark.parametrize("command", HERE)
def test_every_file_a_command_takes_is_described(command):
    """An option for a file that OFFERED leaves out would let a person name any path."""
    files = OFFERED[command].files
    dests = {a.dest for a in SUBS[command]._actions}
    assert RESULTS not in dests  # a field's files are in a folder named after it
    for a in SUBS[command]._actions:
        said = f"{a.dest} {a.metavar} {a.help}".lower()
        words = r"\bpath\b(?! (atten|pen))|folder|\bfile|pdf\b|trace|database|toml"
        if a.nargs != 0 and a.dest not in files and re.search(words, said):
            assert a.dest in {"title", "format", "wavelength"}, a.dest


def test_a_form_comes_from_the_parser():
    fields = {f.dest: f for f in form("markups").fields}
    assert fields["file"].kind == "file"
    assert fields["file"].required
    assert not {"json", "quiet", "help"} & set(fields)
    assert form("grid").fields[0].choices == ("dwdm", "cwdm")
    assert not any(
        "--" in f.hint or "standard input" in f.hint for x in all_forms() for f in x.fields
    )


def test_answers_become_arguments():
    up = {"traces": ["traces/a.sor", "traces/b.sor"], "channel": ["channel/x.toml"]}
    got = arguments("otdr", {}, up | {"b_to_a": ["b_to_a/a.sor"]})
    args = cli.parser().parse_args(got)
    assert args.traces == ["traces/a.sor", "traces/b.sor"]
    assert args.b_to_a == ["b_to_a/a.sor"]


def test_an_answer_can_not_add_an_option_or_name_a_path():
    up = {"file": ["file/a.pdf"]}
    got = arguments("markups", {"title": "--csv=/etc/x", "csv": "/etc/x", "nope": "1"}, up)
    args = cli.parser().parse_args(got)
    assert args.title == "--csv=/etc/x"
    assert args.csv is None
    assert arguments("markups", {"csv": True}, up)[-1] == "--csv=results/punch-list.csv"


@pytest.mark.parametrize(
    ("command", "answers", "says"),
    [
        ("grid", {}, "Kind is needed"),
        ("grid", {"kind": "--help"}, "choose one of dwdm, cwdm"),
        ("grid", {"kind": "dwdm", "spacing": "wide"}, "not a number"),
        ("budget", {"preset": "a\nb"}, "one line"),
        ("markups", {}, "Marked-up PDF is needed"),
        ("unpack", {}, "can't be run here"),
    ],
)
def test_a_bad_answer_says_which(command, answers, says):
    with pytest.raises(FormError, match=says):
        arguments(command, answers)


def test_a_missing_package_says_how_to_install_it(monkeypatch):
    monkeypatch.setattr(forms, "find_spec", lambda name: None)
    assert form("markups").missing == 'pip install "ictdesign[markups]"'
    pdf = next(f for f in form("markups").fields if f.dest == "pdf")
    assert pdf.missing == 'pip install "ictdesign[markups,pdf]"'
    assert form("budget").missing == ""


def test_a_file_that_names_others_asks_for_them_beside_it(newer):
    fields = {f.dest: f for f in form("hall-plan").fields}
    assert list(fields) == ["hall", "hall_beside", "out", "target"]
    assert fields["hall"].required
    assert not fields["hall_beside"].required
    assert fields["hall_beside"].kind == "files"
    assert "rule file" in fields["hall_beside"].hint
    up = {"hall": ["hall/hall.toml"], "hall_beside": ["hall/rules.toml"]}
    got = arguments("hall-plan", {}, up)
    assert got == ["hall-plan", "hall/hall.toml", "--out=results/layouts"]


def test_the_app_says_how_many_processes_not_the_person(newer):
    up = {"hall": ["hall/hall.toml"]}
    got = arguments("hall-plan", {"workers": "99", "example": "/x"}, up, processes=4)
    assert got[-1] == "--workers=4"
    assert not any("99" in a or "/x" in a for a in got)
    assert not any("workers" in a for a in arguments("hall-plan", {}, up))


def test_files_beside_and_processes_are_about_options_that_are_there():
    for command in HERE:
        offer: Offer = OFFERED[command]
        dests = {a.dest for a in SUBS[command]._actions}
        assert not offer.processes or offer.processes in dests
    for offer in OFFERED.values():
        assert set(offer.beside) <= set(offer.files)
        assert all(isinstance(slot, FileSlot) for slot in offer.files.values())
