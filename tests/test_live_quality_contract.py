"""Offline regression tests for live-test assertions; these are NOT live evidence."""
import copy
import json

import pytest

from live_tests.test_openai_live import assert_raw_plan


def exchange():
    choices = {"breakfast": "Peanut butter banana toast", "lunch": "PB&J sandwich", "dinner": "Spaghetti marinara"}
    picks = [dict(day=day, slot=slot, name=name) for day in range(7) for slot, name in choices.items()]
    payload = dict(required_slots=[dict(day=row["day"], slot=row["slot"]) for row in picks],
                   approved_names_by_slot={slot: [name] for slot, name in choices.items()})
    return dict(request=json.dumps(payload), response=dict(meals=picks))


def test_raw_contract_accepts_complete_catalog_week_without_mutating_response():
    item = exchange()
    before = copy.deepcopy(item)
    assert_raw_plan([item])
    assert item == before


@pytest.mark.parametrize("fault", ["missing", "duplicate", "unknown", "boolean_day", "non_object"])
def test_raw_contract_rejects_mistakes_before_app_repairs_can_hide_them(fault):
    item = exchange()
    meals = item["response"]["meals"]
    if fault == "missing":
        meals.pop()
    elif fault == "duplicate":
        meals.append(copy.deepcopy(meals[0]))
    elif fault == "unknown":
        meals[0]["name"] = "Invented recipe"
    elif fault == "boolean_day":
        meals[0]["day"] = False
    else:
        meals[0] = "not a meal object"
    with pytest.raises(AssertionError):
        assert_raw_plan([item])


def test_raw_contract_rejects_nuts_even_when_recipe_name_is_approved():
    with pytest.raises(AssertionError, match="restricted ingredient"):
        assert_raw_plan([exchange()], restrictions=["nut_allergy"])


def test_raw_contract_rejects_missing_nutrition_goal():
    with pytest.raises(AssertionError, match="target|tolerance"):
        assert_raw_plan([exchange()], goals=True)


@pytest.mark.parametrize("text,expected", [
    ("No cooking time on Monday and at most 15 minutes on Wednesday.", {"0": 0, "2": 15}),
    ("No cooking on Monday and Wednesday.", {"0": 0, "2": 0}),
    ("Cooking for 30 minutes on Tuesday and 20 minutes on Friday.", {"1": 30, "4": 20}),
])
def test_different_cooking_limits_stay_attached_to_their_own_days(text, expected):
    from app.services.preference_text import interpret
    assert interpret(text)["day_minutes_cap"] == expected


def test_live_fixture_wiring_with_controlled_transport_only(tmp_path, monkeypatch):
    """Exercise isolation, observation and billing guard without network access."""
    import httpx
    import openai
    from live_tests.conftest import real_app
    from live_tests.cost_guard import CallBudget
    from live_tests.test_openai_live import test_live_preferences_and_json as check_preferences

    monkeypatch.setenv("OPENAI_API_KEY", "offline-harness-key-not-a-credential")
    for name in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
        monkeypatch.delenv(name, raising=False)
    if issubclass(openai.DefaultHttpxClient, httpx.Client):
        transport_module = httpx
    else:
        import httpx2 as transport_module

    def controlled_transport(transport, request):
        assert str(request.url) == "https://api.openai.com/v1/chat/completions"
        return transport_module.Response(200, request=request, json={
            "id": "offline-harness", "object": "chat.completion", "created": 0,
            "model": "gpt-4o-mini-2024-07-18",
            "choices": [{"index": 0, "finish_reason": "stop", "message": {
                "role": "assistant", "content": json.dumps({"excluded": ["mushrooms"], "day_minutes_cap": {"0": 0, "2": 15}})}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 30}})

    monkeypatch.setattr(transport_module.HTTPTransport, "handle_request", controlled_transport)
    budget = CallBudget("gpt-4o-mini", max_calls=1)
    fixture = real_app.__wrapped__(tmp_path, monkeypatch, budget)
    app = next(fixture)
    try:
        check_preferences(app)
        assert len(budget.calls) == len(app.exchanges) == 1
    finally:
        fixture.close()
