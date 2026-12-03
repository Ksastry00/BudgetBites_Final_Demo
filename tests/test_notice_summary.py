from types import SimpleNamespace
import pytest
from app.services.notice_summary import summarize,category


def plan(calories=1200,protein=50,**settings):
    st=dict(goal='protein_calorie',calorie_target=2000,protein_target=100,restrictions=[],excluded=[])
    st.update(settings)
    return SimpleNamespace(settings=st,budget=100,days=[],meals=[SimpleNamespace(day=i,calories=calories,protein=protein) for i in range(7)],warnings=[f'{d} has 1200 calories; the target is 2000.' for d in ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']]+[f'{d} has 50g protein; your target is at least 100g/day.' for d in ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']])


def test_fourteen_warnings_become_one_topic_and_seven_rows():
    p=plan();before=list(p.warnings);result=summarize(p)
    assert len(result['groups'])==1 and result['groups'][0]['count']==14
    assert result['groups'][0]['days']==7
    assert len(result['rows'])==7 and result['review_days']==7
    assert result['rows'][0]['calorie_gap']==-800
    assert result['rows'][0]['protein_gap']==-50
    assert p.warnings==before


def test_tolerances_match_existing_validator_boundaries():
    result=summarize(plan(calories=1400,protein=100))
    assert not any(row['calorie_review'] or row['protein_review'] for row in result['rows'])
    assert result['average_review'] # Weekly +/-10% still matters.


def test_outside_meals_never_become_full_day_passes():
    result=summarize(plan(external_slots=[{'day':0,'slot':'lunch'}]))
    assert result['partial'] and not result['average_review']
    assert result['review_days']==0
    assert not any(row['protein_review'] for row in result['rows'])


def test_no_goals_and_no_meals_are_supported():
    p=plan(goal='none',calorie_target=None,protein_target=None);p.meals=[]
    result=summarize(p)
    assert result['rows']==[] and result['average_calories'] is None
    assert result['calorie_target'] is None and result['protein_target'] is None

@pytest.mark.parametrize('message,expected',[
    ('Soy protein violates nut allergy','diet'),
    ('Wednesday has 1300 calories','nutrition'),
    ('Checkout exceeds budget','budget'),
    ('Dinner variety has repeated recipes','variety'),
    ('Monday needs 90 cooking minutes','schedule'),
    ('Unrecognized preference remains unresolved','other')])
def test_categories_do_not_hide_safety_as_nutrition(message,expected):
    assert category(message)==expected


def test_ten_shares_are_tagged_priced_and_filtered():
    from app.services.harvest_demo import BUNDLES,catalog
    from app.services.nutrition import calculate
    from app.services.pricing import plan_checkout
    from app.services.diet import meal_violations
    assert len(BUNDLES)==10 and len({b['id'] for b in BUNDLES})==10
    assert {b['photo'] for b in BUNDLES}=={'vegetables','roots','eggs','chicken','plants','mushrooms'}
    for bundle in BUNDLES:
        assert calculate(bundle['contents'])[0]>0
        assert plan_checkout([{'ingredients':bundle['contents'],'name':bundle['name']}],[],{})[0]>0
    vegan={b['id']:b for b in catalog(['vegan'])}
    assert not vegan['eggs']['eligible'] and not vegan['chicken']['eligible']
    assert vegan['tempeh']['eligible'] and vegan['beans']['eligible']
    assert all(not meal_violations(r,['vegan']) for r in vegan['tempeh']['recipes'])

def test_rendered_plan_has_one_daily_overview_and_full_messages(client):
    from tests.test_verification_status import generate
    from html.parser import HTMLParser
    html=generate(client,goal='protein_calorie',calorie_target='4500',protein_target='200')
    assert html.count('id="daily-nutrition"')==1
    assert 'Original nutrition messages' in html
    assert 'Original check messages' in html
    assert 'Protein goal' in html and 'Calorie goal' in html
    assert 'Wednesday' in html and 'Daily totals and differences are shown above.' in html
    assert 'Planned meal totals and signed differences' in html

def test_routine_notes_are_not_presented_as_failures():
    from app.services.notice_summary import presentation
    p=plan(calories=2000,protein=125)
    p.warnings=['Breakfast variety target adjusted from 3 to 2.', 'Monday needs 90 cooking minutes but only 45 are available.']
    state={'label':'Closest available plan','needs_review':True,'checks':[
        {'label':'Diet and kitchen rules','status':'Passed'},
        {'label':'Nutrition goal','status':'Passed'},
        {'label':'Cooking schedule','status':'Needs review'},
        {'label':'Meal variety','status':'Needs review'}]}
    result=presentation(p,state,summarize(p))
    assert result['tone']=='neutral' and result['label']=='Plan notes'
    assert result['title']=='Your week is ready'
    assert result['topics']==['Cooking schedule','Recipe variety']
    assert 'not all' not in result['description'].lower()


def test_unmet_nutrition_remains_explicit_without_error_styling():
    from app.services.notice_summary import presentation
    p=plan();nutrition=summarize(p)
    state={'label':'Needs review','needs_review':True,'checks':[{'label':'Nutrition goal','status':'Needs review'}]}
    result=presentation(p,state,nutrition)
    assert result['tone']=='neutral' and 'Nutrition targets' in result['topics']
    assert nutrition['review_days']==7 and nutrition['average_review']
    assert p.warnings

@pytest.mark.parametrize('row',[
    {'label':'Diet and kitchen rules','status':'Needs review'},
    {'label':'Meal coverage','status':'Needs review'},
    {'label':'Diet and kitchen rules','status':'Not recorded'}])
def test_safety_and_missing_evidence_keep_attention(row):
    from app.services.notice_summary import presentation
    p=plan();p.warnings=[]
    state={'label':'Needs review','needs_review':True,'checks':[row]}
    assert presentation(p,state,summarize(p))['tone']=='attention'


def test_dietary_warning_cannot_be_downgraded_by_passed_snapshot():
    from app.services.notice_summary import presentation
    p=plan();p.warnings=['Unverified ingredient in dietary check.']
    state={'label':'Closest available plan','needs_review':True,'checks':[{'label':'Diet and kitchen rules','status':'Passed'}]}
    assert presentation(p,state,summarize(p))['tone']=='attention'
