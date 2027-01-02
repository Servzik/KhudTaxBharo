"""Read the totals of a filed return, or both columns of a 143(1) notice.

Accepts the portal's "Download Form" PDF, the filed ITR JSON, and the intimation PDF that CPC emails. Only the
totals in Part B-TI and Part B-TTI are taken: no name, PAN, bank or acknowledgement number leaves this module.
Every document must add up (slab tax + special tax - rebate + surcharge + cess = gross tax), or it is refused.
"""
import json
import re
from datetime import datetime
from decimal import Decimal
from io import BytesIO
from pathlib import Path


from .intake import MAX_BYTES, ParseFailure
from .portal import at
from .tax_documents import PasswordNeeded, pdf_start

ROOT = Path(__file__).resolve().parents[1]
ZERO = Decimal('0')
NUMBER = r'-?\d[\d,]*(?:\.\d+)?'

# (field, the department's printed label). Several rows for one field are added together.
PART_TI = [('salary', r'Salaries \('), ('house', r'^\d+ Income from house property \('), ('business', r'^v Total \(3i'), ('capital_gains', r'^e Total capital gains'),
           ('other_sources', r'^d Total \(\d+a ?\+ ?\d+b ?\+ ?\d+c'), ('deductions', r'^c Total \(\d+a ?\+ ?\d+b\)'), ('total_income', r'^\d+ Total income \('),
           ('losses_cf', r'^\d+ Losses of current year to be carried forward')]
PART_TTI = [('normal_tax', r'^a Tax at normal rates'), ('special_tax', r'^b Tax at special rates'), ('rebate', r'^e Rebate u/s 87A'), ('surcharge', r'Total \(ia ?\+ ?iia\)'),
            ('cess', r'^h Health and Education Cess'), ('annual_tax', r'^i Gross tax liability'), ('relief_89', r'^a Section 89'), ('foreign_credit', r'^b Section 90'), ('foreign_credit', r'^c Section 91'),
            ('interest_234a', r'^a Interest for default in furnishing'), ('interest_234b', r'^b Interest for default in payment'), ('interest_234c', r'^c Interest for deferment'),
            ('fees', r'^d Fee for default'), ('fees', r'^da Fee for furnishing'), ('payments', r'^e Total Taxes Paid'), ('due', r'^\d+ Amount payable'), ('refund', r'^\d+ Refund \(')]
SIMPLE = [('salary', r"under the head '?.?Salaries"), ('other_sources', r'^B\d+ Income from Other Sources'), ('deductions', r'^C\d+ Total deductions'), ('total_income', r'^(?:C\d+ )?Total Income\b(?! \()'),
          ('normal_tax', r'^D\d+ Tax payable on total income'), ('rebate', r'^D\d+ Rebate u/s 87A'), ('cess', r'^D\d+ Health and education Cess'), ('annual_tax', r'^D\d+ Total Tax,? (?:and|&) Cess'),
          ('relief_89', r'^D\d+ Relief u/s 89'), ('interest_234a', r'^D\d+ Interest u/s 234A'), ('interest_234b', r'^D\d+ Interest u/s 234B'), ('interest_234c', r'^D\d+ Interest u/s 234C'),
          ('fees', r'^D\d+a? Fee (?:u/s 234F|for furnishing)'), ('payments', r'^D\d+ Total Taxes Paid'), ('due', r'^D\d+ Amount payable'), ('refund', r'^D\d+ Refund')]
NOTICE = [('salary', r'HEADS OF INCOME Salaries'), ('house', r'^\d+ Income from house property'), ('business', r'^\d+ Profits? and gains'), ('capital_gains', r'^\d+ Capital gains'),
          ('other_sources', r'^\d+ Income from other sources'), ('deductions', r'^\(c\) Total \(\d+a ?\+'), ('total_income', r'^\d+ Total income \['), ('losses_cf', r'^\d+ Losses of current year to be carried forward'),
          ('normal_tax', r'Tax at normal rates'), ('special_tax', r'^\(b\) ?Tax at special rates'), ('rebate', r'Rebate u/s 87A'), ('surcharge', r'^\(iv\) Total \(ia'), ('cess', r'^\(h\) Health and education cess'),
          ('annual_tax', r'Gross Tax Liability \['), ('relief_89', r'\(a\) Section 89'), ('foreign_credit', r'^\(b\) Section 90'), ('foreign_credit', r'^\(c\) Section 91'),
          ('interest_234a', r'Interest u/s 234A'), ('interest_234b', r'Interest u/s 234B'), ('interest_234c', r'Interest u/s 234C'), ('fees', r'^\(d\) Fee u/s 234F'), ('fees', r'^\(e\) Fee u/s 234'),
          ('payments', r'Total tax paid \['), ('balance', r'^\d+ Balance \[')]
JSON_PATHS = {'salary': 'PartB-TI/Salaries', 'house': 'PartB-TI/IncomeFromHP', 'business': 'PartB-TI/ProfBusGain/TotProfBusGain', 'capital_gains': 'PartB-TI/CapGain/TotalCapGains',
              'other_sources': 'PartB-TI/IncFromOS/TotIncFromOS', 'deductions': 'PartB-TI/DeductionsUndSchVIADtl/TotDeductUndSchVIA', 'total_income': 'PartB-TI/TotalIncome', 'losses_cf': 'PartB-TI/LossesOfCurrentYearCarriedFwd',
              **{k: 'PartB_TTI/ComputationOfTaxLiability/' + v for k, v in {
                  'normal_tax': 'TaxPayableOnTI/TaxAtNormalRatesOnAggrInc', 'special_tax': 'TaxPayableOnTI/TaxAtSpecialRates', 'rebate': 'TaxPayableOnTI/Rebate87A', 'surcharge': 'TaxPayableOnTI/TotalSurcharge',
                  'cess': 'TaxPayableOnTI/EducationCess', 'annual_tax': 'TaxPayableOnTI/GrossTaxLiability', 'relief_89': 'TaxRelief/Section89', 'interest_234a': 'IntrstPay/IntrstPayUs234A',
                  'interest_234b': 'IntrstPay/IntrstPayUs234B', 'interest_234c': 'IntrstPay/IntrstPayUs234C'}.items()},
              'payments': 'PartB_TTI/TaxPaid/TaxesPaid/TotalTaxesPaid', 'due': 'PartB_TTI/TaxPaid/BalTaxPayable', 'refund': 'PartB_TTI/Refund/RefundDue'}
JSON_SUMS = {'foreign_credit': ('TaxRelief/Section90', 'TaxRelief/Section91'), 'fees': ('IntrstPay/LateFilingFee234F', 'IntrstPay/FeeFurnish234I')}
JSON_ITR1 = {'salary': 'ITR1_IncomeDeductions/IncomeFromSal', 'house': 'ITR1_IncomeDeductions/TotalIncomeChargeableUnHP', 'other_sources': 'ITR1_IncomeDeductions/IncomeOthSrc',
             'deductions': 'ITR1_IncomeDeductions/DeductUndChapVIA/TotalChapVIADeductions', 'total_income': 'ITR1_IncomeDeductions/TotalIncome', 'normal_tax': 'ITR1_TaxComputation/TotalTaxPayable',
             'rebate': 'ITR1_TaxComputation/Rebate87A', 'cess': 'ITR1_TaxComputation/EducationCess', 'annual_tax': 'ITR1_TaxComputation/GrossTaxLiability', 'relief_89': 'ITR1_TaxComputation/Section89',
             'interest_234a': 'ITR1_TaxComputation/IntrstPay/IntrstPayUs234A', 'interest_234b': 'ITR1_TaxComputation/IntrstPay/IntrstPayUs234B', 'interest_234c': 'ITR1_TaxComputation/IntrstPay/IntrstPayUs234C',
             'fees': 'ITR1_TaxComputation/IntrstPay/LateFilingFee234F', 'payments': 'TaxPaid/TaxesPaid/TotalTaxesPaid', 'due': 'TaxPaid/BalTaxPayable', 'refund': 'Refund/RefundDue'}


def _n(text):
    return Decimal(text.replace(',', ''))


def _settle(v):
    """Give the balance one sign (payable +, refund -) and make sure the figures add up."""
    get = lambda k: v.get(k, ZERO)
    if not {'total_income', 'annual_tax', 'cess'} <= set(v):
        raise ParseFailure('The tax totals could not be found in this file. Download it from the portal again and try once more.')
    gross = get('normal_tax') + get('special_tax') - get('rebate') + get('surcharge') + get('cess')
    if abs(gross - get('annual_tax')) > 2:
        raise ParseFailure('The figures read from this file do not add up, so they were not used. Compare it with the portal by hand.')
    worked = max(ZERO, get('annual_tax') - get('relief_89') - get('foreign_credit')) + sum(get(k) for k in ('interest_234a', 'interest_234b', 'interest_234c', 'fees')) - get('payments')
    printed = v.pop('due', ZERO) - v.pop('refund', ZERO) if 'due' in v or 'refund' in v else v.get('balance')
    if printed is None or abs(abs(printed) - abs(worked)) > 11:      # rounded to ten rupees on the form
        raise ParseFailure('The figures read from this file do not add up, so they were not used. Compare it with the portal by hand.')
    v['balance'] = abs(printed) if worked > 0 else -abs(printed)
    return v


def _single(lines, rules):
    """The amount printed after the item's own number: "2e 34,500". A blank amount leaves the number last, and is skipped."""
    v = {}
    for field, label in rules:
        coded = not (rules is SIMPLE and field in ('deductions', 'total_income'))      # ITR-1 prints these two without a number
        code = r'.*\s(?:\d{1,2}[a-z]{0,4}|[A-Z]\d{1,2}[a-z]?)' if coded else r'.*'
        for line in lines:
            m = re.search(label + code + r'\s+(' + NUMBER + r')$', line)
            if m:
                v[field] = v.get(field, ZERO) + _n(m.group(1))
                break
    return v


def _year(lines):
    found = re.search(r'\b(20\d\d)-(\d\d)\b', ' '.join(lines))
    return found.group(0) if found else None


def _check_year(year):
    if year != '2026-27':
        raise ParseFailure(f'This file is for AY {year}. Only AY 2026-27 can be checked for now.' if year else 'The assessment year could not be found in this file.')


def _day(text, form):
    try:
        return datetime.strptime(text, form).date()
    except ValueError:
        return None


def _result(kind, form, year, filed, computed=None, old_regime=None, filed_on=None, issued_on=None):
    _check_year(year)
    return {'kind': kind, 'form': form, 'period': 'ay2026-27', 'year': year, 'old_regime': old_regime, 'filed_on': filed_on, 'issued_on': issued_on, 'filed': _settle(filed), 'computed': _settle(computed) if computed is not None else None}


def parse_notice(lines):
    text = '\n'.join(lines)
    filed, computed = {}, {}
    for field, label in NOTICE:
        for line in lines:
            m = re.search(label + r'.*\s(' + NUMBER + r')\s+(' + NUMBER + r')$', line)
            if m:
                filed[field] = filed.get(field, ZERO) + _n(m.group(1))
                computed[field] = computed.get(field, ZERO) + _n(m.group(2))
                break
    form, choice = re.search(r'\bITR-?\s?([1-7])\b', text), re.search(r'Old Tax Regime (Yes|No) (Yes|No)', text)
    year = re.search(r'A\.Y\.\s*:?\s*(20\d\d-\d\d)', text)
    filed_on = re.search(r'\bITR-?\s?[1-7]\s+\w+\s+(\d\d/\d\d/20\d\d)(?:\s+(\d\d/\d\d/20\d\d))?', text)      # filed on, then the notice's own date
    return _result('notice', 'ITR-' + form.group(1) if form else 'ITR', year and year.group(1), filed, computed,
                   choice.group(2) == 'Yes' if choice else None, _day(filed_on.group(1), '%d/%m/%Y') if filed_on else None,
                   _day(filed_on.group(2), '%d/%m/%Y') if filed_on and filed_on.group(2) else None)


def parse_itr(first, tail):
    form = re.search(r'\bITR-?\s?([1-4])\b', ' '.join(first))
    if not form:
        raise ParseFailure('This does not look like a filed return or a 143(1) notice. Choose the PDF from “View Filed Returns → Download Form”, or the notice emailed by CPC.')
    number = form.group(1)
    if number in '14':
        filed = _single(tail, SIMPLE)
    else:
        split = next((i for i, l in enumerate(tail) if re.search(r'PART\s*B\s*-\s*TTI', l)), len(tail))
        filed = {**_single(tail[:split], PART_TI), **_single(tail[split:], PART_TTI)}
    filed_on = re.search(r'Date of Filing\s*:?\s*(\d\d-[A-Za-z]{3}-20\d\d)', ' '.join(first))
    return _result('itr', 'ITR-' + number, _year(first), filed, filed_on=_day(filed_on.group(1), '%d-%b-%Y') if filed_on else None)


def _lines(page):
    out = [' '.join(l.split()) for l in (page.extract_text() or '').splitlines()]
    page.close()
    return [l for l in out if l]


def _read_pdf(body, password):
    import pdfplumber      # here, not at the top: the online edition downloads it after the page has opened
    try:
        with pdfplumber.open(BytesIO(body), password=password or '') as pdf:
            if len(pdf.pages) > 300:
                raise ParseFailure('This PDF has too many pages for a return.')
            first = _lines(pdf.pages[0])
            if re.search(r'Intimation u/s 143|A\.Y\.\s*20\d\d-\d\d has been processed|under section 143\(1\)', '\n'.join(first), re.I):
                return parse_notice(first + [l for page in pdf.pages[1:] for l in _lines(page)])
            if re.search(r'\bITR-?\s?[1-4]\b', ' '.join(first)):
                _check_year(_year(first))              # say so at once, before reading a long return
            # A filed ITR-3 runs to 80 pages and the tax is near the end: read back only as far as Part B-TI.
            tail = []
            for page in reversed(pdf.pages[1:]):
                tail = _lines(page) + tail
                if any(re.search(r'PART\s*B\s*-\s*TI\s*-', l) for l in tail):
                    break
            return parse_itr(first, tail if tail and any(re.search(r'PART\s*B\s*-\s*TI\s*-', l) for l in tail) else first + tail)
    except ParseFailure:
        raise
    except Exception as exc:
        if 'password' in repr(exc).lower():
            raise PasswordNeeded('That password did not open the file. For a tax notice it is your PAN in small letters followed by your birth date, like abcde1234f01011990.' if password else
                                 'This file is locked. For a tax notice the password is your PAN in small letters followed by your birth date, like abcde1234f01011990.',
                                 'password_wrong' if password else 'password_required') from None
        raise ParseFailure('This PDF could not be read. Download it again and try once more.') from None


def _read_json(body):
    try:
        doc = json.loads(body, parse_float=Decimal)
    except (ValueError, UnicodeDecodeError):
        raise ParseFailure('Choose a PDF or JSON file: your filed return, or the 143(1) notice.') from None
    forms = [k for k in (doc.get('ITR') or {}) if k in ('ITR1', 'ITR2', 'ITR3')] if isinstance(doc, dict) and isinstance(doc.get('ITR'), dict) else []
    if len(forms) != 1:
        raise ParseFailure('This is not a filed ITR JSON for ITR-1, ITR-2 or ITR-3. AIS and pre-filled data files cannot be checked here.')
    base, form = doc['ITR'][forms[0]], forms[0]
    amount = lambda path: at(base, path) if isinstance(at(base, path), (int, Decimal)) and not isinstance(at(base, path), bool) else None
    filed = {k: Decimal(amount(p)) for k, p in (JSON_ITR1 if form == 'ITR1' else JSON_PATHS).items() if amount(p) is not None}
    if form != 'ITR1':
        for field, paths in JSON_SUMS.items():
            found = [Decimal(amount('PartB_TTI/ComputationOfTaxLiability/' + p)) for p in paths if amount('PartB_TTI/ComputationOfTaxLiability/' + p) is not None]
            if found:
                filed[field] = sum(found, ZERO)
    start = str(at(base, f'Form_{form}/AssessmentYear') or '')
    return _result('itr', form.replace('ITR', 'ITR-'), f'{start}-{(int(start) + 1) % 100:02d}' if re.fullmatch(r'20\d\d', start) else None, filed)


def read(filename, body, password=''):
    if not body or len(body) > MAX_BYTES:
        raise ParseFailure('Choose a file up to 15 MB.')
    pdf = pdf_start(body)
    return _read_pdf(pdf, password) if pdf else _read_json(body)
