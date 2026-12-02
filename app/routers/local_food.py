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
    from app.services.harvest_orders import collection_date
    pickup=dt.date.fromisoformat(collection_date())
    bundles=catalog(restrictions, (profile.interpreted or {}).get('excluded',[]) if profile else [], get_preferences(db,user.id).get('harvest_reservations',{}))
    from app.services.harvest_orders import group_counts
    counts=group_counts(db)
    for b in bundles:
        b['members']=counts.get(b['id'],0)
        b['progress']=min(100,round(100*b['members']/b['minimum']))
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

from app.services.harvest_orders import PICKUPS,OrderError,place,order_view,transition,availability
from app.models import HarvestOrder
import os

def operator(user):
    return user.email.casefold() in {x.strip().casefold() for x in os.environ.get('HARVEST_OPERATOR_EMAILS','').split(',') if x.strip()}

@router.get('/local-food/review')
def review(request: Request,user: User=Depends(current_user),db: Session=Depends(get_db)):
    from app.services.harvest_demo import catalog
    from app.services.harvest_orders import collection_date
    profile=db.scalar(select(Profile).where(Profile.user_id==user.id));prefs=get_preferences(db,user.id)
    rows=[b for b in catalog((profile.restrictions or []) if profile else [],(profile.interpreted or {}).get('excluded',[]) if profile else [],prefs.get('harvest_reservations',{})) if b['quantity']]
    orders=list(db.scalars(select(HarvestOrder).where(HarvestOrder.user_id==user.id).order_by(HarvestOrder.id.desc()).limit(30)))
    return render(request,'harvest_review.html',user,rows=rows,total=round(sum(b['price']*b['quantity'] for b in rows),2),pickups=PICKUPS,available=availability(db),day=collection_date(),orders=[order_view(o) for o in orders],operator=operator(user),error=request.session.pop('harvest_error',None))

@router.post('/local-food/confirm-demo',include_in_schema=False)
@router.post('/local-food/orders')
def confirm_demo(request: Request,pickup: str=Form(...),user: User=Depends(current_user),db: Session=Depends(get_db)):
    lock_user(db,user.id)
    try:order=place(db,user,pickup)
    except OrderError as exc:
        db.rollback()
        request.session['harvest_error']=str(exc)
        response=review(request,user,db);response.status_code=422
        return response
    db.commit()
    return RedirectResponse('/local-food/review#order-'+str(order.id),303)

@router.post('/local-food/orders/{order_id}/receive-stock')
def receive_stock(order_id: int,user: User=Depends(current_user),db: Session=Depends(get_db)):
    """Explicit ownership acknowledgement; never infer pantry stock from an order."""
    from app.models import PantryItem
    lock_user(db,user.id)
    order=db.get(HarvestOrder,order_id)
    if order is None or order.user_id!=user.id:raise HTTPException(404,'Order not found.')
    if order.status!='collected':raise HTTPException(409,'Collect the order before adding owned ingredients.')
    prefs=get_preferences(db,user.id);received=dict(prefs.get('harvest_received_orders',{}))
    if str(order.id) not in received:
        pantry=list(db.scalars(select(PantryItem).where(PantryItem.user_id==user.id)))
        lookup={(p.name,p.unit):p for p in pantry}
        additions={}
        for share in order.items:
            for ingredient in share['contents']:
                key=(ingredient['name'],ingredient['unit'])
                additions[key]=additions.get(key,0)+ingredient['quantity']*share['quantity']
        if len(set(lookup)|set(additions))>200:raise HTTPException(409,'Make room in your pantry before adding this order.')
        if any(key in lookup and lookup[key].quantity is None for key in additions):
            raise HTTPException(409,'Set quantities for existing unmeasured pantry ingredients before adding this order.')
        for (name,unit),quantity in additions.items():
            row=lookup.get((name,unit))
            if row:row.quantity=round(row.quantity+quantity,4)
            else:db.add(PantryItem(user_id=user.id,name=name,unit=unit,quantity=quantity))
        received[str(order.id)]=True;prefs['harvest_received_orders']=received
        save_preferences(db,user.id,prefs);db.commit()
    return RedirectResponse('/survey#pantry',303)

@router.post('/local-food/orders/{order_id}/{action}')
def order_action(order_id: int,action: str,code: str=Form(''),user: User=Depends(current_user),db: Session=Depends(get_db)):
    lock_user(db,user.id)
    order=db.get(HarvestOrder,order_id)
    if order is None or (order.user_id!=user.id and not operator(user)):raise HTTPException(404,'Order not found.')
    if action not in {'cancel','collect'} and not operator(user):raise HTTPException(403,'Fulfillment access is required.')
    try:transition(db,order,action,code)
    except OrderError as exc:
        db.rollback();raise HTTPException(409,str(exc)) from None
    db.commit()
    return RedirectResponse('/local-food/review#order-'+str(order.id),303)

@router.get('/local-food/fulfillment')
def fulfillment(request: Request,user: User=Depends(current_user),db: Session=Depends(get_db)):
    if not operator(user):raise HTTPException(403,'Fulfillment access is required.')
    orders=list(db.scalars(select(HarvestOrder).where(HarvestOrder.status.in_(['reserved','packing','ready'])).order_by(HarvestOrder.collection_date,HarvestOrder.id).limit(200)))
    return render(request,'harvest_fulfillment.html',user,orders=[order_view(o) for o in orders])
