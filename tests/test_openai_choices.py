"""Offline regressions for the request contract; no model-quality claims."""
import json
from types import SimpleNamespace

import pytest

from app.services.llm import OpenAILLM, _openai_response_format


def payload():
    return dict(context={}, approved_recipes=[],
                approved_names_by_slot={"lunch": ["Lentil and kale tomato soup"],
                                        "dinner": ["White bean vegetable quinoa chili"]},
                required_slots=[dict(day=1, slot=slot) for slot in ("lunch", "dinner")])


def test_reported_soup_cannot_be_selected_for_dinner_in_provider_schema():
    format = _openai_response_format(json.dumps(payload()))
    assert format["type"] == "json_schema" and format["json_schema"]["strict"]
    schema = format["json_schema"]["schema"]
    assert schema["additionalProperties"] is False
    branches = schema["properties"]["meals"]["items"]["anyOf"]
    by_slot = {row["properties"]["slot"]["enum"][0]: row for row in branches}
    assert by_slot["lunch"]["properties"]["name"]["enum"] == ["Lentil and kale tomato soup"]
    assert by_slot["dinner"]["properties"]["name"]["enum"] == ["White bean vegetable quinoa chili"]
    assert all(row["additionalProperties"] is False and set(row["required"]) == {"day", "slot", "name"}
               for row in branches)


def test_gap_repair_schema_only_allows_requested_day_and_slot():
    data = payload()
    data["required_slots"] = [dict(day=1, slot="dinner")]
    schema = _openai_response_format(json.dumps(data))["json_schema"]["schema"]
    branches = schema["properties"]["meals"]["items"]["anyOf"]
    assert len(branches) == 1
    props = branches[0]["properties"]
    assert props["day"]["enum"] == [1] and props["slot"]["enum"] == ["dinner"]


@pytest.mark.parametrize("text", ["Avoid mushrooms.", "{}", '"No cooking on Monday"'])
def test_nonplanning_requests_keep_existing_json_contract(text):
    assert _openai_response_format(text) == {"type": "json_object"}


def test_missing_choices_block_before_a_paid_request():
    data = payload()
    data["approved_names_by_slot"]["dinner"] = []
    with pytest.raises(ValueError, match="No approved"):
        _openai_response_format(json.dumps(data))


def test_production_adapter_sends_strict_choices_and_original_token_limit():
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(usage=None, choices=[SimpleNamespace(
            finish_reason="stop", message=SimpleNamespace(content='{"meals":[]}'))])

    client = OpenAILLM.__new__(OpenAILLM)
    client.model = "gpt-4o-mini"
    client.client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    client._ask("Select approved recipes; return JSON.", json.dumps(payload()), 2000)
    assert len(calls) == 1
    assert calls[0]["response_format"]["json_schema"]["strict"] is True
    assert calls[0]["max_tokens"] == 2000
    assert calls[0]["model"] == "gpt-4o-mini"
