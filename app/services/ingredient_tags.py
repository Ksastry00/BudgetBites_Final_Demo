"""Server-owned ingredient identities. Unknown is unverified, never allergen-free."""
import json
import re
import unicodedata
from pathlib import Path

RECORDS = json.loads((Path(__file__).parents[1]/'data/ingredient_tags.json').read_text())['ingredients']
FORBIDDEN = {
    'nut_allergy': {'peanut','tree_nut'}, 'dairy_free': {'milk'},
    'egg_free': {'egg'}, 'gluten_free': {'gluten'},
    'shellfish_allergy': {'shellfish'}, 'sesame_allergy': {'sesame'},
    'soy_allergy': {'soy'}, 'fish_allergy': {'fish'},
    'vegetarian': {'meat','fish','shellfish'},
    'vegan': {'meat','fish','shellfish','milk','egg','honey'},
    'halal': {'pork','alcohol'},
}

def identity(name):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', name).casefold()).strip()

def ingredient_record(name):
    name = identity(name)
    tags = RECORDS.get(name)
    return {'name': name, 'known': tags is not None, 'tags': sorted(tags or [])}

def violations(meal, restrictions):
    selected = [(key, FORBIDDEN[key]) for key in restrictions if key in FORBIDDEN]
    if not selected:
        return []
    errors = []
    for item in meal.get('ingredients', []):
        record = ingredient_record(item.get('name',''))
        if not record['known']:
            errors.append(f"'{meal.get('name')}' has unverified ingredient '{record['name']}'; choose a known ingredient before checking dietary restrictions.")
            continue
        for key, banned in selected:
            conflict = set(record['tags']) & banned
            if conflict:
                errors.append(f"'{meal.get('name')}' ingredient '{record['name']}' carries {', '.join(sorted(conflict))} tags, violating {key.replace('_',' ')}.")
    return errors
