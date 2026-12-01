import copy
import math
import pytest
from app.services.ingredient_tags import ingredient_record, RECORDS
from app.services.diet import meal_violations
from app.services.local_food import bulk_quote, sources_for
from app.services.nutrition import INGREDIENTS
from tests.helpers import signup

@pytest.mark.parametrize('food,restriction',[
    ('basil pesto','nut_allergy'),('marzipan','nut_allergy'),('nutella','nut_allergy'),
    ('praline','nut_allergy'),('panko','gluten_free'),('ricotta','dairy_free'),
    ('buttermilk','dairy_free'),('crème fraîche','dairy_free'),('caesar dressing','egg_free'),
    ('chorizo','vegetarian'),('worcestershire sauce','vegetarian'),('lard','vegan'),
    ('pepperoni','halal'),('prosciutto','halal'),('soy milk','soy_allergy'),('tahini','sesame_allergy')])
def test_hidden_food_tags_block(food,restriction):
    meal={'name':'Test meal','ingredients':[{'name':food,'allergen_tags':[]}]}
    assert meal_violations(meal,[restriction])

def test_unknown_fails_closed_but_not_for_unrestricted_user():
    meal={'name':'Mystery','ingredients':[{'name':'secret sauce','allergen_tags':[]}]}
    assert 'unverified' in meal_violations(meal,['nut_allergy'])[0]
    assert meal_violations(meal,[]) == []

def test_catalog_has_explicit_tag_records():
    assert set(INGREDIENTS) <= set(RECORDS)
    assert ingredient_record('eggplant')['tags'] == []
    assert 'milk' not in ingredient_record('soy milk')['tags']
    assert ingredient_record('  Crème   fraîche ')['tags'] == ['milk']

def test_provider_cannot_clear_server_tags():
    assert meal_violations({'name':'Pesto','ingredients':[{'name':'basil pesto','tags':[]}]},['nut_allergy'])

def test_whole_case_quote_includes_unallocated_and_handling():
    assert bulk_quote(30,10,12,6) == dict(cases=2,total=66,per_student=5.5,unallocated=8)
    assert bulk_quote(10,3,3)['per_student'] == 3.34

@pytest.mark.parametrize('values',[(0,10,2,0),(-1,10,2,0),(30,0,2,0),(30,10,0,0),(30,10,2,-1),(math.nan,10,2,0),(math.inf,10,2,0),(1e308,10,2,0),(30,1.5,2,0),(30,10,True,0)])
def test_invalid_quotes(values):
    with pytest.raises(ValueError):bulk_quote(*values)

def test_matching_preserves_exact_quantities_and_does_not_mutate():
    items=[{'name':'kale','key':'kale|cup','quantity':3,'unit':'cup'}]
    before=copy.deepcopy(items)
    rows=sources_for(items)
    assert rows[0]['matches'] == items
    assert items == before

def test_local_pages_require_login(client):
    response=client.get('/local-food',follow_redirects=False)
    assert response.status_code == 303
    assert response.headers['location'] == '/login'

def test_local_shortlist_is_private_persistent_and_not_order(client):
    signup(client)
    assert client.get('/local-food').status_code == 200
    response=client.post('/local-food/shortlist',data={'offer_id':'greens','selected':'true'})
    assert 'Remove from shortlist' in response.text
    from app.services.preferences import get_preferences
    from app.models import User,PantryItem,Plan
    with client.app.state.session_factory() as db:
        user=db.query(User).first()
        assert get_preferences(db,user.id)['local_food_shortlist']==['greens']
        assert db.query(PantryItem).count()==0
        assert db.query(Plan).count()==0
    assert client.post('/local-food/shortlist',data={'offer_id':'bogus','selected':'true'}).status_code==422
    client.post('/logout')
    signup(client,email='second@example.org')
    assert 'Remove from shortlist' not in client.get('/local-food').text

def test_quote_route_and_validation(client):
    signup(client)
    result=client.post('/local-food/quote',data={'case_price':'30','units':'10','students':'12','handling':'6'})
    assert result.status_code==200
    assert '$5.50' in result.text
    assert '8 unallocated' in result.text
    assert client.post('/local-food/quote',data={'case_price':'30','units':'0','students':'12'}).status_code==422

def test_local_forms_require_csrf(client):
    signup(client)
    assert client.post('/local-food/shortlist',data={'offer_id':'greens','selected':'true'},headers={'X-CSRF-Token':'invalid'}).status_code==403

def test_unsafe_compound_food_is_not_persisted(client):
    from tests.test_plan import Scripted,good_plan
    from app.services.llm import get_llm
    from app.models import Plan
    signup(client)
    client.post('/survey',data={'budget':'200','restrictions_present':'1','restrictions':'nut_allergy'})
    bad=copy.deepcopy(good_plan(budget=200,restrictions=['nut_allergy']))
    bad['meals'][0]['ingredients'].append(dict(name='basil pesto',quantity=1,unit='tbsp',cost=0,section='pantry'))
    llm=Scripted(bad)
    client.app.dependency_overrides[get_llm]=lambda:llm
    client.post('/plan/generate')
    with client.app.state.session_factory() as db:
        assert db.query(Plan).count()==0
    assert any('tree_nut' in e for e in llm.calls[1])

def test_existing_plan_matches_local_grocery_without_changing_it(client):
    from tests.test_plan import good_plan,Scripted
    from app.services.llm import get_llm
    from app.models import Plan
    signup(client)
    client.post('/survey',data={'budget':'200'})
    client.app.dependency_overrides[get_llm]=lambda:Scripted(good_plan(budget=200))
    client.post('/plan/generate')
    with client.app.state.session_factory() as db:
        assert db.query(Plan).count()==1
        before=[m.as_dict() for m in db.query(Plan).first().meals]
    response=client.get('/local-food')
    assert response.status_code==200 and 'matching ingredients' in response.text
    assert 'Explore local harvest' in client.get('/grocery').text
    with client.app.state.session_factory() as db:
        assert [m.as_dict() for m in db.query(Plan).first().meals]==before
