"""Local discovery and durable sourcing shortlists; never place an order."""
import json
from pathlib import Path
from app.services.ingredient_tags import ingredient_record

DATA = json.loads((Path(__file__).parents[1]/'data/local_food.json').read_text())

def sources_for(items, restrictions=()):
    from app.services.ingredient_tags import FORBIDDEN
    forbidden = set().union(*(FORBIDDEN.get(r,set()) for r in restrictions))
    needed = {i['name'].lower(): i for i in items}
    rows = []
    for offer in DATA['offers']:
        matches = [needed[n] for n in offer['ingredients'] if n in needed]
        safe = [n for n in offer['ingredients'] if ingredient_record(n)['known'] and not (set(ingredient_record(n)['tags']) & forbidden)]
        rows.append(dict(offer, matches=matches, eligible=bool(safe), ingredients=safe))
    return rows

def bulk_quote(case_price, units_per_case, students, handling=0):
    """Whole case economics, including unsold shares; no assumed discount."""
    import math
    if any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) for x in (case_price,units_per_case,students,handling)):
        raise ValueError('Use finite numeric quote values.')
    if not 0<case_price<=1000000 or not 0<=handling<=1000000 or not 1<=units_per_case<=10000 or not 1<=students<=10000 or int(units_per_case)!=units_per_case or int(students)!=students:
        raise ValueError('Enter a positive case price and whole share and buyer counts.')
    cases=math.ceil(students/units_per_case)
    total=round(cases*case_price+handling,2)
    return dict(cases=cases,total=total,per_student=math.ceil(total*100/students)/100,unallocated=cases*units_per_case-students)
