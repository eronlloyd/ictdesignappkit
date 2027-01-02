from dataclasses import dataclass
from pathlib import Path

import pytest
from django.contrib.staticfiles import finders
from django.template import Context, Template

from ictdesignappkit.ui.player import Question, Step, questions, steps

STORY = [
    {"name": "room", "caption": "The <empty> room", "start_s": 0, "end_s": 2.5},
    {"name": "racks", "start_s": 2.5, "end_s": 1234.5},
]


def shown(more="", **context):
    page = "{% load appkit %}{% player '/hall.svg' story 'The hall' " + more + " %}"
    return Template(page).render(Context({"story": STORY, **context}))


def test_steps_from_dicts_or_the_librarys_objects():
    @dataclass
    class Told:
        name: str
        caption: str | None = None

    @dataclass
    class Moment:
        step: str
        start_s: float
        end_s: float

    assert steps(STORY)[0] == Step("room", "The <empty> room", 0.0, 2.5)
    assert steps([Told("room")], [Moment("room", 0, 2)]) == [Step("room", "", 0.0, 2.0)]
    with pytest.raises(ValueError, match="shorter"):
        steps([Told("room"), Told("racks")], [Moment("room", 0, 2)])


def test_the_page_has_the_drawing_and_its_steps_without_javascript():
    html = shown()
    assert 'role="img" aria-label="The hall"><img src="/hall.svg" alt="">' in html
    assert ">The &lt;empty&gt; room</li>" in html
    assert ">racks</li>" in html  # its name, where it has no caption
    assert 'aria-label="Play: The hall" hidden' in html  # until the script can play it


@pytest.mark.parametrize("language", ["en", "de"])
def test_times_read_the_same_in_every_language(settings, language):
    settings.LANGUAGE_CODE = language
    settings.USE_THOUSAND_SEPARATOR = True
    assert 'data-from="2.5" data-to="1234.5"' in shown()


def test_it_can_stop_after_each_step():
    assert "checked> Stop after each step" in shown("stops=True")
    assert "checked> Stop after each step" not in shown()


def test_no_steps_hide_it():
    assert '<ict-player class="player" hidden>' in shown(story=[])


def test_its_files_ship_and_keep_to_a_strict_content_policy():
    script = Path(finders.find("ictdesignappkit/js/player.js")).read_text()
    assert 'customElements.define("ict-player"' in script
    assert "innerHTML" not in script
    assert finders.find("ictdesignappkit/css/player.css")
    assert "style=" not in shown()
    assert "onclick" not in shown()


def test_a_step_names_the_documents_it_rests_on():
    @dataclass
    class Cite:
        reference: str
        clause: str = ""

    told = [{"name": "room", "end_s": 1, "cites": [Cite("TIA-569", "6.3"), Cite("TIA-942")]}]
    assert steps(told)[0].cites == ("TIA-569, 6.3", "TIA-942")
    assert "room <cite>(TIA-569, 6.3; TIA-942)</cite></li>" in shown(story=told)
    assert "<cite>" not in shown()


def test_a_part_can_be_typed_as_well_as_clicked():
    html = shown()
    assert '<div class="player-part" hidden>' in html  # until the script knows the parts
    assert '<label>Part <input name="part"' in html


def test_every_part_can_be_listed_in_words():
    html = shown()
    assert '<details class="player-list" hidden>' in html  # until the script knows the parts
    assert "<summary>Every part shown now, in words</summary>" in html


def test_a_viewer_can_look_closer():
    html = shown()
    assert '<div class="player-look" role="group" aria-label="Look closer: ' in html
    for does in ("zoomin", "zoomout", "whole"):
        assert f'data-do="{does}"' in html


ASK = {"name": "gpu", "text": "Which <racks>?", "step": "racks", "parts": ["rack:secret"]}


def test_questions_come_in_the_order_of_the_steps_without_their_answers():
    first = {"name": "door", "text": "Pick a door", "step": "room", "any_one": True}
    told = questions([ASK, first], steps(STORY))
    assert told == [
        Question("door", "Pick a door", "room", any_one=True),
        Question("gpu", "Which <racks>?", "racks"),
    ]
    with pytest.raises(ValueError, match="no step"):
        questions([{**ASK, "step": "roof"}], steps(STORY))
    with pytest.raises(ValueError, match="two questions"):
        questions([ASK, {**ASK, "name": "other"}], steps(STORY))


def test_a_question_goes_to_the_server_and_its_answer_stays_there():
    asked = [{**ASK, "among": "rack"}]
    page = {"asked": asked, "csrf_token": "abc"}
    html = shown("questions=asked check='/check/'", **page)
    assert 'hx-post="/check/"' in html
    assert 'action="/check/"' in html  # without HTMX
    assert 'data-step="racks" data-among="rack" hidden' in html
    assert "Which &lt;racks&gt;?" in html
    assert 'name="csrfmiddlewaretoken" value="abc"' in html
    assert "rack:secret" not in html
    assert "player-question" not in shown()
    with pytest.raises(ValueError, match="check"):
        shown("questions=asked", asked=asked)


def test_detail_on_demand_needs_its_kind_and_scale():
    html = shown("detail=at detail_kind='rack' detail_scale=30", at="/rack/?hall=1&b=2")
    assert 'data-detail="/rack/?hall=1&amp;b=2" data-detail-kind="rack"' in html
    assert 'data-detail-scale="30"' in html
    assert "data-detail" not in shown()
    with pytest.raises(ValueError, match="detail_scale"):
        shown("detail='/rack/' detail_kind='rack'")
