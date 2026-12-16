from dataclasses import dataclass

from django.template import Context, Template

from ictdesignappkit.ui.live import Mark, marks

LINE = "2 x LC/UPC -> 2 x LC/UPC, OM6, 3 m"


def test_a_problem_is_cut_around_its_span():
    [m] = marks([{"message": "No OM6.", "hint": "Did you mean OM5?", "text": LINE,
                  "span": [26, 29], "severity": "error"}])  # fmt: skip
    assert (m.before, m.marked, m.after) == (LINE[:26], "OM6", LINE[29:])
    assert m.hint == "Did you mean OM5?"
    assert m.line is None


def test_an_error_object_works_like_a_dict():
    @dataclass
    class LineError:
        message: str
        text: str
        span: tuple[int, int]
        hint: str = ""
        line: int = 3

    [m] = marks([LineError("Bad", "U50 foo-1u", (4, 10))])
    assert (m.marked, m.line) == ("foo-1u", 3)


def test_a_span_past_the_line_is_cut_to_it():
    [m] = marks([{"message": "x", "text": "abc", "span": [2, 99]}])
    assert (m.before, m.marked, m.after) == ("ab", "c", "")


def test_a_problem_without_a_line_keeps_its_message():
    assert marks([{"message": "No channel."}]) == [Mark("No channel.")]
    assert marks(None or ()) == []


def test_the_problem_list_underlines_and_escapes():
    html = Template("{% load appkit %}{% live_problems problems %}").render(
        Context({"problems": [{"message": "<b>", "text": "a <x> b", "span": [2, 5], "line": 4}]})
    )
    assert "<mark>&lt;x&gt;</mark>" in html
    assert '<span class="live-line-no">4</span>' in html
    assert "&lt;b&gt;" in html
    assert "<b>" not in html


def test_an_empty_problem_list_still_holds_its_region():
    html = Template("{% load appkit %}{% live_problems problems %}").render(Context({}))
    assert 'id="live-problems"' in html
    assert "<li" not in html


def test_the_editor_sends_after_a_pause_and_works_without_javascript():
    html = Template('{% include "ictdesignappkit/live/editor.html" %}').render(
        Context({"action": "/cabling/assembly/", "value": LINE, "label": "Assembly"})
    )
    assert 'method="get" action="/cabling/assembly/"' in html
    assert 'hx-trigger="input changed delay:200ms" hx-sync="closest form:replace"' in html
    assert 'name="text"' in html
    assert 'hx-target="#result"' in html
    assert ">2 x LC/UPC -&gt; 2 x LC/UPC, OM6, 3 m</textarea>" in html
    assert '<button type="submit">Draw</button>' in html
    assert "{%" not in html
    assert "The live text editor" not in html


def test_the_site_can_style_the_button():
    html = Template('{% include "ictdesignappkit/live/editor.html" %}').render(
        Context({"action": "/", "button_class": "btn btn-primary"})
    )
    assert '<button type="submit" class="btn btn-primary">Draw</button>' in html


def test_the_editor_styles_ship_on_their_own():
    from pathlib import Path

    from django.contrib.staticfiles import finders

    assert "live-line mark" in Path(finders.find("ictdesignappkit/css/live.css")).read_text()
