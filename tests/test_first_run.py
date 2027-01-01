"""The path of a first-time user: one amount everywhere, no dead ends, and nothing to sign up for first."""
from datetime import date
from decimal import Decimal as D

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.rules import load_pack
from engine.compute import compute
from engine.guided import GuidedUpdate, apply
from engine.models import Entry, Evidence, ReturnData
from engine.planner import plan

PACK = load_pack('ay2026-27')
LATE = date(2026, 12, 28)
MANDATORY = 'Confirm whether filing is mandatory'


def salaried(amounts, **profile):
    d = ReturnData(entries=[Entry(category=k, amount=D(v), evidence=Evidence(confirmed=True)) for k, v in amounts.items()])
    d.profile = d.profile.model_copy(update={'residency': 'ROR', 'residency_confirmed': True, 'filing_date': LATE, 'return_kind': 'belated', **profile})
    return d


def run(d):
    r = compute(d, PACK, LATE)
    return r, plan(d, r, PACK, LATE)


def test_the_estimate_and_the_filing_screen_show_one_amount():
    r, p = run(salaried({'salary': '1500000', 'savings_interest': '12000', 'deposit_interest': '45000', 'tds': '70000'}))
    new = r['regimes']['new']
    assert D(new['fees']) == 5000
    assert D(new['estimated_balance']) == D(p['deadline']['if_filed_today']['estimated_balance']) == 48300
    assert not [b for b in r['blockers'] if MANDATORY in b]


def test_filing_is_only_assumed_when_income_or_foreign_holdings_require_it():
    r, _ = run(salaried({'salary': '300000'}))
    assert D(r['regimes']['new']['fees']) == 0 and [b for b in r['blockers'] if MANDATORY in b]
    r, _ = run(salaried({'salary': '300000'}, foreign_assets=True))
    assert D(r['regimes']['new']['fees']) == 1000 and not [b for b in r['blockers'] if MANDATORY in b]
    r, _ = run(salaried({'salary': '1500000'}, filing_required='no'))       # the person's own answer always wins
    assert D(r['regimes']['new']['fees']) == 0


def test_the_duty_to_file_does_not_depend_on_the_regime_or_the_order_of_losses():
    # ₹5.25 lakh of income means a return is due, even though old-regime deductions bring the taxed figure to ₹3.25 lakh.
    r, _ = run(salaried({'salary': '600000', '80c': '150000', '80ccd1b': '50000', '80d_self': '25000'}))
    assert D(r['regimes']['old']['total_income']) == 325000 and D(r['regimes']['new']['total_income']) == 525000
    assert D(r['regimes']['new']['fees']) == 5000 and D(r['regimes']['old']['fees']) == 1000
    # Losses that can be used in several orders are worked out several times; the fee and the question still come once.
    r, p = run(salaried({'salary': '900000', 'fno_profit': '-200000', 'fno_turnover': '3000000', 'stcg_111a': '300000', 'stcg_other': '-50000', 'tds': '20000'}))
    assert D(r['regimes']['new']['fees']) == 5000 and not [b for b in r['blockers'] if MANDATORY in b]
    assert D(r['regimes']['new']['estimated_balance']) == D(p['deadline']['if_filed_today']['estimated_balance'])
    r, _ = run(salaried({'salary': '200000', 'fno_profit': '-20000', 'fno_turnover': '300000', 'stcg_111a': '30000'}))
    assert len([b for b in r['blockers'] if MANDATORY in b]) == 1


def test_final_checks_finish_when_the_app_decides_about_an_audit():
    done = apply(GuidedUpdate(data=salaried({'salary': '1500000'}), step='finish',
                              answers={'income_complete': 'yes', 'reconciled': 'yes', 'audit': 'unconfirmed', 'filing_required': 'unconfirmed'}))
    assert 'finish' in done.guide.completed
    still_open = apply(GuidedUpdate(data=salaried({'salary': '1500000'}), step='finish', answers={'income_complete': 'yes', 'reconciled': 'no'}))
    assert 'finish' not in still_open.guide.completed


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path / 'private.vault'), base_url='http://127.0.0.1') as c:
        c.headers['X-ITR-Token'] = c.get('/api/session').json()['token']
        yield c


def draft(client):
    """Answers given before there is a vault: computed, never stored."""
    data = client.post('/api/preview', json={'profile': {'id': 'draft', 'name': 'My return', 'period': 'ay2026-27', 'income_types': []}}).json()['data']
    for step, body in (('sources', {'sources': ['salary'], 'answers': {'residency': 'ROR'}}), ('salary', {'values': {'salary': '1500000'}}),
                       ('finish', {'answers': {'income_complete': 'yes', 'reconciled': 'yes'}})):
        data = client.post('/api/guided/apply', json={'data': data, 'step': step, **body}).json()['data']
    return data


def test_a_draft_needs_no_passphrase_and_is_kept_whole_when_saved(client, tmp_path):
    data = draft(client)
    assert not (tmp_path / 'private.vault').exists()
    assert client.post('/api/returns/save-draft', json=data).status_code == 423
    client.post('/api/unlock', json={'passphrase': 'synthetic passphrase only', 'create': True})
    saved = client.post('/api/returns/save-draft', json=data).json()
    rid = saved['data']['profile']['id']
    assert rid != 'draft' and [x['id'] for x in client.get('/api/returns').json()] == [rid]
    assert saved['data']['entries'] == data['entries'] and saved['data']['guide']['completed'] == data['guide']['completed']
    assert saved['data']['profile']['income_complete'] and saved['data']['profile']['reconciliation_complete']
    assert client.put('/api/returns/' + rid, json={'data': saved['data'], 'revision': saved['revision']}).status_code == 200


def test_saving_a_draft_applies_the_same_checks_as_any_save(client):
    data = draft(client)
    client.post('/api/unlock', json={'passphrase': 'synthetic passphrase only', 'create': True})
    data['entries'][0]['amount'] = '-5'
    assert client.post('/api/returns/save-draft', json=data).status_code == 400
    assert client.get('/api/returns').json() == []


def test_every_income_type_can_be_chosen_together():
    from engine.guided import SOURCES
    d = apply(GuidedUpdate(data=ReturnData(), step='sources', sources=list(SOURCES), answers={'residency': 'ROR'}))
    assert set(d.guide.sources) == set(SOURCES) and 'sources' in d.guide.completed
