"""Reading a filed return and a 143(1) notice. Layouts follow real ones; every figure here is made up."""
import json
from datetime import date
from decimal import Decimal as D
from pathlib import Path

import pytest

from parsers.filed_return import read
from parsers.intake import ParseFailure
from tools.make_sample_documents import COMPUTED, FILED, PORTAL_PREFIX, itr1_lines, itr3_lines, notice_lines, pdf

SALARIED = {'salary': 1725000, 'other_sources': 20000, 'total_income': 1745000, 'normal_tax': 149000, 'cess': 5960, 'annual_tax': 154960, 'interest_234a': 245, 'fees': 5000, 'payments': 150000, 'balance': 10210}
PRIVATE = Path(__file__).parent / 'private'


def same(got, want):
    return all(got.get(k, D(0)) == v for k, v in want.items() if k != 'crypto')


def test_reads_a_portal_itr3_with_its_stray_leading_bytes():
    doc = read('Form_pdf_1.pdf', PORTAL_PREFIX + pdf(itr3_lines(FILED)))
    assert (doc['kind'], doc['form'], doc['period']) == ('itr', 'ITR-3', 'ay2026-27') and same(doc['filed'], FILED) and doc['computed'] is None


def test_reads_an_itr1():
    doc = read('x.pdf', pdf(itr1_lines(SALARIED)))
    assert doc['form'] == 'ITR-1' and same(doc['filed'], SALARIED)


def test_reads_both_columns_of_a_notice():
    doc = read('n.pdf', pdf(notice_lines(FILED, COMPUTED)))
    assert (doc['kind'], doc['form'], doc['period'], doc['old_regime']) == ('notice', 'ITR-3', 'ay2026-27', False)
    assert same(doc['filed'], FILED) and same(doc['computed'], COMPUTED)
    assert read('n.pdf', pdf(notice_lines(FILED, FILED, old=True)))['old_regime'] is True


def test_a_refund_is_a_negative_balance():
    paid = {**FILED, 'payments': 50000, 'balance': -7360}
    assert read('x.pdf', pdf(itr3_lines(paid)))['filed']['balance'] == -7360
    assert read('n.pdf', pdf(notice_lines(paid, paid)))['computed']['balance'] == -7360


def test_locked_notice_asks_for_its_password():
    locked = pdf(notice_lines(FILED, FILED), 'abcde1234f01011990')
    with pytest.raises(ParseFailure) as e:
        read('n.pdf', locked)
    assert e.value.code == 'password_required'
    with pytest.raises(ParseFailure) as e:
        read('n.pdf', locked, 'wrong')
    assert e.value.code == 'password_wrong'
    assert read('n.pdf', locked, 'abcde1234f01011990')['kind'] == 'notice'


def test_figures_that_do_not_add_up_are_refused():
    with pytest.raises(ParseFailure, match='add up'):
        read('x.pdf', pdf(itr3_lines({**FILED, 'annual_tax': 99999})))


@pytest.mark.parametrize('body,why', [
    (b'hello', 'PDF or JSON'), (pdf(['A shopping list', 'Milk 20']), 'filed return'), (pdf(itr3_lines(FILED, year='2025-26')), '2025-26'), (b'{"a": 1}', 'ITR JSON'),
])
def test_other_files_get_a_clear_refusal(body, why):
    with pytest.raises(ParseFailure, match=why):
        read('x', body)


def test_nothing_personal_is_returned():
    doc = read('Form_pdf_100000000000001.pdf', pdf(itr3_lines(FILED)))
    assert '100000000000001' not in json.dumps(doc, default=str) and set(doc) == {'kind', 'form', 'period', 'year', 'old_regime', 'filed_on', 'issued_on', 'filed', 'computed'}


def test_the_document_reader_accepts_portal_pdfs_and_redirects_returns():
    from parsers.tax_documents import extract
    form16 = (Path(__file__).parents[1] / 'examples/form16-sample.pdf').read_bytes()
    assert extract('form16.pdf', PORTAL_PREFIX + form16)['fields'] == extract('form16.pdf', form16)['fields']
    for body in (PORTAL_PREFIX + pdf(itr3_lines(FILED)), pdf(notice_lines(FILED, FILED))):
        with pytest.raises(ParseFailure, match='Check my return'):
            extract('Form_pdf.pdf', body)


def test_the_filing_date_is_read():
    assert read('x.pdf', pdf(itr3_lines(FILED)))['filed_on'] == date(2026, 7, 13)
    assert read('n.pdf', pdf(notice_lines(FILED, FILED)))['filed_on'] == date(2026, 7, 13)


def test_reads_the_filed_json():
    base = {'Form_ITR3': {'AssessmentYear': '2026'},
            'PartB-TI': {'Salaries': 0, 'IncomeFromHP': 0, 'ProfBusGain': {'TotProfBusGain': 1200000}, 'CapGain': {'TotalCapGains': 50000}, 'IncFromOS': {'TotIncFromOS': 30000},
                         'DeductionsUndSchVIADtl': {'TotDeductUndSchVIA': 0}, 'TotalIncome': 1280000, 'LossesOfCurrentYearCarriedFwd': 0},
            'PartB_TTI': {'ComputationOfTaxLiability': {'TaxPayableOnTI': {'TaxAtNormalRatesOnAggrInc': 64500, 'TaxAtSpecialRates': 11000, 'Rebate87A': 34500, 'TotalSurcharge': 0, 'EducationCess': 1640, 'GrossTaxLiability': 42640},
                                                        'TaxRelief': {'Section89': 0, 'Section90': 0, 'Section91': 0},
                                                        'IntrstPay': {'IntrstPayUs234A': 0, 'IntrstPayUs234B': 0, 'IntrstPayUs234C': 0, 'LateFilingFee234F': 0}},
                          'TaxPaid': {'TaxesPaid': {'TotalTaxesPaid': 42640}, 'BalTaxPayable': 0}, 'Refund': {'RefundDue': 0}}}
    doc = read('itr.json', json.dumps({'ITR': {'ITR3': base}}).encode())
    assert doc['form'] == 'ITR-3' and same(doc['filed'], FILED)


@pytest.mark.skipif(not (PRIVATE / 'notice_143_1.txt').exists(), reason='a real notice is kept on one computer only')
def test_reads_a_real_notice():
    from parsers.filed_return import parse_notice
    case = json.loads((PRIVATE / 'department_143_1.json').read_text(encoding='utf-8'))
    doc = parse_notice((PRIVATE / 'notice_143_1.txt').read_text(encoding='utf-8').splitlines())
    assert doc['computed']['total_income'] == D(case['total_income']) and doc['computed']['annual_tax'] == D(case['new_tax'])
    assert doc['form'] == 'ITR-3' and doc['computed'] == doc['filed']
