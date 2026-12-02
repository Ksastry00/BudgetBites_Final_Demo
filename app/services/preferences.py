from app.models import UserPreference


def get_preferences(db, user_id):
    row=db.get(UserPreference,user_id)
    return dict(row.data or {}) if row else {}


def save_preferences(db,user_id,data):
    row=db.get(UserPreference,user_id)
    if row is None:
        row=UserPreference(user_id=user_id,data=dict(data));db.add(row)
    else:row.data=dict(data)
    db.flush()
    return row


def signature(db,user_id):
    """Hash planning inputs; never include integration credentials or auth state."""
    import hashlib,json
    from sqlalchemy import select
    from app.models import Profile,DaySetting,PantryItem
    profile=db.scalar(select(Profile).where(Profile.user_id==user_id))
    values={c.name:getattr(profile,c.name) for c in Profile.__table__.columns if c.name not in {'id','user_id'}} if profile else {}
    days=[{c.name:getattr(day,c.name) for c in DaySetting.__table__.columns if c.name not in {'id','user_id'}} for day in db.scalars(select(DaySetting).where(DaySetting.user_id==user_id).order_by(DaySetting.weekday))]
    prefs=get_preferences(db,user_id)
    lifestyle={k:prefs[k] for k in ('equipment','cooking_skill','external_slots','cooking_windows','meal_times','price_offers','harvest_ingredients') if k in prefs}
    pantry=[dict(name=p.name,quantity=p.quantity,unit=p.unit) for p in db.scalars(select(PantryItem).where(PantryItem.user_id==user_id).order_by(PantryItem.name,PantryItem.unit))]
    return hashlib.sha256(json.dumps([values,days,lifestyle,pantry],sort_keys=True,default=str).encode()).hexdigest()


def changed_since_plan(db,user_id,plan,profile):
    if not plan:return False
    saved=plan.settings or {}
    if saved.get('preferences_signature'):
        return signature(db,user_id)!=saved['preferences_signature']
    if plan.budget!=profile.budget:return True
    # Legacy plans lack signatures; compare the input fields they did retain.
    current=dict(goal=profile.goal,protein_target=profile.protein_target,calorie_target=profile.calorie_target,
                 restrictions=profile.restrictions or [],prep_style=profile.prep_style or 'auto',
                 prep_days=profile.prep_days or [],prep_minutes=profile.prep_minutes or 120)
    for key,value in current.items():
        default=[] if key in {'restrictions','prep_days'} else 'none' if key=='goal' else None
        previous=saved.get(key,default)
        if key in {'restrictions','prep_days'}:
            if set(previous or [])!=set(value):return True
        elif key in saved or key in {'goal','protein_target','calorie_target'}:
            if previous!=value:return True
    prefs=get_preferences(db,user_id)
    for key in ('equipment','cooking_skill','external_slots','cooking_windows','meal_times','price_offers','harvest_ingredients'):
        if key in prefs and saved.get(key)!=prefs[key]:return True
    return False
