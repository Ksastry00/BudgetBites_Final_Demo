from sqlalchemy import select
from app.models import Plan
from tests.helpers import signup


def checks(html):
    # Verify the check's meaning independently of the visual layout around it.
    from html.parser import HTMLParser
    class Parser(HTMLParser):
        def __init__(self):
            super().__init__();self.rows={}
        def handle_starttag(self,tag,attrs):
            attrs=dict(attrs)
            if 'data-check-label' in attrs:
                self.rows[attrs['data-check-label']]=attrs['data-check-status']
    parser=Parser();parser.feed(html);return parser.rows


def generate(client,**values):
    signup(client);client.post('/survey',data=dict(budget='150',**values))
    return client.post('/plan/generate',data={'start_mode':'next_week'}).text


def test_goal_shortfall_is_never_called_verified(client):
    html=generate(client,goal='calorie_target',calorie_target='4500')
    assert 'Needs review' in html and 'Verified plan' not in html
    assert checks(html)['Nutrition goal']=='Needs review'


def test_unparsed_notes_remain_visible_after_edits(client):
    html=generate(client,free_text='Only locally sourced seasonal ingredients')
    assert checks(html)['Extra notes']=='Needs review'
    client.post('/plan/days/2/skip')
    assert checks(client.get('/').text)['Extra notes']=='Needs review'


def test_legacy_plan_is_unverified_when_rule_snapshot_is_missing(client):
    generate(client)
    with client.app.state.session_factory() as db:
        p=db.scalar(select(Plan));st=dict(p.settings);st.pop('restrictions');p.settings=st;db.commit()
    html=client.get('/').text
    assert checks(html)['Diet and kitchen rules']=='Not recorded' and 'Checks incomplete' in html


def test_clean_plan_shows_individual_scoped_checks(client):
    html=generate(client)
    assert 'Checks passed' in html and checks(html)['Budget estimate']=='Passed'
    assert checks(html)['Nutrition goal']=='Not requested'
