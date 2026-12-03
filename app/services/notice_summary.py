"""Presentation-only grouping; never edits stored warnings or validation results."""
import re
from app.services.planner import plan_ctx
from app.services.nutrition_goals import protein_target,selected_goals
from app.services.types import WEEKDAYS
from app.services.validators import DAILY_CAL_TOLERANCE,WEEKLY_CAL_TOLERANCE

def category(text):
    text=text.casefold()
    if re.search(r'allerg|violat|unverified ingredient|unknown ingredient|dietary|food exclusion',text):return 'diet'
    if re.search(r'calori|kcal|protein|nutrition',text):return 'nutrition'
    if re.search(r'budget|shopping|checkout|price',text):return 'budget'
    if re.search(r'variety|repeat|different recipes',text):return 'variety'
    if re.search(r'cook|prep|schedule|reheat|freez|deadline',text):return 'schedule'
    return 'other'

def summarize(plan):
    ctx=plan_ctx(plan)
    cal=ctx.calorie_target if 'calorie_target' in selected_goals(ctx.goal) else None
    pro=protein_target(ctx)
    totals={}
    for meal in plan.meals:
        row=totals.setdefault(meal.day,dict(calories=0,protein=0))
        row['calories']+=meal.calories;row['protein']+=meal.protein
    rows=[]
    partial=bool(ctx.external_slots)
    for day,t in sorted(totals.items()):
        rows.append(dict(day=WEEKDAYS[day],short=WEEKDAYS[day][:3],calories=round(t['calories']),protein=round(t['protein'],1),
            calorie_gap=round(t['calories']-cal) if cal else None,protein_gap=round(t['protein']-pro,1) if pro else None,
            calorie_review=bool(cal and not partial and abs(t['calories']-cal)>cal*DAILY_CAL_TOLERANCE),
            protein_review=bool(pro and ctx.protein_target is not None and not partial and t['protein']<pro)))
    grouped={}
    for warning in dict.fromkeys(plan.warnings or []):grouped.setdefault(category(warning),[]).append(warning)
    titles={'diet':'Dietary checks','nutrition':'Nutrition goals','budget':'Shopping budget','schedule':'Cooking schedule','variety':'Recipe variety','other':'Other notes'}
    groups=[dict(key=k,title=titles[k],messages=grouped[k],count=len(grouped[k]),days=len({d for d in WEEKDAYS if any(d in w for w in grouped[k])})) for k in titles if k in grouped]
    avgcal=sum(t['calories'] for t in totals.values())/len(totals) if totals else None
    avgpro=sum(t['protein'] for t in totals.values())/len(totals) if totals else None
    return dict(groups=groups,rows=rows,calorie_target=cal,protein_target=pro,partial=partial,
        average_calories=round(avgcal) if avgcal is not None else None,average_protein=round(avgpro,1) if avgpro is not None else None,
        review_days=sum(r['calorie_review'] or r['protein_review'] for r in rows),
        average_review=bool(not partial and ((cal and avgcal is not None and abs(avgcal-cal)>cal*WEEKLY_CAL_TOLERANCE) or (pro and avgpro is not None and avgpro<pro))))
