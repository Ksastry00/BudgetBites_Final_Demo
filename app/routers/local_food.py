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
    return render(request,'local_food.html',user,plan=plan,sources=DATA['sources'],
                  offers=sources_for(items,restrictions),shortlist=get_preferences(db,user.id).get('local_food_shortlist',[]),quote=None)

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
