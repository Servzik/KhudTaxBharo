"""Check my return: what was filed, what the department computed, and what this app works out, side by side.

Reads only. A difference is explained by its cause (income, deduction, credit, tax paid), not by the tax lines that
follow from it. Nothing here changes the return, and a match is not proof that every income was reported.
"""
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

from pydantic import Field

from .compute import slab_tax
from .models import Model

ZERO = Decimal('0')
ROWS = [('salary', 'Salary after standard deduction'), ('house', 'House property'), ('business', 'Freelance or business profit'), ('capital_gains', 'Capital gains, with crypto'),
        ('other_sources', 'Interest, dividends and other income'), ('deductions', 'Deductions (80C, 80D, NPS…)'), ('total_income', 'Total income'), ('normal_tax', 'Tax at slab rates'),
        ('special_tax', 'Tax on gains, crypto and winnings'), ('rebate', 'Rebate (87A)'), ('surcharge', 'Surcharge'), ('cess', 'Health and education cess'), ('annual_tax', 'Tax with cess'),
        ('relief_89', 'Relief for salary arrears (89)'), ('foreign_credit', 'Foreign tax credit'), ('interest_234a', 'Interest for filing late (234A)'), ('interest_234b', 'Interest for short advance tax (234B)'),
        ('interest_234c', 'Interest for late instalments (234C)'), ('fees', 'Late filing fee'), ('payments', 'Tax already paid (TDS, advance tax…)'), ('balance', 'To pay (+) or refund (−)')]
LABEL = dict(ROWS)
INCOME = ('salary', 'house', 'business', 'capital_gains', 'other_sources')
INTEREST = ('interest_234a', 'interest_234b', 'interest_234c')
JUMP = {'salary': 'salary', 'house': 'property', 'business': 'freelance', 'capital_gains': 'sales', 'other_sources': 'interest', 'deductions': 'deductions', 'payments': 'payments',
        'foreign_credit': 'payments', 'relief_89': 'salary', 'fees': 'finish', 'interest_234a': 'finish', 'interest_234b': 'payments', 'interest_234c': 'payments'}
NAME = {'salary': 'salary', 'house': 'house income', 'business': 'business profit', 'capital_gains': 'capital gains', 'other_sources': 'interest, dividend and other income'}


class FiledReturn(Model):
    """What parsers/filed_return.py read. Totals only; never stored."""
    kind: Literal['itr', 'notice']
    form: str = Field(pattern=r'^ITR(-[1-7])?$')
    period: Literal['ay2026-27']
    year: str = '2026-27'
    old_regime: bool | None = None
    filed_on: date | None = None
    issued_on: date | None = None
    filed: dict[str, Decimal] = Field(max_length=30)
    computed: dict[str, Decimal] | None = Field(default=None, max_length=30)


def _inr(value):
    s, out = str(abs(int(Decimal(value).quantize(Decimal('1'))))), ''
    s, out = (s[:-3], ',' + s[-3:]) if len(s) > 3 else ('', s)
    while s:
        s, out = s[:-2], (',' if len(s) > 2 else '') + s[-2:] + out
    return '₹' + out


def _day(value):
    return date.fromisoformat(value).strftime('%d %B %Y').lstrip('0')


def app_figures(result, regime):
    """The app's figures under the department's headings: crypto sits in capital gains, winnings in other income."""
    t = {l['id']: Decimal(l['amount']) for l in result['regimes'][regime]['trace']}
    a = {k: Decimal(v) for k, v in result['input_totals'].items()}
    out = {k: t.get(k, ZERO) for k, _ in ROWS}
    out.update(house=max(ZERO, t['house_property']), business=max(ZERO, t['business']), capital_gains=max(ZERO, t['capital_gains']) + a.get('vda_profit', ZERO),
               other_sources=max(ZERO, t['other_sources']) + a.get('winnings', ZERO) + Decimal(result['regimes'][regime].get('flat_dividends', 0)))
    return out


def _regime(filed, pack, result):
    if filed.old_regime is not None:
        return 'old' if filed.old_regime else 'new'
    v, rules = filed.computed or filed.filed, pack['rules']
    tax = v.get('normal_tax', ZERO)
    incomes = {v['total_income'], max(ZERO, v['total_income'] - v.get('capital_gains', ZERO))}
    fits = lambda name: any(abs(slab_tax(i, rules[name]['value']) - tax) <= 2 for i in incomes)
    new, old = fits('new_slabs'), any(fits('old_slabs_' + age) for age in ('under60', 'senior', 'super_senior'))
    if new != old:
        return 'new' if new else 'old'
    gap = {r: abs(app_figures(result, r)['normal_tax'] - tax) for r in ('new', 'old')}
    return 'old' if gap['old'] < gap['new'] else 'new'


def _status(key, mine, theirs):
    gap = abs(mine - theirs)
    if gap <= 1:
        return 'match'
    if gap <= 10 and key in INTEREST + ('balance', 'cess', 'annual_tax', 'total_income'):
        return 'close'                        # rounding: the forms round at different points
    return 'differs'


def _finding(source, key, title, text):
    return {'from': source, 'key': key, 'title': title, 'text': text, 'jump': JUMP.get(key) if source == 'app' else None}


def _department(filed, computed):
    """What the department changed, by cause."""
    out = []
    diff = lambda k: computed.get(k, ZERO) - filed.get(k, ZERO)
    changed = lambda k: _status(k, computed.get(k, ZERO), filed.get(k, ZERO)) == 'differs'
    for key in INCOME:
        if changed(key):
            more = diff(key) > 0
            out.append(_finding('department', key, f'The department counted {_inr(diff(key))} {"more" if more else "less"} {NAME[key]}',
                                'Compare it with your AIS on the portal, entry by entry. If the AIS is wrong, mark it there as incorrect and ask for a rectification. If you missed something, it is yours to pay.' if more
                                else 'Check that this is right before you accept a lower figure.'))
    if changed('deductions'):
        out.append(_finding('department', 'deductions', f'Deductions of {_inr(diff("deductions"))} were {"not allowed" if diff("deductions") < 0 else "added"}',
                            'This happens when a return is filed late, when the new regime applies, or when the details behind a claim are missing.'))
    if changed('foreign_credit'):
        out.append(_finding('department', 'foreign_credit', f'Your foreign tax credit was cut by {_inr(diff("foreign_credit"))}' if diff('foreign_credit') < 0 else f'Your foreign tax credit went up by {_inr(diff("foreign_credit"))}',
                            'The usual cause is Form 67 not filed, or filed late. The credit also cannot be more than the Indian tax on that same income.'))
    if changed('relief_89'):
        out.append(_finding('department', 'relief_89', f'Relief for salary arrears changed by {_inr(diff("relief_89"))}', 'The usual cause is Form 10E not filed before the return. File it, then ask for a rectification.'))
    if changed('payments'):
        less = diff('payments') < 0
        out.append(_finding('department', 'payments', f'{_inr(diff("payments"))} of the tax you claimed was not accepted' if less else f'The department found {_inr(diff("payments"))} more tax paid than you claimed',
                            'Compare each entry with Form 26AS. If 26AS shows it, ask for a rectification on the portal. If it does not, ask whoever deducted the tax to correct their TDS return, or check your challan details.' if less
                            else 'This is in your favour.'))
    for key in ('fees',) + INTEREST:
        if changed(key):
            out.append(_finding('department', key, f'{LABEL[key]} changed by {_inr(diff(key))}: the late fee or interest is now {_inr(computed.get(key, ZERO))}',
                                'It depends on your filing date, the due date for your kind of return, and how much tax was unpaid.'))
    if not out and any(changed(k) for k in ('total_income', 'rebate', 'special_tax', 'normal_tax', 'surcharge', 'annual_tax')):
        gap = diff('rebate')
        out.append(_finding('department', 'rebate' if changed('rebate') else 'annual_tax', f'The rebate was changed by {_inr(gap)}' if changed('rebate') else f'The tax was changed by {_inr(diff("annual_tax"))}',
                            'Your income is the same, so the department applied a tax rule differently.' + (' ' + TWO_READINGS if gap < 0 else '')))
    return out


TWO_READINGS = 'The ₹12 lakh rebate limit is read in two ways when a return has gains, crypto or winnings: one leaves them out, the other counts them. This is not settled, so ask a CA before you accept or argue it.'


def _app(mine, theirs, risk, whose='return'):
    """Where the app's figures part from the filed (or computed) ones, by cause. ``whose`` names the other side."""
    out = []
    diff = lambda k: mine[k] - theirs.get(k, ZERO)
    changed = lambda k: _status(k, mine[k], theirs.get(k, ZERO)) == 'differs'
    for key in INCOME:
        if changed(key):
            more = diff(key) > 0
            out.append(_finding('app', key, f'The app has {_inr(diff(key))} {"more" if more else "less"} {NAME[key]}',
                                f'App {_inr(mine[key])}, {whose} {_inr(theirs.get(key, ZERO))}. ' + ('Something you entered here may be missing from the return, or be entered twice here.' if more else 'You may not have entered everything here yet.')))
    if changed('deductions'):
        out.append(_finding('app', 'deductions', f'Deductions differ by {_inr(diff("deductions"))}', f'App {_inr(mine["deductions"])}, {whose} {_inr(theirs.get("deductions", ZERO))}. Check what was claimed, and its limits.'))
    if not out and changed('total_income'):
        out.append(_finding('app', 'total_income', f'Total income differs by {_inr(diff("total_income"))}', 'Each kind of income matches, so the difference is in how losses were set off.'))
    if not out and changed('rebate'):
        both = risk and _status('annual_tax', Decimal(risk['annual_tax']), theirs.get('annual_tax', ZERO)) != 'differs'
        out.append(_finding('app', 'rebate', f'The rebate differs by {_inr(diff("rebate"))}', TWO_READINGS if both else 'The income matches, so check which regime was used and your age and residency in the app.'))
    elif not out and any(changed(k) for k in ('normal_tax', 'special_tax', 'surcharge', 'annual_tax')):
        out.append(_finding('app', 'annual_tax', f'The tax differs by {_inr(diff("annual_tax"))} on the same income', 'Check the split of capital gains (short or long term, listed or not), and your age and residency in the app.'))
    if changed('foreign_credit'):
        out.append(_finding('app', 'foreign_credit', f'Foreign tax credit differs by {_inr(diff("foreign_credit"))}',
                            f'App {_inr(mine["foreign_credit"])}, {whose} {_inr(theirs.get("foreign_credit", ZERO))}. The app limits the credit to the Indian tax on that same income, at your average rate.'))
    if changed('relief_89'):
        out.append(_finding('app', 'relief_89', f'Relief for salary arrears differs by {_inr(diff("relief_89"))}', 'Check the years and amounts of the arrears, and whether Form 10E was filed.'))
    if changed('payments'):
        out.append(_finding('app', 'payments', f'Tax already paid differs by {_inr(diff("payments"))}', f'App {_inr(mine["payments"])}, {whose} {_inr(theirs.get("payments", ZERO))}. Check TDS, advance tax and self-assessment tax against Form 26AS.'))
    if not out:                               # interest and fees move with everything above, so they are named only on their own
        for key in ('fees',) + INTEREST:
            if changed(key):
                out.append(_finding('app', key, f'{LABEL[key]} differs by {_inr(diff(key))}', 'Check the dates of your tax payments and the filing date.'))
    return out


def review(data, result, pack, filed, today, compare_app=True):
    if data.profile.period != filed.period:
        raise ValueError('This file is for AY 2026-27. Open your AY 2026-27 return here first.')
    theirs = filed.computed or filed.filed
    regime = _regime(filed, pack, result)
    mine = app_figures(result, regime) if compare_app else None
    rows = [{'key': k, 'label': label, 'filed': filed.filed.get(k, ZERO), 'computed': filed.computed.get(k, ZERO) if filed.computed else None, 'app': mine[k] if mine else None,
             'status': _status(k, mine[k], theirs.get(k, ZERO)) if mine else None} for k, label in ROWS]
    changes = _department(filed.filed, filed.computed) if filed.computed else []
    risk = result['regimes'][regime].get('rebate_risk')
    gaps = _app(mine, theirs, risk, 'department' if filed.computed else 'return') if mine else []
    backs_filer = bool(gaps and changes) and not _app(mine, filed.filed, risk)   # the app agrees with what was filed
    matched, compared = sum(r['status'] in ('match', 'close') for r in rows), len(rows) if mine else 0

    # The headline: the department first, then the app.
    nxt, balance = [], theirs.get('balance', ZERO)
    if filed.kind == 'notice':
        headline = 'The department accepted your return as filed' if not changes else f'The department changed {len(changes)} thing{"" if len(changes) == 1 else "s"} in your return'
        summary = f'It says you owe {_inr(balance)}.' if balance > 10 else f'It says a refund of {_inr(balance)} is due to you.' if balance < -10 else 'It says nothing more is due.'
        if balance > 10:
            by = filed.issued_on + timedelta(days=30) if filed.issued_on else None
            # Section 220(2): 1% for every month, or part of one, after the 30 days.
            months = max(0, (today.year - by.year) * 12 + today.month - by.month + (today.day > by.day)) if by else 0
            interest = balance * months / 100
            when = (f'The notice is dated {_day(filed.issued_on.isoformat())}, so pay by {_day(by.isoformat())}. After that, interest of 1% a month is added.' if by and today <= by
                    else f'The notice is dated {_day(filed.issued_on.isoformat())}, and the 30 days to pay ended on {_day(by.isoformat())}. Interest of 1% a month is being added, so it is about {_inr(balance + interest)} today. The portal shows the exact amount.' if by
                    else 'Pay within 30 days of getting the notice. After that, interest of 1% a month is added.')
            nxt.append(f'If you agree: pay {_inr(balance)} on the portal, under e-Pay Tax → Regular Assessment Tax (400). {when}')
            nxt.append(f'If you do not agree: say so on the portal {"now" if by and today > by else "within the same 30 days"}, under Pending Actions → Response to Outstanding Demand. Then ask the department to correct it (Services → Rectification). Interest can still be added to any part that turns out to be due.')
    else:
        headline = 'Your filed return matches the app' if mine and not gaps else f'{len(gaps)} difference{"" if len(gaps) == 1 else "s"} between your filed return and the app' if mine else 'Your filed return was read'
        summary = f'The return says {"you still owe " + _inr(balance) if balance > 10 else "a refund of " + _inr(balance) + " is due" if balance < -10 else "nothing more is due"}.'
    if mine and filed.kind == 'notice':
        summary += ' The app agrees with your return, not with the change.' if backs_filer else ' The app agrees.' if not gaps else f' The app differs on {len(gaps)} point{"" if len(gaps) == 1 else "s"}.'
    if backs_filer:
        gaps = []
        nxt.append('This app agrees with what you filed. If your AIS and Form 26AS support it too, ask for a rectification: portal → Services → Rectification. You do not need a revised return for this.')
    elif gaps and all(f['key'] in INCOME + ('payments',) and mine[f['key']] < theirs.get(f['key'], ZERO) for f in gaps):
        nxt.append(('The department’s figures have more in them' if filed.computed else 'Your return has more in it') + ' than this app. Add what is missing here, then open the file again.')
    elif gaps:
        net = lambda v: max(ZERO, v['annual_tax'] - v.get('relief_89', ZERO) - v.get('foreign_credit', ZERO))
        gap = net(mine) - net({**{k: ZERO for k in LABEL}, **theirs})
        rule = lambda k: pack['rules'][k]['value']
        nxt.append('First settle the differences listed here: correct the app if your return is right.')
        if abs(gap) > 10:
            nxt.append(f'If the app is right, your tax would be {_inr(gap)} {"higher" if gap > 0 else "lower"} than in the return.')
        if today <= date.fromisoformat(rule('revised_end')):
            fee = Decimal(rule('revised_fee_low' if theirs['total_income'] <= Decimal(rule('late_fee_low_income')) else 'revised_fee_high'))
            late = today > date.fromisoformat(rule('revised_fee_after'))
            nxt.append(f'You can correct a filed return with a revised return until {_day(rule("revised_end"))}. ' + (f'A fee of {_inr(fee)} applies.' if late else f'A fee of {_inr(fee)} applies after {_day(rule("revised_fee_after"))}.'))
        elif gap > 10:
            nxt.append('The time for a revised return is over. An updated return (ITR-U) can still add missed income, with extra tax.')
    return {'kind': filed.kind, 'form': filed.form, 'regime': regime, 'filed_on': filed.filed_on, 'headline': headline, 'summary': summary, 'matched': matched, 'compared': compared, 'rows': rows, 'findings': changes + gaps, 'next': nxt}
