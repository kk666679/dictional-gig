from aml_engine.detection.canonical import DEFAULT_RULE_ORDER, RULE_EVALUATORS, evaluate_transaction
from aml_engine.entities.transaction import Transaction
from decimal import Decimal
from datetime import datetime, timezone


class Obj:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def _txn(**kw):
    base = dict(
        transaction_id='T1', source_account='A1', destination_account='C-GAMB-001', amount=Decimal('1000'),
        currency='MYR', transaction_time=datetime.now(timezone.utc), payment_channel='online',
        transaction_reference='REF-1', merchant_id='M1', transaction_purpose='top up'
    )
    base.update(kw)
    return Transaction(**base)


def test_canonical_registry_has_all_rules():
    assert DEFAULT_RULE_ORDER == [f'AML-{i:03d}' for i in range(1, 12)]
    assert set(RULE_EVALUATORS.keys()) == set(DEFAULT_RULE_ORDER)


def test_canonical_evaluation_respects_enablement():
    companies = {'C-GAMB-001': Obj(company_id='C-GAMB-001', suspected_gambling_link=True, business_type='gaming', owner_id='O1', merchant_id='M1'), 'A1': Obj(company_id='A1', suspected_gambling_link=False, business_type='groceries', owner_id='O2', merchant_id='M2')}
    txn = _txn()
    res = evaluate_transaction(txn, companies=companies, recent_counts={}, mule_by_account={}, struct_by_account={}, layer_chains=[], enabled_rules={'AML-001'})
    assert [r['rule_id'] for r in res] == ['AML-001']
    assert res[0]['status'] == 'REVIEW_REQUIRED'


def test_canonical_evaluation_emits_all_enabled_rules():
    companies = {'C-GAMB-001': Obj(company_id='C-GAMB-001', suspected_gambling_link=True, business_type='gaming', owner_id='O1', merchant_id='M1'), 'A1': Obj(company_id='A1', suspected_gambling_link=False, business_type='groceries', owner_id='O2', merchant_id='M2')}
    txn = _txn()
    res = evaluate_transaction(txn, companies=companies, recent_counts={}, mule_by_account={}, struct_by_account={}, layer_chains=[], enabled_rules=set(DEFAULT_RULE_ORDER))
    assert [r['rule_id'] for r in res] == DEFAULT_RULE_ORDER
