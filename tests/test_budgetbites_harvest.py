import copy
import pytest
from tests.helpers import signup
from app.services.harvest_demo import catalog,BUNDLES
from app.services.catalog import RECIPES
from app.services.pricing import plan_checkout
from app.services.ingredient_tags import ingredient_record
from app.services.schema import parse_plan
from app.services.nutrition import calculate


def test_expanded_catalog_has_unique_valid_recipes_and_prices():
    assert len(RECIPES)>=160
    assert len({r['name'] for r in RECIPES})==len(RECIPES)
    for r in RECIPES:
        assert calculate(r['ingredients'])==(r['calories'],r['protein'])
        assert all(ingredient_record(i['name'])['known'] for i in r['ingredients'])
        assert not parse_plan({'meals':[dict(r,day=0,slot=r['slots'][0])]})[1]
        assert plan_checkout([r],[],{})[0]>=0


def test_share_recipes_respect_diet_and_illustrative_math():
    rows=catalog(['vegan'])
    assert not next(r for r in rows if r['id']=='protein')['eligible']
    plant=next(r for r in rows if r['id']=='plant')
    assert plant['eligible'] and len(plant['recipes'])==3
    from app.services.diet import meal_violations
    assert all(not meal_violations(r,['vegan']) for r in plant['recipes'])
    for row in rows:
        assert row['saving']==row['comparison']-row['price']
    reserved=catalog(reservations={'plant':3})
    assert next(r for r in reserved if r['id']=='plant')['members']==plant['seed_members']+1


def test_demo_reservation_is_idempotent_private_and_does_not_buy(client):
    signup(client)
    for _ in range(2):
        response=client.post('/local-food/reserve',data={'bundle_id':'plant','quantity':'2'})
        assert response.status_code==200 and 'Harvest bag updated' in response.text
        assert '$32.00' in response.text and 'BudgetBites' in response.text
    from app.models import User,PantryItem,Plan
    from app.services.preferences import get_preferences
    with client.app.state.session_factory() as db:
        user=db.query(User).first()
        assert get_preferences(db,user.id)['harvest_reservations']=={'plant':2}
        assert db.query(Plan).count()==0 and db.query(PantryItem).count()==0
    client.post('/logout');signup(client,email='other@uva.edu')
    assert '$32.00' not in client.get('/local-food').text


def test_diet_change_blocks_share_but_allows_removal(client):
    signup(client)
    client.post('/survey',data={'budget':'125','restrictions_present':'1','restrictions':'vegan'})
    assert client.post('/local-food/reserve',data={'bundle_id':'protein','quantity':'1'}).status_code==422
    assert client.post('/local-food/reserve',data={'bundle_id':'protein','quantity':'0'}).status_code==200

@pytest.mark.parametrize('data',[
 {'bundle_id':'plant','quantity':'-1'}, {'bundle_id':'plant','quantity':'4'},
 {'bundle_id':'plant','quantity':'1.5'}, {'bundle_id':'not-real','quantity':'1'}])
def test_reservation_boundaries(client,data):
    signup(client)
    assert client.post('/local-food/reserve',data=data).status_code in (404,422)


def test_apply_harvest_preferences_does_not_fabricate_pantry(client):
    signup(client)
    client.post('/survey',data={'budget':'125'})
    client.post('/local-food/reserve',data={'bundle_id':'plant','quantity':'1'})
    result=client.post('/local-food/plan-with-harvest')
    assert result.status_code==200 and 'Harvest preferences applied' in result.text
    from app.services.planner import build_context
    from app.services.llm import FakeLLM
    from app.models import User
    with client.app.state.session_factory() as db:
        ctx=build_context(db,db.query(User).first(),FakeLLM())
        assert 'tempeh' in ctx.leftovers
        assert ctx.pantry==[]
    client.post('/local-food/reserve',data={'bundle_id':'plant','quantity':'0'})
    client.post('/local-food/plan-with-harvest')
    with client.app.state.session_factory() as db:
        ctx=build_context(db,db.query(User).first(),FakeLLM())
        assert 'tempeh' not in ctx.leftovers


def test_new_routes_require_login_and_csrf(client):
    assert client.post('/local-food/reserve',data={'bundle_id':'plant','quantity':1},follow_redirects=False).status_code==303
    signup(client)
    assert client.post('/local-food/reserve',data={'bundle_id':'plant','quantity':1},headers={'X-CSRF-Token':'bad'}).status_code==403

def test_checkout_rechecks_diet_and_preserves_order_history(client):
    signup(client)
    assert client.post('/local-food/orders',data={'pickup':'grounds'}).status_code==422
    client.post('/local-food/reserve',data={'bundle_id':'protein','quantity':1})
    assert client.post('/local-food/orders',data={'pickup':'invalid'}).status_code==422
    assert client.post('/local-food/orders',data={'pickup':'grounds'}).status_code==200
    from app.models import HarvestOrder,PantryItem
    with client.app.state.session_factory() as db:
        reference=db.query(HarvestOrder).one().reference
        assert db.query(PantryItem).count()==0
    client.post('/local-food/orders',data={'pickup':'grounds'})
    with client.app.state.session_factory() as db:
        assert db.query(HarvestOrder).count()==1
        assert db.query(HarvestOrder).one().reference==reference
    client.post('/survey',data={'budget':'125','restrictions_present':'1','restrictions':'vegan'})
    assert client.post('/local-food/orders',data={'pickup':'grounds'}).status_code==422
    client.post('/local-food/reserve',data={'bundle_id':'protein','quantity':0})
    assert reference in client.get('/local-food/review').text

def test_harvest_photos_load_from_local_assets(client):
    from html.parser import HTMLParser
    signup(client)
    class Images(HTMLParser):
        def __init__(self):super().__init__();self.images=[]
        def handle_starttag(self,tag,attrs):
            attrs=dict(attrs)
            if tag=='img' and '/images/harvest/' in attrs.get('src',''):
                self.images.append(attrs)
    parser=Images();parser.feed(client.get('/local-food').text)
    assert len(parser.images)==11 # Ten share cards and one hero.
    assert all(image.get('alt') and image.get('width') and image.get('height') for image in parser.images)
    for src in {image['src'] for image in parser.images}:
        response=client.get(src)
        assert response.status_code==200 and response.headers['content-type'].startswith('image/webp')
        assert response.content[:4]==b'RIFF' and len(response.content)<100000
