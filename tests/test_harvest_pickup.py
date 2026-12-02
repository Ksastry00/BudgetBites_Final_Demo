import datetime as dt
import pytest
from tests.helpers import signup
from app.models import HarvestOrder
from app.services.harvest_orders import pickup_code,collection_date


def order(client,bundle='plant',pickup='grounds'):
    client.post('/local-food/reserve',data={'bundle_id':bundle,'quantity':1})
    result=client.post('/local-food/orders',data={'pickup':pickup})
    assert result.status_code==200
    with client.app.state.session_factory() as db:return db.query(HarvestOrder).order_by(HarvestOrder.id.desc()).first().id


def test_fulfillment_lifecycle_code_and_terminal_rules(client,monkeypatch):
    signup(client,email='operator@uva.edu')
    monkeypatch.setenv('HARVEST_OPERATOR_EMAILS','operator@uva.edu')
    oid=order(client)
    assert client.get('/local-food/fulfillment').status_code==200
    assert client.post(f'/local-food/orders/{oid}/ready').status_code==409
    assert client.post(f'/local-food/orders/{oid}/collect',data={'code':'BAD'}).status_code==409
    assert client.post(f'/local-food/orders/{oid}/packing').status_code==200
    assert client.post(f'/local-food/orders/{oid}/ready').status_code==200
    with client.app.state.session_factory() as db:code=pickup_code(db.get(HarvestOrder,oid))
    for _ in range(2):assert client.post(f'/local-food/orders/{oid}/collect',data={'code':code}).status_code==200
    assert client.post(f'/local-food/orders/{oid}/cancel').status_code==409
    with client.app.state.session_factory() as db:assert db.get(HarvestOrder,oid).status=='collected'


def test_other_account_cannot_read_or_change_order(client):
    signup(client);oid=order(client)
    with client.app.state.session_factory() as db:ref=db.get(HarvestOrder,oid).reference
    assert client.get('/local-food/fulfillment').status_code==403
    assert client.post(f'/local-food/orders/{oid}/packing').status_code==403
    client.post('/logout');signup(client,email='other@uva.edu')
    assert ref not in client.get('/local-food/review').text
    for action in ['cancel','collect','packing']:
        assert client.post(f'/local-food/orders/{oid}/{action}').status_code==404


def test_cancel_releases_capacity_and_reorder_preserves_snapshot(client):
    signup(client);oid=order(client)
    with client.app.state.session_factory() as db:
        row=db.get(HarvestOrder,oid);items=row.items;total=row.total_cents
    for _ in range(2):assert client.post(f'/local-food/orders/{oid}/cancel').status_code==200
    assert client.post('/local-food/orders',data={'pickup':'grounds'}).status_code==200
    with client.app.state.session_factory() as db:
        rows=db.query(HarvestOrder).order_by(HarvestOrder.id).all()
        assert len(rows)==2 and rows[0].status=='cancelled' and rows[1].status=='reserved'
        assert rows[0].items==items and rows[0].total_cents==total
    client.post('/local-food/reserve',data={'bundle_id':'plant','quantity':3})
    with client.app.state.session_factory() as db:assert db.get(HarvestOrder,oid).items==items


def test_real_local_group_counts_and_no_repeated_caveats(client):
    signup(client)
    assert '0/12 members' in client.get('/local-food').text
    order(client)
    text=client.get('/local-food').text
    assert '1/12 members' in text
    assert 'PROTOTYPE SANDBOX' in text
    assert 'illustrative' not in text.lower() and 'proposed' not in text.lower()


def test_capacity_and_stock_fail_without_partial_order(client,monkeypatch):
    signup(client);order(client)
    monkeypatch.setattr('app.services.harvest_orders.CAPACITY',1)
    # Idempotent repeat still succeeds despite a full window.
    assert client.post('/local-food/orders',data={'pickup':'grounds'}).status_code==200
    client.post('/local-food/reserve',data={'bundle_id':'plant','quantity':2})
    assert client.post('/local-food/orders',data={'pickup':'grounds'}).status_code==422
    assert client.post('/local-food/orders',data={'pickup':'market'}).status_code==200
    with client.app.state.session_factory() as db:assert db.query(HarvestOrder).count()==2
    # Stock cap is global across users/windows, not a per-browser counter.
    from app.services.harvest_demo import BUNDLES
    bundle=next(b for b in BUNDLES if b['id']=='plant')
    monkeypatch.setitem(bundle,'capacity',3)
    client.post('/logout');signup(client,email='new@uva.edu')
    client.post('/local-food/reserve',data={'bundle_id':'plant','quantity':1})
    assert client.post('/local-food/orders',data={'pickup':'grounds'}).status_code==422

@pytest.mark.parametrize('day,hour,expected',[(4,17,'2026-12-05'),(4,18,'2026-12-12'),(5,9,'2026-12-12'),(6,9,'2026-12-12')])
def test_cutoff_is_timezone_aware(monkeypatch,day,hour,expected):
    from zoneinfo import ZoneInfo
    now=dt.datetime(2026,11,30,hour,tzinfo=ZoneInfo('America/New_York'))+dt.timedelta(days=day)
    monkeypatch.setattr('app.services.harvest_orders.planning_now',lambda:now)
    assert collection_date()==expected


def test_migration_preserves_user_data(tmp_path):
    from alembic.config import Config
    from alembic import command
    from app.db import make_engine
    from sqlalchemy import text,inspect
    engine=make_engine('sqlite:///'+str(tmp_path/'upgrade.db'))
    config=Config('alembic.ini')
    with engine.begin() as conn:
        config.attributes['connection']=conn
        command.upgrade(config,'0002_protein_target')
        conn.execute(text("INSERT INTO users (id,email,password_hash,created_at) VALUES (1,'keep@uva.edu','hash','2026-12-01')"))
        command.upgrade(config,'head')
        assert conn.execute(text('SELECT email FROM users WHERE id=1')).scalar()=='keep@uva.edu'
        assert 'harvest_orders' in inspect(conn).get_table_names()

def test_owned_stock_is_explicit_and_added_exactly_once(client,monkeypatch):
    from app.models import PantryItem
    signup(client,email='op@uva.edu');monkeypatch.setenv('HARVEST_OPERATOR_EMAILS','op@uva.edu')
    oid=order(client)
    assert client.post(f'/local-food/orders/{oid}/receive-stock').status_code==409
    client.post(f'/local-food/orders/{oid}/packing');client.post(f'/local-food/orders/{oid}/ready')
    with client.app.state.session_factory() as db:
        code=pickup_code(db.get(HarvestOrder,oid));assert db.query(PantryItem).count()==0
    client.post(f'/local-food/orders/{oid}/collect',data={'code':code})
    with client.app.state.session_factory() as db:assert db.query(PantryItem).count()==0
    for _ in range(2):assert client.post(f'/local-food/orders/{oid}/receive-stock').status_code==200
    with client.app.state.session_factory() as db:
        assert db.query(PantryItem).filter_by(name='tempeh').one().quantity==8
        assert db.query(PantryItem).count()==3

def test_group_members_are_distinct_accounts_not_order_count(client):
    signup(client)
    order(client)
    client.post('/local-food/reserve',data={'bundle_id':'plant','quantity':2})
    client.post('/local-food/orders',data={'pickup':'market'})
    from app.services.harvest_orders import group_counts
    with client.app.state.session_factory() as db:
        assert db.query(HarvestOrder).count()==2
        assert group_counts(db)['plant']==1
