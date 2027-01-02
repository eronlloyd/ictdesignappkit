"""The canvas's templates and files. The dragging was tried in Chromium: CI has no browser."""

import re
from pathlib import Path

from django.contrib.staticfiles import finders
from django.template import Context, Template
from django.template.loader import render_to_string

from ictdesignappkit.canvas import Tool

HERE = "ictdesignappkit/canvas/"


def test_the_palette_has_what_the_script_fills():
    tools = [Tool("rack", "Two-post rack"), Tool("panel", "A <b> panel", detail="20 in")]
    html = render_to_string(
        HERE + "palette.html", {"tools": tools, "snap": "/snap", "drop": "/drop"}
    )
    for name in ("tool", "x", "y", "reach"):
        assert f'<input type="hidden" name="{name}">' in html
    assert re.findall(r'data-canvas-tool="(\w+)"', html) == ["rack", "panel"]
    assert 'data-canvas-snap="/snap" hx-post="/drop"' in html
    assert "A &lt;b&gt; panel" in html
    assert 'role="status"' in html
    assert "hx-include" not in html


def test_the_form_for_moving_parts_has_what_the_script_fills():
    more = {"parts": '[data-kind="item"]', "snap": "/where", "drop": "/move"}
    html = render_to_string(HERE + "moves.html", more)
    for name in ("name", "x", "y", "reach"):
        assert f'<input type="hidden" name="{name}">' in html
    assert 'data-canvas-moves="[data-kind=&quot;item&quot;]" data-canvas-snap="/where"' in html
    assert html.count("data-canvas-answer></div>") == html.count('role="status"') == 1
    beside = render_to_string(HERE + "moves.html", {**more, "palette": True})
    assert "data-canvas-answer></div>" not in beside
    assert 'role="status"' not in beside
    own = render_to_string(HERE + "moves.html", {"parts": "g"})
    assert 'data-canvas-snap=""' in own
    assert "hx-" not in own.split(">")[0]


def test_a_selector_written_in_the_include_keeps_its_quotes():
    """Django takes text written in a template as safe, so it isn't escaped by itself."""
    tag = "{% include '" + HERE + """moves.html' with parts='[data-kind="item"]' %}"""
    html = Template(tag).render(Context())
    assert 'data-canvas-moves="[data-kind=&quot;item&quot;]" data-canvas-snap' in html


def test_a_broken_rule_is_a_question_with_a_reason():
    problems = [{"message": "R3 is 3 in short of the <36> in clearance."}]
    more = {"what": "R3", "action": "/drop", "kept": {"at_x": 'left 6 in from "R2"'}}
    html = render_to_string(HERE + "keep.html", {"problems": problems, **more})
    assert "R3 breaks a rule there" in html
    assert "&lt;36&gt;" in html
    assert 'name="at_x" value="left 6 in from &quot;R2&quot;"' in html
    assert re.search(r'name="reason"[^>]* required', html)
    assert "data-canvas-forget" in html
    assert "approved_by" not in html


def test_a_code_requirement_also_asks_who_approved_it_but_not_that_someone_did():
    more = {"what": "R3", "action": "/drop", "kept": {}, "requirement": True}
    html = render_to_string(HERE + "keep.html", {"problems": [{"message": "Short."}], **more})
    field = re.search(r'<input name="approved_by"[^>]*>', html)[0]
    assert "required" not in field
    assert f'id="{re.search(r"aria-describedby=.([\w-]+)", field)[1]}"' in html


def test_the_script_is_a_file_with_nothing_inline_and_writes_no_html():
    js = Path(finders.find(HERE + "canvas.js")).read_text()
    assert finders.find(HERE + "canvas.css")
    assert "innerHTML" not in js
    assert "eval(" not in js


def test_the_buttons_to_look_closer_name_the_drawing_they_look_at():
    html = render_to_string(HERE + "look.html", {"controls": "plan-1"})
    assert re.findall(r'data-canvas-zoom="(\w+)"', html) == ["in", "out", "all"]
    assert html.count('aria-controls="plan-1"') == 3
    js = Path(finders.find(HERE + "look.js")).read_text()
    assert all(f"  {way}: (holder, look)" in js for way in ("in", "out", "all"))
    assert "innerHTML" not in js
