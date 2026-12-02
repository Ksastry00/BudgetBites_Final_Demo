from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.db import get_db
from app.deps import current_user, render
from app.models import User, Profile
from app.services import planner, inventory
from app.services.local_food import DATA, sources_for, bulk_quote
from app.services.preferences import get_preferences, save_preferences
from app.services.locking import lock_user

router=APIRouter()

@router.get('/local-food')
def local_food(request: Request,user: User=Depends(current_user),db: Session=Depends(get_db)):
    plan=planner.latest_plan(db,user)
    items=inventory.shopping_items(db,plan)
    checked=inventory.checked_keys(plan,items) if plan else set()
    items=[i for i in items if i['key'] not in checked]
    profile=db.scalar(select(Profile).where(Profile.user_id==user.id))
    restrictions=(profile.restrictions or []) if profile else []
    from app.services.harvest_demo import catalog
    import datetime as dt
    from app.services.weeks import planning_today
    today=planning_today();pickup=today+dt.timedelta(days=(5-today.weekday())%7 or 7)
    bundles=catalog(restrictions, (profile.interpreted or {}).get('excluded',[]) if profile else [], get_preferences(db,user.id).get('harvest_reservations',{}))
    return render(request,'local_food.html',user,plan=plan,sources=DATA['sources'],
                  pickup=pickup.strftime('%a, %b %d'),demo_total=round(sum(b['quantity']*b['price'] for b in bundles),2),bundles=bundles,offers=sources_for(items,restrictions),shortlist=get_preferences(db,user.id).get('local_food_shortlist',[]),quote=None)

@router.post('/local-food/shortlist')
def shortlist(offer_id: str=Form(...),selected: bool=Form(False),user: User=Depends(current_user),db: Session=Depends(get_db)):
    if offer_id not in {o['id'] for o in DATA['offers']}:raise HTTPException(422,'Unknown produce selection.')
    lock_user(db,user.id)
    prefs=get_preferences(db,user.id)
    values=set(prefs.get('local_food_shortlist',[]))
    if selected:values.add(offer_id)
    else:values.discard(offer_id)
    prefs['local_food_shortlist']=sorted(values)
    save_preferences(db,user.id,prefs);db.commit()
    return RedirectResponse('/local-food?saved=1',303)

@router.post('/local-food/quote')
def quote(request: Request,case_price: float=Form(...),units: int=Form(...),students: int=Form(...),handling: float=Form(0),user: User=Depends(current_user)):
    try:result=bulk_quote(case_price,units,students,handling)
    except ValueError as exc:raise HTTPException(422,str(exc)) from None
    return render(request,'local_quote.html',user,quote=result)

@router.post('/local-food/reserve')
def reserve(bundle_id: str=Form(...),quantity: int=Form(...),user: User=Depends(current_user),db: Session=Depends(get_db)):
    from app.services.harvest_demo import catalog
    if not 0<=quantity<=3:raise HTTPException(422,'Choose zero to three shares.')
    lock_user(db,user.id)
    profile=db.scalar(select(Profile).where(Profile.user_id==user.id))
    rows=catalog((profile.restrictions or []) if profile else [],(profile.interpreted or {}).get('excluded',[]) if profile else [])
    row=next((b for b in rows if b['id']==bundle_id),None)
    if row is None:raise HTTPException(404,'Share not found.')
    if quantity and not row['eligible']:raise HTTPException(422,'This share conflicts with your dietary preferences.')
    prefs=get_preferences(db,user.id);saved=dict(prefs.get('harvest_reservations',{}))
    if quantity:saved[bundle_id]=quantity
    else:saved.pop(bundle_id,None)
    prefs.pop('harvest_demo_confirmation',None)
    prefs['harvest_reservations']=saved
    save_preferences(db,user.id,prefs);db.commit()
    return RedirectResponse('/local-food?reserved=1#my-shares',303)

@router.post('/local-food/plan-with-harvest')
def plan_with_harvest(user: User=Depends(current_user),db: Session=Depends(get_db)):
    from app.services.harvest_demo import BUNDLES
    lock_user(db,user.id)
    prefs=get_preferences(db,user.id);saved=prefs.get('harvest_reservations',{})
    prefs['harvest_ingredients']=sorted({i['name'] for b in BUNDLES if saved.get(b['id'],0)>0 for i in b['contents']})
    save_preferences(db,user.id,prefs);db.commit()
    return RedirectResponse('/survey?harvest=1',303)

PICKUPS={'grounds':'On Grounds · proposed student collection', 'market':'At market · proposed coordinated collection'}

@router.get('/local-food/review')
def review(request: Request,user: User=Depends(current_user),db: Session=Depends(get_db)):
    from app.services.harvest_demo import catalog
    profile=db.scalar(select(Profile).where(Profile.user_id==user.id))
    prefs=get_preferences(db,user.id)
    rows=[b for b in catalog((profile.restrictions or []) if profile else [],(profile.interpreted or {}).get('excluded',[]) if profile else [],prefs.get('harvest_reservations',{})) if b['quantity']]
    return render(request,'harvest_review.html',user,rows=rows,total=round(sum(b['price']*b['quantity'] for b in rows),2),confirmation=prefs.get('harvest_demo_confirmation') if rows and all(b['eligible'] for b in rows) else None,pickups=PICKUPS)

@router.post('/local-food/confirm-demo')
def confirm_demo(pickup: str=Form(...),user: User=Depends(current_user),db: Session=Depends(get_db)):
    from app.services.harvest_demo import catalog
    if pickup not in PICKUPS:raise HTTPException(422,'Choose a listed demonstration pickup.')
    lock_user(db,user.id)
    profile=db.scalar(select(Profile).where(Profile.user_id==user.id))
    prefs=get_preferences(db,user.id)
    rows=[b for b in catalog((profile.restrictions or []) if profile else [],(profile.interpreted or {}).get('excluded',[]) if profile else [],prefs.get('harvest_reservations',{})) if b['quantity']]
    if not rows or any(not b['eligible'] for b in rows):raise HTTPException(422,'Choose a share compatible with your current dietary preferences.')
    import secrets
    prior=prefs.get('harvest_demo_confirmation') or {}
    prefs['harvest_demo_confirmation']={'reference':prior.get('reference') or 'BB-DEMO-'+secrets.token_hex(4).upper(),'pickup':PICKUPS[pickup]}
    save_preferences(db,user.id,prefs);db.commit()
    return RedirectResponse('/local-food/review',303)
