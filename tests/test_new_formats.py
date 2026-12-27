"""Scanned PDFs (text recognition), old .xls, and password-protected Excel (made-up sample files)."""
import sys
from decimal import Decimal as D
from pathlib import Path

import pytest

from parsers.intake import ParseFailure
from parsers.tax_documents import extract

FX = Path(__file__).resolve().parent / 'fixtures'


def keyed(doc):
    return {f['key']: f['value'] for f in doc['fields']}


def test_old_xls_reads_like_xlsx():
    d = extract('lemonn.xls', (FX / 'lemonn-sample.xls').read_bytes())
    assert d['broker'] == 'Lemonn' and keyed(d) == {'stcg_111a': D('1200.50'), 'ltcg_112a': D('-3000.00')}
    assert d['meta']['period'] == 'ay2026-27' and any('matches' in i['label'] for i in d['info'])


@pytest.mark.parametrize('name,password,broker', [('groww-locked.xlsx', 'sample-pass-1', 'Groww'), ('lemonn-locked.xls', 'sample-pass-2', 'Lemonn')])
def test_password_protected_excel(name, password, broker):
    body = (FX / name).read_bytes()
    with pytest.raises(ParseFailure) as missing:
        extract(name, body)
    assert missing.value.code == 'password_required'
    with pytest.raises(ParseFailure) as wrong:
        extract(name, body, 'not-it')
    assert wrong.value.code == 'password_wrong'
    assert extract(name, body, password)['broker'] == broker


def test_scanned_form16_is_recognised_and_left_unticked():
    pytest.importorskip('rapidocr_onnxruntime', reason='this computer cannot read scans; the download check tests it on those that can')
    d = extract('form16-scan.pdf', (FX / 'form16-scanned.pdf').read_bytes())
    f = {x['key']: x for x in d['fields']}
    assert d['kind'] == 'form16' and d['meta'].get('ocr')
    assert f['salary']['value'] == D('1800000.00') and f['tds']['value'] == D('154800.00')   # same figures as the digital PDF
    assert not any(x['use'] for x in d['fields'])                                             # the person ticks after checking
    assert 'scan' in d['warnings'][0]


@pytest.mark.parametrize('missing', ['numpy', 'rapidocr_onnxruntime'])
def test_a_computer_without_text_recognition_gets_a_plain_answer(monkeypatch, missing):
    """Some computers cannot install it (Intel Macs, for one). The app still runs, and says what it cannot do."""
    from parsers import ocr
    from tools.make_sample_documents import pdf
    monkeypatch.setitem(sys.modules, missing, None)          # importing it now fails, as if it were not installed
    ocr._engine.cache_clear()
    with pytest.raises(ParseFailure, match='scanned.*not available on this computer'):
        extract('scan.pdf', (FX / 'form16-scanned.pdf').read_bytes())
    with pytest.raises(ParseFailure, match='does not look like'):       # a short digital PDF is not a scan
        extract('list.pdf', pdf(['A shopping list', 'Milk 2']))
    ocr._engine.cache_clear()
