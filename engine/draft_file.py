"""A draft ITR-1 that opens in the Income Tax Department's own filing tool ("Import draft ITR").

The tool checks it, recalculates it and files it; this file cannot be uploaded to the portal directly.
Two rules, both learned by loading files into the tool:
- A total sent without its details is silently dropped. So every rupee of income goes in with its details, or no
  file is made. Credits that lack details are left out and listed, which can only make the tax look higher.
- Name, PAN and birth date cannot be typed in the tool, so they are asked for here. Everything else personal can be.
No software ID is written: those belong to registered software makers, and the tool adds its own.
"""
import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from pydantic import Field, field_validator

from .models import Model

ZERO = Decimal('0')
INCOME = {'salary', 'savings_interest', 'deposit_interest', 'other_interest', 'family_pension', 'other_income', 'ltcg_112a', 'agri_income'}
CREDITS = {'tds': ('Tax deducted (TDS)', 'Tax Paid → Schedule TDS1 (employer) or TDS2 (banks and others), one row for each, from Form 26AS'),
           'tcs': ('Tax collected (TCS)', 'Tax Paid → Sch TCS, from Form 26AS'),
           'advance_tax': ('Advance tax', 'Tax Paid → Advance tax and Self-Assessment tax payments, one row for each challan'),
           'self_assessment': ('Self-assessment tax', 'Tax Paid → Advance tax and Self-Assessment tax payments, one row for each challan')}
# These change nothing in a new-regime ITR-1, so they need no place in the file.
NO_EFFECT = {'employer_nps', 'nps_salary', '80c', '80ccd1b', '80d_self', '80d_parents', '80e', '80g', 'hra_received', 'hra_salary', 'rent_paid', 'professional_tax', 'self_interest'}
HOUSE = {'rent_annual_value', 'municipal_tax', 'let_interest'}


class NotReady(ValueError):
    """This return can't be put in a file yet; the message says why."""


class Filer(Model):
    """Typed for one file and used once. Never stored with the return."""
    first_name: str = Field(default='', max_length=25)
    middle_name: str = Field(default='', max_length=25)
    last_name: str = Field(min_length=1, max_length=75)
    pan: str
    dob: date
    ltcg_sale_value: Decimal = Field(default=ZERO, ge=0, max_digits=14, decimal_places=2)
    employer_name: str = Field(default='', max_length=125)
    employer_tan: str = ''
    employer_tds: Decimal = Field(default=ZERO, ge=0, max_digits=14, decimal_places=2)

    @field_validator('first_name', 'middle_name', 'last_name', 'employer_name', 'pan', 'employer_tan', mode='before')
    @classmethod
    def tidy(cls, value):
        return ' '.join(str(value or '').split()).upper()

    @field_validator('pan')
    @classmethod
    def person(cls, value):
        if not re.fullmatch(r'[A-Z]{3}P[A-Z]\d{4}[A-Z]', value):     # the fourth letter is P for a person
            raise ValueError('PAN')
        return value

    @field_validator('employer_tan')
    @classmethod
    def deductor(cls, value):
        if value and not re.fullmatch(r'[A-Z]{4}\d{5}[A-Z]', value):
            raise ValueError('TAN')
        return value

    @field_validator('dob')
    @classmethod
    def born(cls, value):
        if not date(1900, 1, 1) <= value <= date(2026, 3, 31):
            raise ValueError('birth date')
        return value


def _r(value):
    return int(Decimal(value).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def _inr(value):
    s, out = str(abs(_r(value))), ''
    s, out = (s[:-3], ',' + s[-3:]) if len(s) > 3 else ('', s)
    while s:
        s, out = s[:-2], (',' if len(s) > 2 else '') + s[-2:] + out
    return '₹' + out


def refuse(data, result):
    """Why a file can't be made yet, or None."""
    p, a = data.profile, {k: Decimal(v) for k, v in result['input_totals'].items() if Decimal(v)}
    if p.period != 'ay2026-27':
        return 'The department has not published the return format for this year yet.'
    if p.return_kind not in ('original', 'belated'):
        return f'A file for {"an updated" if p.return_kind == "updated" else "a revised"} return is not ready yet. Use “Fill the portal” instead.'
    if result['form'] != 'ITR-1 candidate':
        return f'The file covers ITR-1 for now, and this return needs {result["form"].replace(" candidate", "")}. Use “Fill the portal” instead.'
    if HOUSE & set(a):
        return 'Rent from a house needs the tenant and loan details, which the file does not carry yet. Use “Fill the portal” instead.'
    if 'dividends' in a:
        return 'The return asks for dividends by quarter, which the file does not carry yet. Use “Fill the portal” instead.'
    if result['comparison_choice'] == 'old':
        return 'The file covers the new regime for now, and you chose the old regime. Use “Fill the portal” instead.'
    if result['actions']:                 # unconfirmed or undated entries are not counted, so they would be missing from the file
        n = len(result['actions'])
        return f'There {"is 1 thing" if n == 1 else f"are {n} things"} to finish first. See “To do before filing” in Your estimate.'
    unknown = set(a) - INCOME - set(CREDITS) - NO_EFFECT
    if data.arrears or unknown:
        return 'Part of this return (' + ('salary arrears' if data.arrears else ', '.join(sorted(unknown))) + ') does not fit in the file yet. Use “Fill the portal” instead.'
    return None


def offer(data, result):
    """What the filing page shows: nothing unless this is an ITR-1 for a year whose format is published."""
    if data.profile.period != 'ay2026-27' or result['form'] != 'ITR-1 candidate':
        return None
    why, get = refuse(data, result), lambda k: _r(result['input_totals'].get(k, 0))
    from .portal_lines import shares
    lines = shares(data, result, 'ltcg_112a', True)
    sale = lines['tables'][0][1]['rows'][0][0]['copy'] if lines['tables'] and lines['complete'] else ''
    return {'sale_value': sale, 'ready': why is None, 'why': why, 'gain': get('ltcg_112a'), 'tds': get('tds'), 'salary': get('salary')}


def build(data, result, filer, today):
    why = refuse(data, result)
    if why:
        raise NotReady(why)
    a = {k: Decimal(v) for k, v in result['input_totals'].items()}
    get = lambda k: a.get(k, ZERO)
    trace = {l['id']: l for l in result['regimes']['new']['trace']}
    amt = lambda k: _r(trace[k]['amount'])
    gain, sold = _r(get('ltcg_112a')), _r(filer.ltcg_sale_value)
    if gain and not sold:
        raise NotReady('Enter the total sale value of the shares and funds behind your long-term gain. Your broker’s tax report shows it.')
    if gain and sold < gain:
        raise NotReady(f'The sale value is less than the gain of {_inr(gain)}. Check it in your broker’s tax report.')
    employer = _r(filer.employer_tds) if filer.employer_tan and filer.employer_name else 0
    if employer > _r(get('tds')):
        raise NotReady(f'Your employer’s TDS is more than the total TDS you entered ({_inr(get("tds"))}). Correct one of them.')

    # Income
    gross, standard = _r(get('salary')), _r(trace['salary']['inputs']['standard_deduction']) if get('salary') else 0
    rows = [{'OthSrcNatureDesc': code, **extra, 'OthSrcOthAmount': _r(value)} for code, extra, value in (
        ('SAV', {}, get('savings_interest')), ('IFD', {}, get('deposit_interest')), ('FAP', {}, get('family_pension')),
        ('OTH', {'OthSrcOthNatOfInc': 'OTHER INTEREST AND INCOME'}, get('other_interest') + get('other_income'))) if value]
    others = amt('other_sources')
    income = gross - standard + others
    nps, total = amt('deductions'), amt('total_income')
    chapter = lambda: {**{k: 0 for k in ('Section80C', 'Section80CCC', 'Section80CCDEmployeeOrSE', 'Section80CCD1B', 'Section80D', 'Section80DD', 'Section80DDB', 'Section80E', 'Section80EE',
                                         'Section80EEA', 'Section80EEB', 'Section80G', 'Section80GG', 'Section80GGA', 'Section80GGC', 'Section80U', 'Section80TTA', 'Section80TTB', 'AnyOthSec80CCH')},
                       'Section80CCDEmployer': nps, 'TotalChapVIADeductions': nps}
    head = {'GrossSalary': gross, 'Salary': gross, 'PerquisitesValue': 0, 'ProfitsInSalary': 0, 'NetSalary': gross, 'DeductionUs16': standard, 'DeductionUs16ia': standard,
            'IncomeFromSal': gross - standard, 'IncomeOthSrc': others, 'GrossTotIncome': income, 'GrossTotIncomeIncLTCG112A': income + gain,
            'UsrDeductUndChapVIA': chapter(), 'DeductUndChapVIA': chapter(), 'TotalIncome': total}
    if rows:
        head['OthersInc'] = {'OthersIncDtlsOthSrc': rows}
        if get('family_pension'):
            head['DeductionUs57iia'] = sum(r['OthSrcOthAmount'] for r in rows) - others
    if get('agri_income'):
        farm = _r(get('agri_income'))
        head['ExemptIncAgriOthUs10'] = {'ExemptIncAgriOthUs10Dtls': [{'Category': 'AGRI', 'SubCategory': '10(1)', 'OthAmount': farm}], 'ExemptIncAgriOthUs10Total': farm}

    # Tax. The tool works this out again; these are the app's figures.
    interest = {'IntrstPayUs234A': amt('interest_234a'), 'IntrstPayUs234B': amt('interest_234b'), 'IntrstPayUs234C': amt('interest_234c'), 'LateFilingFee234F': amt('fees')}
    due = amt('annual_tax') + sum(interest.values())
    tax = {'TotalTaxPayable': amt('normal_tax'), 'Rebate87A': amt('rebate'), 'TaxPayableOnRebate': amt('normal_tax') - amt('rebate'), 'EducationCess': amt('cess'), 'GrossTaxLiability': amt('annual_tax'),
           'Section89': 0, 'NetTaxLiability': amt('annual_tax'), 'TotalIntrstPay': sum(interest.values()), 'IntrstPay': interest, 'TotTaxPlusIntrstPay': due}
    balance = _r(Decimal(due - employer) / 10) * 10

    name = {k: v for k, v in (('FirstName', filer.first_name), ('MiddleName', filer.middle_name), ('SurNameOrOrgName', filer.last_name)) if v}
    full = ' '.join(name.values())
    itr = {
        'CreationInfo': {'SWVersionNo': '1.0', 'JSONCreationDate': today.isoformat(), 'IntermediaryCity': 'Delhi', 'Digest': '-'},
        'Form_ITR1': {'FormName': 'ITR-1', 'Description': 'Draft for the Income Tax Department offline utility', 'AssessmentYear': '2026', 'SchemaVer': 'Ver1.0', 'FormVer': 'Ver1.0'},
        'PersonalInfo': {'AssesseeName': name, 'PAN': filer.pan, 'DOB': filer.dob.isoformat()},
        'FilingStatus': {'ReturnFileSec': 11 if data.profile.return_kind == 'original' else 12, 'OptOutNewTaxRegime': 'N', 'AsseseeRepFlg': 'N', 'ItrFilingDueDate': '2026-07-31'},
        'ITR1_IncomeDeductions': head, 'ITR1_TaxComputation': tax,
        'TaxPaid': {'TaxesPaid': {'AdvanceTax': 0, 'TDS': employer, 'TCS': 0, 'SelfAssessmentTax': 0, 'TotalTaxesPaid': employer}, 'BalTaxPayable': max(0, balance)},
        'Refund': {'RefundDue': max(0, -balance), 'BankAccountDtls': {}},
        'Verification': {'Declaration': {'AssesseeVerName': full, 'AssesseeVerPAN': filer.pan}, 'Capacity': 'S'}}
    if employer:
        itr['TDSonSalaries'] = {'TDSonSalary': [{'EmployerOrDeductorOrCollectDetl': {'TAN': filer.employer_tan, 'EmployerOrDeductorOrCollecterName': filer.employer_name},
                                                 'IncChrgSal': gross - standard, 'TotalTDSSal': employer}], 'TotalTDSonSalaries': employer}
    if gain:
        itr['LTCG112A'] = {'TotSaleCnsdrn': sold, 'TotCstAcqisn': sold - gain, 'LongCap112A': gain}

    todo = [{'title': 'Your contact details and address', 'amount': None, 'where': 'Personal Information → Contact → Edit'},
            {'title': 'Nature of employment', 'amount': None, 'where': 'Personal Information, below Contact. Until you choose it, deductions show ₹0 and the section will not confirm'},
            {'title': 'Bank account for a refund', 'amount': None, 'where': 'Personal Information → Bank Details'},
            {'title': 'Father’s name and place', 'amount': None, 'where': 'the declaration page, at the end'}]
    for key, (title, where) in CREDITS.items():
        left = _r(get(key)) - (employer if key == 'tds' else 0)
        if left:
            todo.append({'title': title, 'amount': left, 'where': where})
    return {'filename': f'khudtaxbharo-itr1-{data.profile.period}-draft.json', 'file': {'ITR': {'ITR1': itr}}, 'todo': todo,
            'expect': {'total_income': total, 'tax': amt('annual_tax'), 'balance': _r(result['regimes']['new']['estimated_balance'])}}
