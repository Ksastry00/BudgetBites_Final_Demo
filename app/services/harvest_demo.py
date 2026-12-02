"""Account-local demo reservations. No payment, inventory or external order side effects."""
import json
from pathlib import Path
from app.services.diet import meal_violations
BUNDLES=json.loads((Path(__file__).parents[1]/'data/harvest_demo.json').read_text())['bundles']

def catalog(restrictions=(),excluded=(),reservations=None):
    from app.services.catalog import RECIPES
    reservations=reservations or {}
    rows=[]
    for bundle in BUNDLES:
        errors=meal_violations({'name':bundle['name'],'ingredients':bundle['contents']},restrictions,excluded)
        names={i['name'] for i in bundle['contents']}
        recipes=[r for r in RECIPES if not meal_violations(r,restrictions,excluded) and names & {i['name'] for i in r['ingredients']}]
        recipes.sort(key=lambda r:(-len(names & {i['name'] for i in r['ingredients']}),-r['protein'],r['name']))
        qty=reservations.get(bundle['id'],0)
        count=bundle['seed_members']+(1 if qty else 0)
        rows.append(dict(bundle,quantity=qty,members=count,progress=min(100,round(100*count/bundle['minimum'])),eligible=not errors,errors=errors,recipes=recipes[:3],saving=round(bundle['comparison']-bundle['price'],2)))
    return rows
