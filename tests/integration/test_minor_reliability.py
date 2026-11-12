"""Verified failures around optional repair, messages and saved-plan status."""
import copy
import pytest
from sqlalchemy import select
from app.models import Plan
from app.services import planner
from app.services.closest_plan import select_plan,assess,PlanningBlocked
from app.services.llm import FakeLLM
from app.services.nutrition import catalog_plan
from app.services.types import PlanContext,DayCtx
from tests.integration.helpers import onboard,generate,post,snapshot

pytestmark=pytest.mark.integration


def ctx(**kw):
    values=dict(budget=125,checkout_budget=True,days=[DayCtx(i,45) for i in range(7)],seed=1729)
    values.update(kw);return PlanContext(**values)

def recipe_plan(context):
    names={'breakfast':'Peanut butter banana toast','lunch':'PB&J sandwich','dinner':'Spaghetti marinara'}
    return catalog_plan({'meals':[dict(day=d.weekday,slot=s,name=names[s]) for d in context.active_days() for s in context.slots_for(d.weekday)]},context)


@pytest.mark.parametrize('failure',['exception','mutating_exception','unsafe_result','worse_valid_result'])
def test_optional_repair_failure_never_discards_verified_candidates(monkeypatch,failure):
    context=ctx();raw=recipe_plan(context)
    class Provider:
        name='controlled'
        calls=0
        def generate_plan(self,*a,**kw):self.calls+=1;return copy.deepcopy(raw)
    def broken(plan,*a,**kw):
        if failure=='unsafe_result':return {'meals':[]}
        if failure=='worse_valid_result':
            from app.services.meal_variety import available_recipes
            choices={slot:max(pool,key=lambda recipe:recipe['cost'])['name'] for slot,pool in available_recipes(context).items()}
            return catalog_plan({'meals':[dict(day=m['day'],slot=m['slot'],name=choices[m['slot']]) for m in plan['meals']]},context)
        if failure=='mutating_exception':plan['meals'].clear()
        raise RuntimeError('private-debug-token')
    monkeypatch.setattr('app.services.meal_variety.diversify',broken)
    provider=Provider();plan,_,warnings=select_plan(provider,context)
    assert provider.calls==1 and len(plan['meals'])==21
    assert not assess(plan,context)[1]
    assert context.closest_metrics['repair_failed']
    assert any('retained' in w for w in warnings)
    assert 'private-debug-token' not in str(warnings)+str(context.generation_trace)


def test_outside_meals_do_not_have_fabricated_full_day_shortfalls():
    context=ctx(goal='protein_calorie',protein_target=140,calorie_target=2500,
                external_slots=[dict(day=4,slot='dinner')])
    report=assess(recipe_plan(context),context)[3]
    friday=next(d for d in report['days'] if d['day']==4)
    monday=next(d for d in report['days'] if d['day']==0)
    assert friday['calories']>0 and friday['protein']>0
    assert not friday['full_day_known'] and friday['calorie_difference'] is None and friday['protein_shortfall'] is None
    assert monday['full_day_known'] and monday['calorie_difference'] is not None and monday['protein_shortfall'] is not None


@pytest.mark.parametrize('route',['/plan/generate','/plan/next-week','/survey/generate'])
@pytest.mark.parametrize('blocked',[False,True])
def test_success_clears_a_prior_unread_generation_failure(application,web,monkeypatch,route,blocked):
    onboard(web);generate(web)
    original=planner.generate;calls=[]
    def first_fails(*args,**kwargs):
        calls.append(1)
        if len(calls)==1:
            raise (PlanningBlocked if blocked else planner.PlanFailed)('OLD_FAILURE_MARKER')
        return original(*args,**kwargs)
    monkeypatch.setattr(planner,'generate',first_fails)
    first=post(web,'/plan/generate')
    assert first.status_code==303
    # Do not follow that redirect: its message is deliberately still unread.
    assert post(web,route,{'budget':'200'} if route=='/survey/generate' else {}).status_code==303
    assert 'OLD_FAILURE_MARKER' not in web.get('/').text
    assert 'OLD_FAILURE_MARKER' not in web.get('/survey').text
    assert len(calls)==2


def test_changed_preferences_do_not_claim_the_old_calendar_uses_latest_options(application,web,monkeypatch):
    monkeypatch.setenv('BEST_EFFORT_PLANNING','1')
    onboard(web);generate(web)
    with application.sessions() as db:
        plan=db.scalar(select(Plan));plan.warnings=['Saved plan needs review.'];db.commit()
    assert 'data-testid="closest-plan"' in web.get('/').text
    assert post(web,'/survey',{'budget':'125'}).status_code==303
    page=web.get('/').text
    assert 'data-testid="preferences-changed"' in page
    assert 'data-testid="closest-plan"' not in page
    assert 'New plan generated from your latest options' not in page


@pytest.mark.parametrize('change',['diet','kitchen'])
def test_legacy_plan_without_signature_detects_changed_diet_or_kitchen(application,web,change):
    onboard(web);generate(web);before=snapshot(application)
    with application.sessions() as db:
        plan=db.get(Plan,before['id']);settings=dict(plan.settings);settings.pop('preferences_signature',None);plan.settings=settings;db.commit()
    assert 'data-testid="preferences-changed"' not in web.get('/').text
    values={'restrictions_present':'1','restrictions':['vegan']} if change=='diet' else {'lifestyle_present':'1','equipment':['microwave','fridge'],'cooking_skill':'beginner'}
    assert post(web,'/survey',values).status_code==303
    assert 'data-testid="preferences-changed"' in web.get('/').text
    assert snapshot(application)['id']==before['id']


def test_success_does_not_leave_an_old_restore_instruction(application,web):
    onboard(web);generate(web)
    assert post(web,'/plan/days/2/skip').status_code==303
    assert post(web,'/plan/days/2/skip').status_code==303
    # The restore instruction remains unread until another action succeeds.
    assert post(web,'/plan/generate').status_code==303
    assert 'Day restored. Regenerate to fill it' not in web.get('/').text
