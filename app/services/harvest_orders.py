"""Transactional pickup orders. Catalog is a sandbox; fulfillment is persistent."""
import datetime as dt
import hashlib
import hmac
import json
import secrets
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from app.config import settings
from app.models import HarvestOrder,HarvestCoordinator,Profile
from app.services.preferences import get_preferences
from app.services.harvest_demo import catalog
from app.services.weeks import planning_now

PICKUPS={'grounds':'Student collection · Saturday 10–11 AM','market':'Community collection · Saturday 11 AM–noon'}
CAPACITY=24

class OrderError(ValueError):pass

def collection_date():
    now=planning_now();day=now.date()
    saturday=day+dt.timedelta(days=(5-day.weekday())%7)
    # Close reservations Friday at 6 PM, and never book a past/same-day slot.
    if now>=dt.datetime.combine(saturday-dt.timedelta(days=1),dt.time(18),now.tzinfo):saturday+=dt.timedelta(days=7)
    return saturday.isoformat()

def lock_orders(db):
    if db.get(HarvestCoordinator,1) is None:
        try:
            with db.begin_nested():
                db.add(HarvestCoordinator(id=1));db.flush()
        except IntegrityError:pass
    db.execute(update(HarvestCoordinator).where(HarvestCoordinator.id==1).values(id=1))

def pickup_code(order):
    return hmac.new(settings.secret_key.encode(),order.reference.encode(),hashlib.sha256).hexdigest()[:8].upper()

def order_view(order):
    return dict(id=order.id,reference=order.reference,collection_date=order.collection_date,pickup=PICKUPS.get(order.pickup,order.pickup),status=order.status,items=order.items,total=order.total_cents/100,code=pickup_code(order))

def availability(db):
    rows=list(db.scalars(select(HarvestOrder).where(HarvestOrder.collection_date==collection_date(),HarvestOrder.status!='cancelled')))
    return {key:max(0,CAPACITY-sum(o.pickup==key for o in rows)) for key in PICKUPS}

def group_counts(db):
    rows=db.scalars(select(HarvestOrder).where(HarvestOrder.collection_date==collection_date(),HarvestOrder.status!='cancelled'))
    counts={}
    for order in rows:
        for item in order.items:counts.setdefault(item['id'],set()).add(order.user_id)
    return {key:len(users) for key,users in counts.items()}

def place(db,user,pickup):
    if pickup not in PICKUPS:raise OrderError('Choose a listed pickup window.')
    lock_orders(db)
    prefs=get_preferences(db,user.id)
    profile=db.scalar(select(Profile).where(Profile.user_id==user.id))
    rows=[b for b in catalog((profile.restrictions or []) if profile else [],(profile.interpreted or {}).get('excluded',[]) if profile else [],prefs.get('harvest_reservations',{})) if b['quantity']]
    if not rows or any(not b['eligible'] for b in rows):raise OrderError('Choose shares compatible with your current dietary preferences.')
    day=collection_date()
    payload=[user.id,day,pickup,[(b['id'],b['quantity'],b['price']) for b in rows]]
    key=hashlib.sha256(json.dumps(payload).encode()).hexdigest()
    # An identical repeat returns the same active order, even when the slot fills.
    existing=db.scalar(select(HarvestOrder).where(HarvestOrder.checkout_key==key))
    if existing and existing.status!='cancelled':return existing
    if existing:
        existing.checkout_key=hashlib.sha256((key+secrets.token_hex(8)).encode()).hexdigest()
        db.flush()
    if availability(db)[pickup]<=0:raise OrderError('That pickup window is full. Choose another window.')
    active=list(db.scalars(select(HarvestOrder).where(HarvestOrder.collection_date==day,HarvestOrder.status!='cancelled')))
    for b in rows:
        sold=sum(i['quantity'] for o in active for i in o.items if i['id']==b['id'])
        if sold+b['quantity']>b['capacity']:raise OrderError(b['name']+' is sold out. Reduce your selection or choose another share.')
    items=[{k:b[k] for k in ('id','name','quantity','price','contents')} for b in rows]
    order=HarvestOrder(user_id=user.id,reference='BB-'+secrets.token_hex(6).upper(),checkout_key=key,collection_date=day,pickup=pickup,status='reserved',items=items,total_cents=sum(round(b['price']*100)*b['quantity'] for b in rows))
    db.add(order);db.flush();return order

def transition(db,order,action,code=''):
    lock_orders(db);db.refresh(order)
    if action=='cancel':
        if order.status=='cancelled':return
        if order.status not in {'reserved','packing','ready'}:raise OrderError('Collected orders cannot be cancelled.')
        order.status='cancelled'
    elif action in {'packing','ready'}:
        if order.status==action:return
        expected='reserved' if action=='packing' else 'packing'
        if order.status!=expected:raise OrderError('Complete the previous fulfillment step first.')
        order.status=action
    elif action=='collect':
        if not hmac.compare_digest(pickup_code(order),code.strip().upper()):raise OrderError('The pickup code does not match.')
        if order.status=='collected':return
        if order.status!='ready':raise OrderError('Your order is not ready for collection yet.')
        order.status='collected'
    else:raise OrderError('Unknown order action.')
    db.flush()
