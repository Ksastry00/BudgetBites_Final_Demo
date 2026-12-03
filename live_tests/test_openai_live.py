"""Actual OpenAI responses drive the app; model failures remain test failures."""
from collections import Counter
import json

import pytest
from sqlalchemy import select
from live_tests.cost_guard import RATES

pytestmark = pytest.mark.live


def post(web, path, data=None):
    if not web.cookies.get("csrf_token"):
        assert web.get("/health").status_code == 200
    return web.post(path, data={"csrf_token": web.cookies["csrf_token"], **(data or {})})


def require_provider_success(budget):
    statuses = [call["http_status"] for call in budget.calls]
    if any(status in (401, 403) for status in statuses):
        pytest.fail("OpenAI authentication/access failed; check the local OpenAI key and project", pytrace=False)
    if any(status == 429 for status in statuses):
        pytest.fail("OpenAI returned 429; check API balance, project limits and rate limits", pytrace=False)
    if budget.stop_reason:
        pytest.fail(budget.stop_reason + "; this is a paid-test limit, not proof that a plan is impossible", pytrace=False)
    assert statuses and all(status == 200 for status in statuses), f"Provider HTTP statuses: {statuses}"
    assert all(call.get("response_model") in RATES for call in budget.calls), "Provider returned an unpriced model version"
    assert all(call["input_tokens"] is not None and call["output_tokens"] is not None for call in budget.calls)


def test_live_preferences_and_json(real_app):
    from app.services.llm import get_llm
    llm = get_llm()
    assert llm.name == "openai"
    try:
        try:
            reply = llm.interpret_preferences(
                "Do not serve mushrooms. I have no cooking time on Monday and at most 15 minutes on Wednesday."
            )
        except Exception:
            require_provider_success(real_app.budget)
            pytest.fail("Live API call did not return the required JSON; inspect the usage/status report", pytrace=False)
        require_provider_success(real_app.budget)
        assert len(real_app.budget.calls) == 1
        assert len(real_app.exchanges) == 1, "Offline preference fallback must not count as live success"
        raw = real_app.exchanges[0]["response"]
        for result in (raw, reply):
            assert isinstance(result, dict)
            assert any(str(term).lower() in ("mushroom", "mushrooms") for term in result["excluded"])
            assert result["day_minutes_cap"]["0"] == 0
            assert result["day_minutes_cap"]["2"] == 15
        real_app.budget.quality_checks.append(dict(check="raw_and_merged_preferences", passed=True))
    finally:
        llm.client.close()


def assert_raw_plan(exchanges, restrictions=(), goals=False):
    """Do not let catalog normalization or local repairs conceal model mistakes."""
    assert exchanges, "No decoded live model response was observed"
    for exchange in exchanges:
        payload = json.loads(exchange["request"])
        result = exchange["response"]
        assert isinstance(result, dict) and isinstance(result.get("meals"), list)
        required = Counter((row["day"], row["slot"]) for row in payload["required_slots"])
        picks = result["meals"]
        assert all(isinstance(row, dict) for row in picks)
        assert all(type(row.get("day")) is int and isinstance(row.get("slot"), str) for row in picks)
        assert Counter((row["day"], row["slot"]) for row in picks) == required, "Raw model output missed/duplicated meal slots"
        for row in picks:
            assert row.get("name") in payload["approved_names_by_slot"][row["slot"]], "Model invented or mis-slotted a recipe"
        from app.services.catalog import RECIPES
        from app.services.diet import meal_violations
        from app.services.pricing import plan_checkout
        catalog = {recipe["name"]: recipe for recipe in RECIPES}
        meals = [dict(catalog[row["name"]], day=row["day"], slot=row["slot"]) for row in picks]
        assert not any(meal_violations(meal, restrictions) for meal in meals), "Raw model selected a restricted ingredient"
        assert plan_checkout(meals, [], {})[0] <= 200, "Raw model basket exceeded the requested budget"
        if goals:
            assert sum(m["protein"] for m in meals) / 7 >= 75, "Raw model missed the protein target"
            assert abs(sum(m["calories"] for m in meals) / 7 - 2000) <= 200, "Raw model missed the weekly calorie tolerance"


def create_real_plan(real_app, restrictions=(), goals=False):
    from app.models import Plan
    web = real_app.web
    assert post(web, "/register", {"email": "live-test@example.test", "password": "LiveTestOnly123!"}).status_code == 303
    # Blank free text avoids a separate paid preference-interpretation request.
    data = {"budget": "200", "goal": "none", "free_text": "", "restrictions_present": "1", "restrictions": list(restrictions)}
    if goals:
        data.update(goal="protein_calorie", protein_target="75", calorie_target="2000")
    data.update({f"minutes_{day}": "120" for day in range(7)})
    assert post(web, "/survey", data).status_code == 303
    before = len(real_app.budget.calls)
    assert post(web, "/plan/generate").status_code == 303
    require_provider_success(real_app.budget)
    assert_raw_plan(real_app.exchanges, restrictions, goals)
    assert len(real_app.budget.calls) > before, "No real provider request was observed"
    with real_app.sessions() as db:
        plans = list(db.scalars(select(Plan)))
        assert len(plans) == 1, "Live output did not produce one accepted plan within the test limits"
        plan = plans[0]
        assert plan.settings["generation"]["requested_engine"] == "openai"
        # Production compares real-model and local candidates. A locally selected
        # winner is not proof of model quality; the independent raw checks above are.
        assert any(row.get("source") == "openai" and not row.get("hard_errors")
                   for row in plan.settings["generation"]["trace"])
        assert len(plan.meals) == 21
        assert Counter((m.day, m.slot) for m in plan.meals) == Counter(
            (d, slot) for d in range(7) for slot in ("breakfast", "lunch", "dinner"))
        assert plan.settings["checkout_total"] <= 200
        from app.services.validators import validate_full
        from app.services.planner import plan_ctx
        _, hard, soft = validate_full({"meals": [m.as_dict() for m in plan.meals]}, plan_ctx(plan))
        assert not hard, f"Encoded hard constraints failed: {hard}"
        assert not soft, f"Live scenario missed a requested goal: {soft}"
        if goals:
            assert plan.settings["goal"] == "protein_calorie" and plan.settings["calorie_target"] == 2000
            assert plan.settings["protein_target"] == 75
            assert sum(m.protein for m in plan.meals) / 7 >= 75
            assert abs(sum(m.calories for m in plan.meals) / 7 - 2000) <= 200
        counts = Counter(m.name for m in plan.meals)
        assert len(counts) >= 7, "Fewer than seven distinct recipes in a full week"
        assert max(counts.values()) <= 4, "One recipe dominates the week"
        real_app.budget.quality_checks.append(dict(
            check="raw_model_and_saved_plan", restrictions=list(restrictions), goals=goals,
            raw_checks_passed=True, saved_engine=plan.settings["generation"]["engine"],
            meals=len(plan.meals), distinct_recipes=len(counts), max_recipe_repeats=max(counts.values()),
            checkout_usd=plan.settings["checkout_total"],
            average_calories=round(sum(m.calories for m in plan.meals) / 7, 1),
            average_protein=round(sum(m.protein for m in plan.meals) / 7, 1)))
        return plan.id, plan.meals[0].id


def test_live_weekly_workflow(real_app):
    from app.models import CheckIn, Meal
    pid, mid = create_real_plan(real_app, goals=True)
    web = real_app.web
    used = len(real_app.budget.calls)
    assert 'id="meals-data"' in web.get("/").text
    assert "Ingredients" in web.get(f"/meals/{mid}").text
    grocery = web.get("/grocery")
    assert grocery.status_code == 200 and "grocery" in grocery.text.lower()
    calendar = web.get(f"/plans/{pid}/calendar.ics")
    assert calendar.status_code == 200 and calendar.text.count("BEGIN:VEVENT") >= 21
    assert post(web, f"/meals/{mid}/pin").status_code == 303
    assert post(web, f"/meals/{mid}/status", {"status": "cooked"}).status_code == 303
    assert post(web, f"/meals/{mid}/rate", {"rating": "5"}).status_code == 303
    assert post(web, "/checkin", {"plan_id": pid}).status_code == 303
    with real_app.sessions() as db:
        assert db.get(Meal, mid).rating == 5
        assert db.get(Meal, mid).pinned
        assert db.scalar(select(CheckIn)).plan_id == pid
    assert len(real_app.budget.calls) == used, "Viewing/checking off a saved plan should not make paid requests"


def test_live_vegetarian_plan(real_app):
    from app.models import Plan
    pid, _ = create_real_plan(real_app, restrictions=("vegetarian", "nut_allergy"))
    with real_app.sessions() as db:
        plan = db.get(Plan, pid)
        assert set(plan.settings["restrictions"]) == {"vegetarian", "nut_allergy"}
        from app.services.ingredient_tags import violations
        assert not any(violations(meal.as_dict(), ["vegetarian", "nut_allergy"]) for meal in plan.meals)
        forbidden = ("chicken", "turkey", "beef", "pork", "tuna", "salmon", "shrimp")
        assert not any(word in ingredient["name"].lower() for meal in plan.meals
                       for ingredient in meal.ingredients for word in forbidden)
