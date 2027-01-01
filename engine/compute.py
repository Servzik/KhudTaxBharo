"""Deterministic, side-effect-free computation with explicit completion gates."""
from collections import defaultdict
from datetime import date
from itertools import product
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP

from .catalog import FIELDS, SIGNED
from .lots import add_months
from .models import ReturnData

D = Decimal
ZERO = D('0')


# Blockers the user cannot resolve by answering or correcting something: limits of
# this app or of the rules' review status. They still withhold a final figure.
CAUTIONS = ('A tax audit applies', 'Rules pack is UNVERIFIED', 'Rules have not been reviewed since', 'figures stay a draft until',
            'Mixed special-rate/dividend surcharge', '234C timing relief', 'Revised return requires', 'ITR-U figures follow section 140B',
            'Audit return schedules require', 'Tax-treaty (DTAA) rates are not applied', 'Separate verified computation required')


def rules_confirmed(pack):
    """Approved, or every rule is confirmed except those that wait for an official publication
    (for example the year's ITR forms), which the pack lists as ``waiting_rules``."""
    m = pack['manifest']
    if m['status'] == 'verified':
        return True
    open_rules = {k for k, v in pack['rules'].items() if v['status'] != 'verified'}
    return bool(m.get('waiting_for')) and bool(open_rules) and open_rules <= set(m.get('waiting_rules', []))


def split_blockers(blockers):
    cautions = [b for b in blockers if any(c in b for c in CAUTIONS)]
    return [b for b in blockers if b not in cautions], cautions


def rupees(value):
    """₹ with Indian grouping, for messages."""
    v = D(value).quantize(D('1'))
    sign, digits = ('-' if v < 0 else ''), str(abs(v))
    if len(digits) > 3:
        head, groups = digits[:-3], []
        while len(head) > 2:
            groups.insert(0, head[-2:]); head = head[:-2]
        digits = ','.join(([head] if head else []) + groups + [digits[-3:]])
    return f'{sign}₹{digits}'


def round_step(value, step):
    return (value / D(step)).quantize(D('1'), rounding=ROUND_HALF_UP) * D(step)


def months_inclusive(start, end):
    if end < start:
        return 0
    return (end.year - start.year) * 12 + end.month - start.month + 1


def slab_tax(income, slabs):
    bottom, tax = ZERO, ZERO
    for ceiling, rate in slabs:
        top = income if ceiling is None else min(income, D(ceiling))
        tax += max(ZERO, top - bottom) * D(rate)
        if ceiling is None or income <= D(ceiling):
            break
        bottom = D(ceiling)
    return tax


GAIN_KEYS = ('stcg_111a', 'stcg_other', 'foreign_stcg', 'foreign_ltcg', 'ltcg_other', 'ltcg_112a')
SPECIAL_GAINS = ('stcg_111a', 'foreign_ltcg', 'ltcg_other', 'ltcg_112a')
SET_OFF = {'slab': ('stcg_other', 'foreign_stcg'), '111A': ('stcg_111a',), '112': ('foreign_ltcg', 'ltcg_other'), '112A': ('ltcg_112a',)}
# The Act lets the person choose which income a loss reduces (sections 70, 71 and 74), and the return has a column
# for each. Among special-rate gains the dearest goes first; slab-rate income can come before, between or after them.
ORDERS = (('slab', '111A', '112', '112A'), ('111A', 'slab', '112', '112A'), ('111A', '112', 'slab', '112A'), ('111A', '112', '112A', 'slab'))


def capital_setoff(amounts, order=ORDERS[0]):
    """This year's capital losses: long-term only against long-term gains, short-term against either, in ``order``."""
    values = {k: max(ZERO, amounts[k]) for k in GAIN_KEYS}
    st_loss = -sum((min(ZERO, amounts[k]) for k in ('stcg_111a', 'stcg_other', 'foreign_stcg')), ZERO)
    lt_loss = -sum((min(ZERO, amounts[k]) for k in ('foreign_ltcg', 'ltcg_other', 'ltcg_112a')), ZERO)
    allocation = []
    for kind, loss, targets in [('LT', lt_loss, SET_OFF['112'] + SET_OFF['112A']), ('ST', st_loss, [k for g in order for k in SET_OFF[g]])]:
        for target in targets:
            used = min(loss, values[target])
            if used:
                values[target] -= used
                loss -= used
                allocation.append({'loss_kind': kind, 'target': target, 'amount': used})
        if kind == 'LT':
            lt_loss = loss
        else:
            st_loss = loss
    return values, {'short_term_unabsorbed': st_loss, 'long_term_unabsorbed': lt_loss, 'allocation': allocation}


def brought_forward_setoff(gains, bf_short, bf_long, order=ORDERS[0]):
    """Earlier years' capital losses (section 74), after every loss of this year has been set off."""
    values = dict(gains)
    used = []
    remaining = {'short': max(ZERO, bf_short), 'long': max(ZERO, bf_long)}
    for kind, targets in (('long', SET_OFF['112'] + SET_OFF['112A']), ('short', [k for g in order for k in SET_OFF[g]])):
        for target in targets:
            amount = min(remaining[kind], values[target])
            if amount:
                values[target] -= amount
                remaining[kind] -= amount
                used.append({'loss_kind': 'ST' if kind == 'short' else 'LT', 'target': target, 'amount': amount})
    return values, {'used': used, 'short_remaining': remaining['short'], 'long_remaining': remaining['long'],
                    'short_used': max(ZERO, bf_short) - remaining['short'], 'long_used': max(ZERO, bf_long) - remaining['long']}


def property_tax_112(options, portion, rate, indexed_rate):
    """Tax on land and buildings bought before 23 July 2024: each property at the lower of 12.5% and 20% with indexation.

    ``options`` are (gain, indexed gain) pairs. ``portion`` is what is left of the gains after losses and the unused
    basic exemption; what those took comes off the indexed gain too, rupee for rupee, where it saves most.
    """
    taken = sum((g for g, _ in options), ZERO) - portion
    choices = product((False, True), repeat=len(options)) if len(options) <= 10 else [[i * indexed_rate < g * rate for g, i in options]]
    best = None
    for choice in choices:
        indexed = sum((i for (_, i), use in zip(options, choice) if use), ZERO)
        plain = sum((g for (g, _), use in zip(options, choice) if not use), ZERO)
        off_indexed = min(taken, indexed)
        tax = (indexed - off_indexed) * indexed_rate + max(ZERO, plain - (taken - off_indexed)) * rate
        best = tax if best is None else min(best, tax)
    return best


def vehicles_income(data, n, a):
    """Section 44AE: deemed profit of each goods carriage, and the profit declared."""
    if not data.vehicles:
        return {'rows': [], 'deemed': ZERO, 'income': ZERO, 'lower': False}
    rows = []
    for v in data.vehicles:
        heavy = v.tons > n('ae_heavy_tons')
        amount = (n('ae_heavy_rate') * v.tons if heavy else n('ae_other_rate')) * v.months
        rows.append({'id': v.id, 'reg_no': v.reg_no, 'tons': v.tons, 'months': v.months, 'holding': v.holding, 'heavy': heavy, 'amount': amount})
    deemed = sum((x['amount'] for x in rows), ZERO)
    offered = a['vehicle_profit_offered']
    lower = bool(offered) and offered < deemed
    return {'rows': rows, 'deemed': deemed, 'income': offered if lower else max(deemed, offered), 'lower': lower}


def filing_is_mandatory(data, total_income, exemption):
    """Income above the basic exemption, or foreign holdings of an ordinarily resident person, make filing compulsory."""
    foreign = (data.profile.foreign_assets or data.foreign_assets) and data.profile.residency not in ('NR', 'RNOR')
    return total_income > exemption or bool(foreign)


def audit_check(p, a, answers, n, ae=None, above_exemption=lambda: True):
    """Section 44AB (audit) and 44AA (books): reasons, or None when a fact is still missing.
    44AE vehicles stay outside the turnover test (44AE(6)); only a lower declared profit brings an audit (44AB(c)).
    ``above_exemption`` says whether total income is above the basic exemption, which clauses (d) and (e) need."""
    reasons, missing = [], []
    ad_limit = n('ad_digital_limit') if a['business_cash_turnover'] <= a['business_turnover'] * n('ad_cash_limit') else n('ad_base_limit')
    presumptive_shop = a['business_turnover'] and p.business_44ad_confirmed and p.business_mode != 'actual' and a['business_turnover'] <= ad_limit
    trading = a['fno_turnover'] + a['intraday_turnover']
    turnover = trading + (ZERO if presumptive_shop else a['business_turnover'])
    if (a['fno_profit'] or a['intraday_profit']) and not trading:
        missing.append('turnover')
    cash = answers.get('cash_share')
    only_trading = not a['business_turnover']
    if turnover > n('audit_business_limit'):
        limit = n('audit_business_digital_limit') if (only_trading or cash == 'low') else n('audit_business_limit')
        if cash not in ('low', 'high') and not only_trading and turnover <= n('audit_business_digital_limit'):
            missing.append('cash')
        elif turnover > limit:
            reasons.append(f'business turnover {rupees(turnover)} is above {rupees(limit)} (section 44AB(a))')
    if p.business_mode == 'actual' and a['freelance_receipts'] > n('audit_profession_limit'):
        reasons.append(f'professional receipts {rupees(a["freelance_receipts"])} are above {rupees(n("audit_profession_limit"))} with actual accounts (section 44AB(b))')
    elif p.business_mode == 'actual' and a['freelance_receipts']:
        profit, half = a['freelance_receipts'] - a['freelance_expenses'], a['freelance_receipts'] * n('ada_profit_rate')
        if profit < half and answers.get('eligible') != 'no' and above_exemption():
            if p.eligible_profession_confirmed:
                reasons.append(f'your profession is one of the listed ones and you declared {rupees(profit)}, less than half of your receipts, with income above the basic exemption (sections 44ADA(4) and 44AB(d))')
            else:
                missing.append('profession')
    if ae and ae['lower']:
        reasons.append(f'you declared goods-vehicle profit {rupees(ae["income"])}, below the 44AE amount {rupees(ae["deemed"])} (section 44AB(c))')
    if answers.get('ad_optout') == 'yes' and above_exemption():
        reasons.append('you stopped using 44AD within 5 years of choosing it, and your income is above the basic exemption (sections 44AD(4) and 44AB(e))')
    business_income = max(ZERO, a['fno_profit']) + max(ZERO, a['intraday_profit']) + (a['freelance_receipts'] - a['freelance_expenses'] if p.business_mode == 'actual' else ZERO)
    books = bool((a['fno_profit'] or a['intraday_profit'] or p.business_mode == 'actual') and
                 (business_income > n('books_income_limit') or turnover + (a['freelance_receipts'] if p.business_mode == 'actual' else ZERO) > n('books_turnover_limit'))) or bool(ae and ae['lower']) or bool(p.business_mode == 'actual' and p.eligible_profession_confirmed and a['freelance_receipts'])   # 44AA(1): listed professions, at any income
    return {'required': True if reasons else None if missing else False, 'reasons': reasons, 'missing': missing, 'turnover': turnover, 'books': books}


def history_tax(year, income, regime, age):
    """Tax (after rebate, with cess; no surcharge) on income under an earlier year's rules."""
    if regime == 'new':
        slabs, rebate_limit, cap, marginal = year['new']['slabs'], D(year['new']['rebate_limit']), D(year['new']['rebate_cap']), year['new']['marginal']
    else:
        slabs, rebate_limit, cap, marginal = year['old'][age], D(year['old']['rebate_limit']), D(year['old']['rebate_cap']), False
    tax = slab_tax(income, slabs)
    if income <= rebate_limit:
        tax -= min(tax, cap)
    elif marginal:
        tax = min(tax, income - rebate_limit)
    return round_step(tax * (1 + D(year['cess'])), 1)


def arrears_relief_parts(data, pack):
    """Rule 21A: extra tax the arrears cause in their own years, per year, plus problems to fix."""
    history = pack['rules']['arrears_history']['value'] if 'arrears_history' in pack['rules'] else {}
    fy_now = int(pack['manifest']['income_start'][:4])
    years, problems, rows = [], [], {}
    for x in data.arrears:   # Rule 21A recomputes each earlier year once, with all of that year's arrears
        same = rows.get(x.fy0)
        if same and (same.income, same.regime, same.age) != (x.income, x.regime, x.age):
            problems.append(f'You entered arrears for FY {x.fy0}-{str(x.fy0 + 1)[2:]} more than once with different details. Give each row the same income, regime and age for that year, or combine them.')
        rows[x.fy0] = same.model_copy(update={'amount': same.amount + x.amount}) if same else x
    for x in rows.values():
        label = f'FY {x.fy0}-{str(x.fy0 + 1)[2:]}'
        if x.fy0 >= fy_now:
            problems.append(f'Salary arrears for {label} are not arrears of an earlier year; remove that row.')
            continue
        year = history.get(str(x.fy0))
        if not year or (x.regime == 'new' and 'new' not in year):
            problems.append(f'The tax rates for {label}' + (' (new regime)' if x.regime == 'new' else '') + ' are not in the rules, so arrears relief for that year cannot be worked out.')
            continue
        if x.income + x.amount > D('5000000'):
            problems.append(f'In {label} the income with arrears is above ₹50 lakh; the relief working here leaves out surcharge, so check it with Form 10E.')
        without, with_ = history_tax(year, x.income, x.regime, x.age), history_tax(year, x.income + x.amount, x.regime, x.age)
        years.append({'fy0': x.fy0, 'label': label, 'arrears': x.amount, 'income': x.income, 'regime': x.regime,
                      'tax_without': without, 'tax_with': with_, 'extra': with_ - without})
    return years, problems


def compute(data: ReturnData, pack: dict, today: date, relief: bool = True):
    from .period import election_form, info as period_info
    year = period_info(data.profile.period)
    p = data.profile
    rules = pack['rules']
    if pack['manifest']['id'] != p.period:
        raise ValueError('Period does not match the rules pack')
    r = lambda key: rules[key]['value']
    n = lambda key: D(r(key))
    from .guided import guide_blockers
    blockers, warnings = guide_blockers(data), []
    a = defaultdict(lambda: ZERO)
    confirmed, pending = [], []
    for e in data.entries:
        if e.category not in FIELDS:
            blockers.append('Unknown input category: ' + e.category)
            continue
        if e.amount < 0 and e.category not in SIGNED:
            blockers.append('A negative value is not permitted for ' + FIELDS[e.category][0])
            continue
        if not e.evidence.confirmed:
            pending.append(e.id)
            continue
        if e.role == 'observation':
            continue
        if e.currency != 'INR' and not (e.fx_source and e.fx_date and e.fx_rate and e.foreign_amount is not None):
            blockers.append('Foreign-currency input is missing exchange-rate evidence: ' + e.label)
            continue
        if e.currency != 'INR' and (e.foreign_amount * e.fx_rate).quantize(D('.01'), rounding=ROUND_HALF_UP) != e.amount:
            blockers.append('Converted INR amount does not reconcile: ' + e.label)
            continue
        if e.category in ('advance_tax', 'self_assessment') and e.date is None:
            blockers.append('Tax payment needs its payment date: ' + e.label)
            continue
        if e.date and e.category not in ('tds','tcs','self_assessment') and not (date.fromisoformat(pack['manifest']['income_start']) <= e.date <= date.fromisoformat(pack['manifest']['income_end'])):
            blockers.append('Dated income / payment is outside this income period: ' + e.label)
            continue
        if e.date and e.category == 'self_assessment' and e.date > p.filing_date:
            blockers.append('Self-assessment payment is after the calculation date: ' + e.label)
            continue
        a[e.category] += e.amount
        confirmed.append(e)
    if pending:
        blockers.append(f'{len(pending)} input(s) await confirmation and are excluded from these figures.')
    # Scope of total income (section 5): NR and RNOR are not taxed on foreign investment income.
    resident = p.residency != 'NR'
    outside_scope = {}
    if p.residency in ('NR', 'RNOR'):
        for k in ('foreign_dividends', 'foreign_stcg', 'foreign_ltcg', 'foreign_tax_withheld'):
            if a[k]:
                outside_scope[k] = a[k]
                a[k] = ZERO
    arrears_years, arrears_inner = [], None
    if data.arrears:
        arrears_total = sum((x.amount for x in data.arrears), ZERO)
        if arrears_total > a['salary']:
            blockers.append('Salary arrears entered are more than your salary for the year; arrears must already be inside the salary figure.')
        arrears_years, problems = arrears_relief_parts(data, pack)
        blockers.extend(problems)
        if relief and arrears_total <= a['salary']:
            inner = data.model_copy(deep=True)
            inner.arrears = []
            left, kept = arrears_total, []
            for e in inner.entries:
                if e.category == 'salary' and e.role == 'input' and e.evidence.confirmed and left > 0:
                    cut = min(left, e.amount); left -= cut
                    if e.amount - cut > 0:
                        kept.append(e.model_copy(update={'amount': e.amount - cut}))
                    continue
                kept.append(e)
            inner.entries = kept
            arrears_inner = compute(inner, pack, today, relief=False)
    from .sales import summarise
    sold = summarise(data.sales, pack, p.residency != 'NR') if data.sales else None
    if sold:
        for category, amount in sold['totals'].items():
            a[category] += amount
        blockers.extend(sold['issues'])
    if not p.residency_confirmed or p.residency == 'UNCONFIRMED':
        blockers.append('Confirm residency, including ROR/RNOR, for this income period.')
    if p.residency == 'NR':
        warnings.append('Non-resident rules are applied: only income earned or received in India is taxed; no section 87A rebate; the basic exemption is not used against share or property gains; no senior-citizen slabs, 80TTB or senior 80D limit; no 20%-with-indexation option on property bought before 23 July 2024; and no advance-tax exemption for seniors. Interest on NRE and FCNR deposits is exempt, so leave it out.')
        if any(a[k] for k in ('dividends', 'savings_interest', 'deposit_interest', 'other_interest', 'freelance_receipts')):
            blockers.append('Tax-treaty (DTAA) rates are not applied: this uses Indian rates. If a treaty with your country of residence gives a lower rate (often on dividends, interest or fees), claim it in the return with a Tax Residency Certificate and Form 10F, and check the figures with a CA.')
    # A non-resident's Indian dividends are taxed at one flat rate, outside the slabs (section 115A(1)(a); 207 of the 2025 Act).
    flat_dividends = a['dividends'] if p.residency == 'NR' and 'nr_dividend_rate' in rules else ZERO
    if p.residency == 'NR' and a['dividends'] and not flat_dividends:
        blockers.append('A non-resident’s Indian dividends are taxed at a flat 20%, plus cess (section 115A). These figures use the slab rates instead, so the tax on your dividends is not right here.')
    if p.residency == 'RNOR':
        warnings.append('Not-ordinarily-resident rules are applied: income earned abroad is left out unless it comes from a business controlled in India or a profession set up in India. Everything else follows the resident rules (87A rebate, senior slabs and limits). Schedule FA is not needed.')
    if outside_scope:
        warnings.append('Left out as foreign income not taxed in India for a ' + ('non-resident' if p.residency == 'NR' else 'not-ordinarily-resident person') + ': ' + ', '.join(f'{FIELDS[k][0].lower()} {rupees(v)}' for k, v in outside_scope.items()) + '. No foreign-tax credit is claimed.')
    if not p.income_complete:
        blockers.append('Confirm that all income and tax payments for the period have been entered.')
    if not p.reconciliation_complete:
        blockers.append('Finish reconciliation with AIS, 26AS and broker records.')
    ae = vehicles_income(data, n, a)
    any_business = p.business_mode != 'none' or a['fno_profit'] or a['intraday_profit'] or a['business_turnover'] or a['freelance_receipts'] or bool(data.vehicles)
    if data.vehicles and len(data.vehicles) > n('ae_max_vehicles'):
        blockers.append(f'44AE is only for owners of up to {int(n("ae_max_vehicles"))} goods vehicles at any time in the year, and {len(data.vehicles)} are entered. If more than {int(n("ae_max_vehicles"))} were ever owned together, the profit must come from books of account (ITR-3), usually with a CA. If some were sold before others were bought, check how to show them with a CA.')
    if a['vehicle_profit_offered'] and not data.vehicles:
        blockers.append('A goods-vehicle profit is entered but no vehicles. Add each vehicle in the Shop, business or goods vehicles question.')
    must_file = p.filing_required == 'yes'   # settled below, once the income is known
    if p.carry_forward_loss and not (a['bf_stcl'] or a['bf_ltcl']):
        blockers.append('Brought-forward loss vintage, due-date eligibility and schedules require review; no prior losses have been applied.')
    for c in p.complexities:
        blockers.append('Separate verified computation required: ' + c)
    if p.business_mode == 'none' and any(a[k] for k in ['freelance_receipts','freelance_expenses']):
        blockers.append('Business inputs exist; choose the business computation method in Profile.')
    if p.business_mode == 'actual' and not p.business_expenses_reviewed:
        blockers.append('Review expenses, depreciation, accounting method, turnover and disallowances for the business result.')
    if not resident and (p.business_mode == '44ada' and a['freelance_receipts'] or a['business_turnover']):
        blockers.append('The fixed-profit schemes (44AD and 44ADA) are only for residents of India. As a non-resident you must declare your actual profit, from books of account, so these figures are not final.')
    if p.business_mode == '44ada':
        if not p.eligible_profession_confirmed:
            blockers.append('44ADA requires a qualifying specified profession; foreign freelance receipts alone do not qualify.')
        if a['cash_receipts'] > a['freelance_receipts']:
            blockers.append('Cash receipts cannot exceed total professional receipts.')
        cap = n('ada_digital_limit') if a['cash_receipts'] <= a['freelance_receipts'] * n('ada_cash_limit') else n('ada_base_limit')
        if a['freelance_receipts'] > cap:
            blockers.append('Professional receipts exceed the selected 44ADA eligibility limit.')
        if a['freelance_expenses']:
            warnings.append('Actual expenses are not deducted again under 44ADA.')
    turnover, cash_turnover = a['business_turnover'], a['business_cash_turnover']
    if turnover or cash_turnover or a['business_profit_offered']:
        if not p.business_44ad_confirmed:
            blockers.append('Confirm the business is eligible for the 44AD presumptive scheme (not a profession, commission or brokerage, or a goods-carriage business).')
        if cash_turnover > turnover:
            blockers.append('The cash part of turnover cannot be more than the total turnover.')
        cap = n('ad_digital_limit') if cash_turnover <= turnover * n('ad_cash_limit') else n('ad_base_limit')
        if turnover > cap:
            blockers.append('Business turnover is above the 44AD limit (₹2 crore, or ₹3 crore when cash is 5% or less of receipts). Books of account, and usually a tax audit, are needed instead.')
    if a['employer_nps'] > a['salary'] or a['nps_salary'] > a['salary']:
        blockers.append('Employer NPS and its salary base must be included within gross salary.')
    if a['hra_received'] or a['rent_paid']:
        if not p.hra_same_period_confirmed:
            blockers.append('HRA, salary and rent must cover the same stable employment/rental period. Split changing periods externally.')
        if not p.landlord_relationship:
            blockers.append('Record the landlord relationship for the HRA claim.')
        if a['hra_salary'] > a['salary'] or a['hra_received'] > a['salary']:
            blockers.append('HRA components cannot exceed gross salary.')
    if a['municipal_tax'] > a['rent_annual_value']:
        blockers.append('Municipal tax exceeds annual value; house-property computation needs review.')
    if a['80d_parents'] or a['80g'] or a['80e']:
        warnings.append('80D parents, 80G and 80E inputs must be final eligible amounts with payment, category and timing conditions checked.')
    foreign = (p.foreign_assets or data.foreign_assets or a['foreign_stcg'] or a['foreign_ltcg'] or a['foreign_dividends']) and p.residency not in ('NR', 'RNOR')   # Schedule FA is for ROR only
    if foreign:
        if not data.foreign_assets and not (data.guide.started and (data.guide.answers.get('holdings_2025') == 'no' or data.guide.answers.get('assets_reviewed') == 'broker')):
            blockers.append('List your foreign holdings for Schedule FA (the US account and each share), or say you will copy your broker’s Schedule FA sheet into the portal.')
        if not p.foreign_tax_reviewed:
            blockers.append('US tax was taken from your foreign dividends: say whether you will claim it back with Form 67 (we show what it is worth).')
        for asset in data.foreign_assets:
            if not asset.evidence.confirmed or not asset.fx_evidence:
                blockers.append('Foreign asset needs confirmation and value-conversion evidence: ' + asset.name)
            if asset.calendar_year != int(r('fa_calendar_year')):
                blockers.append('Foreign asset calendar year differs from the selected Schedule FA year: ' + asset.name)
        warnings.append('Schedule FA uses a calendar-year reporting window; taxable income uses the April–March period.')
    if pack['manifest']['status'] != 'verified':
        if rules_confirmed(pack):
            m = pack['manifest']
            blockers.append(f'{m["verified_rule_count"]} of {len(rules)} tax rules for {year["fy_label"]} are confirmed in the Income-tax Act, 2025. Your figures stay a draft until {m["waiting_for"]}.')
        else:
            blockers.append('Rules pack is UNVERIFIED: source review exists, but approval and independent golden-case checks are incomplete.')

    bf_allowed = data.guide.answers.get('bf_on_time') != 'no'
    if not bf_allowed and (a['bf_stcl'] or a['bf_ltcl']):
        warnings.append('Brought-forward losses are not applied: a loss from a return filed after its due date cannot be carried forward (section 80).')
    if a['bf_stcl'] or a['bf_ltcl']:
        if data.guide.answers.get('bf_on_time') not in ('yes', 'no'):
            blockers.append('Brought-forward losses count only if each loss year’s return was filed by its due date. Confirm this in the losses question.')
        warnings.append('Earlier years’ capital losses are set off against this year’s gains first (Schedule BFLA). Any balance carries forward; keep the year-wise amounts from your last Schedule CFL, because each loss expires after 8 years.')
    business = p.business_mode != 'none' or a['fno_profit'] != 0 or a['intraday_profit'] != 0 or a['business_turnover'] != 0 or bool(data.vehicles)
    due_key = 'business_due' if business else 'nonbusiness_due'   # until the audit question is settled below
    due = date.fromisoformat(r(due_key))
    upd_rate = ZERO
    warnings.append('Due dates are statutory dates. Check a current CBDT extension notification before filing.')
    if today >= date(today.year, 2, 1) and date.fromisoformat(pack['manifest']['last_source_review']) < date(today.year, 2, 1):
        blockers.append('Rules have not been reviewed since 1 February this year.')

    def work_out(regime, capital_order=ORDERS[0], business_order=ORDERS[0], house_order=ORDERS[0]):
        """One regime's whole calculation, with each kind of loss set off in the given order."""
        blockers, warnings, trace = [], [], []
        def line(key, label, amount, inputs, rule_ids, formula):
            refs = [{'id': rid, **rules[rid]} for rid in rule_ids]
            trace.append({'id':key,'label':label,'amount':amount,'inputs':inputs,'rules':refs,'formula':formula})
            return amount
        standard = min(a['salary'], n('standard_'+regime))
        hra_rate = n('hra_metro_rate') if p.hra_city in r('hra_metros') else n('hra_other_rate')
        hra = min(a['hra_received'], max(ZERO,a['rent_paid'] - a['hra_salary'] * n('hra_rent_salary')), a['hra_salary'] * hra_rate) if regime=='old' else ZERO
        sal = line('salary','Income from salary', max(ZERO, a['salary']-standard-hra-(a['professional_tax'] if regime=='old' else ZERO)),
                   {'gross':a['salary'],'standard_deduction':standard,'HRA_exemption':hra,'professional_tax':a['professional_tax'] if regime=='old' else ZERO},
                   ['standard_'+regime,'hra_metro_rate','hra_other_rate','hra_rent_salary'], 'max(0, gross − standard deduction − allowed HRA − professional tax)')
        if p.business_mode=='44ada':
            profession=max(a['freelance_receipts']*n('ada_profit_rate'),a['presumptive_profit'])
        elif p.business_mode=='actual':
            profession=a['freelance_receipts']-a['freelance_expenses']
        else:
            profession=ZERO
        ad_minimum=(turnover-cash_turnover)*n('ad_digital_rate')+cash_turnover*n('ad_cash_rate') if turnover else ZERO
        shop=max(ad_minimum,a['business_profit_offered']) if turnover else ZERO
        # Losses: non-speculative (actual-method loss, F&O) set off against other business income, then
        # speculative profit (s.70); speculative (intraday) loss only against speculative profit (s.73).
        intraday_costs=a['trading_expenses'] if a['intraday_profit'] and not a['fno_profit'] and not a['fno_turnover'] else ZERO   # costs follow the business they belong to
        nonspec=profession+shop+ae['income']+a['fno_profit']-(a['trading_expenses']-intraday_costs)
        spec=a['intraday_profit']-intraday_costs
        if nonspec<0 and spec>0:
            used=min(-nonspec,spec); nonspec+=used; spec-=used
        business_loss=-min(ZERO,nonspec); speculative_loss=-min(ZERO,spec)
        nonspec=max(ZERO,nonspec); spec=max(ZERO,spec)
        # s.72 / s.73: earlier years' losses, after this year's own set-off, only against business income
        bf_ok=data.guide.answers.get('bf_on_time')!='no'
        bf_b=a['bf_business_loss'] if bf_ok else ZERO; bf_s=a['bf_speculative_loss'] if bf_ok else ZERO
        bf_b_used=min(bf_b,nonspec+spec); take=min(bf_b_used,nonspec); nonspec-=take; spec-=bf_b_used-take
        bf_s_used=min(bf_s,spec); spec-=bf_s_used
        biz=nonspec+spec
        biz=line('business','Business / professional income',biz,{'gross_receipts':a['freelance_receipts'],'expenses':a['freelance_expenses'],'44AD_turnover':turnover,'44AD_cash':cash_turnover,'44AD_income':shop,'44AE_vehicles':len(ae['rows']),'44AE_deemed':ae['deemed'],'44AE_income':ae['income'],'F&O':a['fno_profit'],'trading_expenses':a['trading_expenses'],'intraday':a['intraday_profit'],'method':p.business_mode,'business_loss':business_loss,'speculative_loss':speculative_loss,'bf_business_used':bf_b_used,'bf_speculative_used':bf_s_used,'bf_business_left':bf_b-bf_b_used,'bf_speculative_left':bf_s-bf_s_used},['ada_profit_rate','ada_base_limit','ada_digital_limit','ad_digital_rate','ad_cash_rate']+(['ae_heavy_rate','ae_other_rate','ae_heavy_tons'] if ae['rows'] else []),'44ADA: higher of 50% or offered profit; 44AD: 6% of digital + 8% of cash turnover, or more; 44AE: ₹1,000 per ton a month (above 12 tons) or ₹7,500 a month per vehicle, or the profit declared; actual: receipts − reviewed expenses; F&O and intraday results with loss set-off inside the business head')
        nav=max(ZERO,a['rent_annual_value']-a['municipal_tax'])
        hp=nav*(D('1')-n('hp_standard_rate'))-a['let_interest']
        if regime=='old':
            hp-=min(a['self_interest'],n('hp_self_cap') if p.self_loan_eligible else n('hp_self_lower_cap'))
        hp_for_total=max(hp, -n('hp_setoff_cap')) if regime=='old' else max(ZERO,hp)
        line('house_property','House-property income before inter-head cap',hp,{'gross_annual_value':a['rent_annual_value'],'municipal_tax':a['municipal_tax'],'let_interest':a['let_interest'],'self_interest':a['self_interest']},['hp_standard_rate','hp_self_cap','hp_self_lower_cap','hp_setoff_cap'],'(annual value − paid municipal taxes) × (1 − standard deduction rate) − allowed interest')
        fam_deduct=min(a['family_pension']/n('family_fraction'),n('family_'+regime+'_limit'))
        other=sum((a[k] for k in ['savings_interest','deposit_interest','other_interest','dividends','foreign_dividends','family_pension','other_income']),ZERO)-fam_deduct-flat_dividends
        line('other_sources','Income from other sources',other,{k:a[k] for k in ['savings_interest','deposit_interest','other_interest','dividends','foreign_dividends','family_pension','other_income']},['family_fraction','family_'+regime+'_limit'],'Sum of ordinary other-source income less family-pension deduction')
        # This year's losses first: within capital gains (s.70), then across heads (s.71). Earlier years' losses come after
        # (s.71B, 72, 74). A business loss never reduces salary; crypto and winnings take no loss at all.
        made,capital_losses=capital_setoff(a,capital_order)
        left={'salary':sal,'business':biz,'other':max(ZERO,other),'house':max(ZERO,hp_for_total),**made}
        def absorb(loss,slab_keys,order):
            for group in order:
                for key in (slab_keys+SET_OFF['slab'] if group=='slab' else SET_OFF[group]):
                    used=min(loss,left[key]); left[key]-=used; loss-=used
            return loss
        business_loss_cf=absorb(business_loss,('other','house') if not a['bf_house_loss'] else ('other',),business_order)
        business_loss_cf=absorb(business_loss_cf,('house',),ORDERS[0])
        inter_head=business_loss-business_loss_cf
        hp_not_absorbed=absorb(max(ZERO,-hp_for_total),('salary','business','other'),house_order)
        taken={k:made[k]-left[k] for k in GAIN_KEYS}
        bf_house_used=min(a['bf_house_loss'],left['house']); left['house']-=bf_house_used; hp_for_total-=bf_house_used
        gains,brought=brought_forward_setoff({k:left[k] for k in GAIN_KEYS},a['bf_stcl'] if bf_allowed else ZERO,a['bf_ltcl'] if bf_allowed else ZERO,capital_order)
        capital_losses['brought_forward']=brought
        capital_losses['carry_forward_short']=capital_losses['short_term_unabsorbed']+brought['short_remaining']
        capital_losses['carry_forward_long']=capital_losses['long_term_unabsorbed']+brought['long_remaining']
        line('hp_allowed','House property included in gross total',hp_for_total,{'property_result':hp,'loss_brought_forward_used':bf_house_used},['hp_setoff_cap'],'Old: inter-head loss capped. New: no inter-head loss set-off; no self-occupied interest.')
        shown={k:gains[k]+taken[k] for k in GAIN_KEYS}   # before other heads' losses, which have their own lines
        cap_total=sum(shown.values(),ZERO)
        line('capital_gains','Capital gains after set-off of losses',cap_total,{'categories':shown,'other_losses_used':taken,'losses':capital_losses},['stcg_111a_rate','ltcg_rate','ltcg_112a_exemption'],'Capital gains before annual 112A tax exemption')
        special_extra=a['vda_profit']+a['winnings']+flat_dividends
        line('business_losses','Business losses set off and carried forward',inter_head,{'set_off_against_other_heads':inter_head,'business_loss_carried_forward':business_loss_cf+bf_b-bf_b_used,'speculative_loss_carried_forward':speculative_loss+bf_s-bf_s_used,'this_year_business_loss':business_loss_cf,'this_year_speculative_loss':speculative_loss},['business_loss_years','speculative_loss_years'],'Business loss after the business head reduces non-salary income; the rest, and any intraday loss, carries forward')
        ordinary=left['salary']+left['business']+left['other']+min(ZERO,other)+left['house']+gains['stcg_other']+gains['foreign_stcg']
        ordinary=max(ZERO,ordinary)
        nps_rate=n('nps_new_rate') if regime=='new' else n('nps_old_gov_rate') if p.employer_government else n('nps_old_private_rate')
        deduction=min(a['employer_nps'],a['nps_salary']*nps_rate)
        deduction_components={'employer_nps':deduction}
        if regime=='old':
            deduction_components.update({
                '80C':min(a['80c'],n('80c_limit')),'80CCD(1B)':min(a['80ccd1b'],n('80ccd1b_limit')),
                '80D_self':min(a['80d_self'],n('80d_self_under60') if (p.age=='under60' or not resident) and data.guide.answers.get('senior_family')!='yes' else n('80d_self_senior')),
                '80D_parents':min(a['80d_parents'],n('80d_parents_max')),'80E':a['80e'],'80G_reviewed':a['80g'],
                '80TTA/TTB':min(a['savings_interest'],n('80tta_limit')) if p.age=='under60' or not resident else min(a['savings_interest']+a['deposit_interest'],n('80ttb_limit'))})
            deduction=sum(deduction_components.values(),ZERO)
        deduction=min(ordinary,deduction)
        line('deductions','Chapter VI-A deductions',deduction,deduction_components,['80c_limit','80ccd1b_limit','nps_new_rate','nps_old_private_rate','80d_self_under60','80d_self_senior','80d_parents_max','80tta_limit','80ttb_limit'],'Allowed deductions capped to eligible ordinary income; no deduction against special-rate gains')
        ordinary-=deduction
        specials={k:gains[k] for k in SPECIAL_GAINS}
        total_raw=ordinary+sum(specials.values(),ZERO)+special_extra
        total=round_step(total_raw.quantize(D('1'),rounding=ROUND_DOWN),n('round_income'))
        ordinary=max(ZERO,ordinary+(total-total_raw))
        line('total_income','Total taxable income',total,{'ordinary_income':ordinary,'special_capital_gains':specials,'VDA_and_winnings':special_extra,'before_rounding':total_raw},['round_income'],'Ignore paise, then round total income to nearest ten')
        slab_age=p.age if resident else 'under60'   # higher senior exemptions are for residents only
        slabs=r('new_slabs') if regime=='new' else r('old_slabs_'+slab_age)
        # ITR Part B-TTI / Schedule SI carry whole-rupee tax fields. Keep
        # Decimal working, but round those fields before cess and net balance.
        agri=a['agri_income']; exemption=D(slabs[0][0])
        integrate=agri>n('agri_threshold') and ordinary>exemption
        def tax_at(income):
            """Slab tax on this much income, with agricultural income setting the rate."""
            return slab_tax(income+agri,slabs)-slab_tax(agri+exemption,slabs) if agri>n('agri_threshold') and income>exemption else slab_tax(income,slabs)
        normal_tax=round_step(tax_at(ordinary),1)
        line('normal_tax','Tax at slab rates',normal_tax,{'ordinary_taxable_income':ordinary,'agricultural_income':agri,'partial_integration':integrate},['new_slabs' if regime=='new' else 'old_slabs_'+slab_age,'agri_threshold'],'Sum of each slab width × its rate; with agricultural income above ₹5,000: tax on (income + agricultural income) − tax on (agricultural income + basic exemption)')
        unused=max(ZERO,D(slabs[0][0])-ordinary) if resident else ZERO   # 111A / 112 / 112A provisos: residents only
        adjusted={}
        for k in ('stcg_111a','foreign_ltcg','ltcg_other','ltcg_112a'):
            used=min(unused,specials[k]); unused-=used; adjusted[k]=specials[k]-used
        # Land / building bought before 23 July 2024: tax is the lower of 12.5% and 20% with indexation.
        # Losses and the unused basic exemption are taken from other 112 gains first.
        indexation_relief=portal_extra=ZERO
        if resident and sold and sold['indexation']:   # the 20%-with-indexation option is for residents
            options=sold['indexation']; ltcg,indexed_rate=n('ltcg_rate'),n('indexed_ltcg_rate')
            portion=min(sum((g for g,_ in options),ZERO),adjusted['ltcg_other'])
            indexation_relief=portion*ltcg-property_tax_112(options,portion,ltcg,indexed_rate)
            # Schedule CG fixes the tax to ignore for each property before losses and the unused exemption.
            ignored=sum((max(ZERO,g*ltcg-i*indexed_rate) for g,i in options),ZERO)
            portal_extra=max(ZERO,indexation_relief-ignored)
        special_taxes={'111A':adjusted['stcg_111a']*n('stcg_111a_rate'),'112':(adjusted['foreign_ltcg']+adjusted['ltcg_other'])*n('ltcg_rate')-indexation_relief,'112A':max(ZERO,adjusted['ltcg_112a']-n('ltcg_112a_exemption'))*n('ltcg_rate'),'VDA':a['vda_profit']*n('vda_rate'),'winnings':a['winnings']*n('winnings_rate')}
        if flat_dividends: special_taxes['115A']=flat_dividends*n('nr_dividend_rate')
        special_taxes={key:round_step(value,1) for key,value in special_taxes.items()}
        special_tax=sum(special_taxes.values(),ZERO)
        line('special_tax','Tax on special-rate income',special_tax,{'after_basic_exemption':adjusted,'tax_by_category':special_taxes,'indexation_relief':indexation_relief},['stcg_111a_rate','ltcg_rate','ltcg_112a_exemption','vda_rate','winnings_rate'],'Use unabsorbed resident basic exemption on gains; apply 112A annual exemption once; tax VDA/winnings separately')
        rebate=strict_rebate=ZERO
        if not resident:
            pass   # section 87A: resident individuals only
        elif regime=='old':
            if total<=n('rebate_old_threshold'):
                rebate=strict_rebate=min(normal_tax+special_tax-special_taxes['112A'],n('rebate_old_cap'))
        else:
            # The 12 lakh limit: the department's calculator tests slab income only, and ITR-1 rule 191 / ITR-4 rule 227
            # say "excluding LTCG". The Act, ITR-2 rule 484 and ITR-3 rule 988 say "total income". The department's
            # figure is used; the stricter one is kept as a risk (rebate_risk).
            limit=n('rebate_new_threshold')
            rebate=min(normal_tax,n('rebate_new_cap') if ordinary<=limit else max(ZERO,normal_tax-(ordinary-limit)))
            strict_rebate=min(normal_tax,n('rebate_new_cap') if total<=limit else max(ZERO,normal_tax+special_tax-(total-limit)))
        line('rebate','Rebate / rebate marginal relief',rebate,{'normal_tax':normal_tax,'special_tax':special_tax,'total_income':total,'slab_income':ordinary,'rebate_if_total_income_counts':strict_rebate},['rebate_'+regime+'_threshold','rebate_'+regime+'_cap'],'New rebate cannot exceed slab tax; its limit is tested on slab income, as the department’s calculator does, and above it relief is limited by the income over the limit. Old regime: limit tested on total income; 112A tax excluded.')
        tiers=r('surcharge_'+regime)
        rate, threshold=ZERO,None
        dividends=min(ordinary,a['dividends']+a['foreign_dividends']-flat_dividends)
        without_gains=total-sum(specials.values(),ZERO)-dividends-flat_dividends
        for t,s in tiers:
            # The tiers above 15% are measured without dividends and 111A / 112 / 112A gains (Finance Act, First Schedule).
            if (total if D(s)<=n('surcharge_special_cap') else without_gains)>D(t): rate,threshold=D(s),D(t)
        dividend_tax=max(ZERO,tax_at(ordinary)-tax_at(ordinary-dividends))
        capped=special_taxes['111A']+special_taxes['112']+special_taxes['112A']+special_taxes.get('115A',ZERO)+dividend_tax
        mixed=special_tax or a['dividends'] or a['foreign_dividends']
        if threshold is not None and mixed:
            msg='Mixed special-rate/dividend surcharge marginal relief needs review; the displayed surcharge is before marginal relief.'
            if msg not in blockers: blockers.append(msg)
        def after_rebate(amount):
            """Tax after a rebate, with its surcharge and cess: (base, surcharge, marginal relief, cess)."""
            base=max(ZERO,normal_tax+special_tax-amount)
            surcharge=max(ZERO,base-capped)*rate+capped*min(rate,n('surcharge_special_cap'))
            marginal=ZERO
            if threshold is not None and not mixed:
                previous_rate=ZERO
                for t,s in tiers:
                    if threshold>D(t): previous_rate=D(s)
                ceiling=tax_at(threshold)*(D('1')+previous_rate)+(total-threshold)
                marginal=min(surcharge,max(ZERO,base+surcharge-ceiling))
                surcharge-=marginal
            surcharge=round_step(surcharge,1)
            return base,surcharge,marginal,round_step((base+surcharge)*n('cess'),1)
        base,surcharge,marginal,cess=after_rebate(rebate)
        line('surcharge','Surcharge after marginal relief',surcharge,{'base_tax':base,'rate':rate,'capped_tax':capped,'marginal_relief':marginal},['surcharge_'+regime,'surcharge_special_cap'],'Apply tier and special-income cap; ordinary-income marginal relief caps tax+surcharge to threshold tax plus excess income')
        line('cess','Health and education cess',cess,{'income_tax_after_rebate':base,'surcharge':surcharge},['cess'],'Round (income tax after rebate + surcharge) × 4% to whole rupees for the ITR cess field')
        liability=base+surcharge+cess
        portal_extra=round_step(portal_extra,1)
        portal_tax=liability+round_step(portal_extra*(1+min(rate,n('surcharge_special_cap')))*(1+n('cess')),1) if portal_extra else None
        rebate_risk=None
        if strict_rebate<rebate:
            strict_base,strict_surcharge,_,strict_cess=after_rebate(strict_rebate)
            strict_tax=strict_base+strict_surcharge+strict_cess
            rebate_risk={'annual_tax':strict_tax,'more':strict_tax-liability}
        line('annual_tax','Annual tax before foreign-tax credit',liability,{'base_tax':base,'surcharge':surcharge,'cess':cess},['cess'],'Tax + surcharge + cess, before payment credits and interest')
        ftc=ZERO
        for claim in data.foreign_taxes:
            if claim.evidence.confirmed and claim.form67_ready and not claim.disputed:
                ftc+=min(claim.foreign_tax_inr,claim.treaty_cap_inr,getattr(claim,'indian_tax_'+regime))
            else:
                msg='Foreign tax claim is unconfirmed, disputed or missing Form 67 evidence: '+claim.income_source
                if msg not in blockers: blockers.append(msg)
        guided_claim=ZERO
        if not data.foreign_taxes and data.guide.overseas_withholding and data.guide.answers.get('form67')=='yes':
            guided_claim=data.guide.overseas_withholding
            ftc+=guided_claim
        foreign_income=a['foreign_dividends']+gains['foreign_stcg']+gains['foreign_ltcg']
        average_rate=liability/total if total>0 else ZERO
        indian_tax_on_foreign=(foreign_income*average_rate).quantize(D('1'),rounding=ROUND_HALF_UP)
        if guided_claim:   # Rule 128(5): the limit is worked out separately for each source, and this tax was taken from dividends
            indian_tax_on_foreign=(a['foreign_dividends']*average_rate).quantize(D('1'),rounding=ROUND_HALF_UP)
        ftc=round_step(min(liability,ftc,indian_tax_on_foreign),1)
        relief89=computed89=ZERO
        if arrears_inner is not None:
            earlier=sum((y['extra'] for y in arrears_years),ZERO)
            computed89=max(ZERO,(liability-D(arrears_inner['regimes'][regime]['annual_tax']))-earlier)
            if data.guide.answers.get('form10e')=='yes':
                relief89=min(computed89,max(ZERO,liability-ftc))
        line('foreign_credit','Foreign-tax credit (reviewed allocation)',ftc,{'claims':[c.model_dump(mode='json') for c in data.foreign_taxes],'overseas_tax_entered':guided_claim,'foreign_income':a['foreign_dividends'] if guided_claim else foreign_income,'average_indian_rate':average_rate,'indian_tax_on_foreign_income':indian_tax_on_foreign},[], 'Rule 128: lower of foreign tax and the Indian tax on that income (foreign income × average Indian rate = tax ÷ total income); capped to Indian liability')
        line('relief_89','Relief for salary arrears (section 89)',relief89,{'computed':computed89,'tax_this_year_with_arrears':liability,'tax_this_year_without_arrears':arrears_inner['regimes'][regime]['annual_tax'] if arrears_inner else None,'earlier_years':arrears_years,'form10e':data.guide.answers.get('form10e')},['arrears_history'] if arrears_years else [],'Rule 21A: (extra tax the arrears cause this year) − (extra tax they would have caused in their own years); only with Form 10E')
        credit=a['tds']+a['tcs']+a['advance_tax']+a['self_assessment']
        line('payments','Indian tax credits / payments',credit,{k:a[k] for k in ['tds','tcs','advance_tax','self_assessment']},[],'Confirmed payment inputs counted once; reconciliation observations excluded')
        assessed=max(ZERO,liability-ftc-relief89-a['tds']-a['tcs'])
        advance_exempt=p.age!='under60' and not business and resident   # section 207(2): resident seniors
        advance_needed=assessed>=n('advance_threshold') and not advance_exempt
        i_a=i_b=i_c=ZERO
        floorbase=lambda x: (max(ZERO,x)/n('interest_round_base')).quantize(D('1'),rounding=ROUND_DOWN)*n('interest_round_base')
        start_year=int(pack['manifest']['income_start'][:4])
        instalments=[]
        presumptive=(p.business_mode=='44ada' or (turnover and p.business_mode!='actual')) and not a['fno_profit'] and not a['intraday_profit'] and not data.vehicles   # s.211: one instalment only for 44AD / 44ADA
        schedule=r('advance_schedule')[-1:] if presumptive else r('advance_schedule')
        for md,fraction,tolerance,months in schedule:
            day=date.fromisoformat(f'{start_year+1 if md.startswith("03") else start_year}-{md}')
            paid=sum((e.amount for e in confirmed if e.category=='advance_tax' and e.date<=day),ZERO)
            target=assessed*D(fraction) if advance_needed else ZERO
            short=max(ZERO,target-paid)
            interest=floorbase(short)*n('interest_rate')*D(months) if advance_needed and paid<assessed*D(tolerance) else ZERO
            if day<=p.filing_date: i_c+=interest
            instalments.append({'due':day.isoformat(),'cumulative_fraction':fraction,'target':target,'paid':paid,'shortfall':short,'interest':interest})
        uneven=cap_total or a['dividends'] or a['foreign_dividends'] or a['winnings']
        counts=regime=='new' or (p.old_election_confirmed and bool(p.old_election_reference))
        if uneven and advance_needed and not p.advance_income_even and counts:
            msg='234C timing relief for irregular gains/dividends needs a dated income allocation. Interest shown is an upper-bound estimate.'
            if msg not in blockers: blockers.append(msg)
        late_fee=ZERO
        if (p.return_kind in ('original','belated') or (p.return_kind=='updated' and data.updated.earlier_return!='yes')) and p.filing_date>due and must_file:
            late_fee=n('late_fee_low') if total<=n('late_fee_low_income') else n('late_fee_high')
        revised_fee=ZERO
        if p.return_kind=='revised' and p.filing_date>date.fromisoformat(r('revised_fee_after')):
            revised_fee=n('revised_fee_low') if total<=n('late_fee_low_income') else n('revised_fee_high')
        # Tax paid before filing (140A) clears the fee and interest run up so far, then tax. 234B then runs only on what is
        # left (234B(2)), and 234A leaves out tax paid by the due date (CBDT Circular 2/2015).
        ay_start=date.fromisoformat(r('assessment_start'))
        charge_b=advance_needed and a['advance_tax']<assessed*n('advance_paid_tolerance')
        owed,settled,owed_at_due=assessed-a['advance_tax'],ZERO,None
        challans=sorted((e.date,e.amount) for e in confirmed if e.category=='self_assessment')
        late_interest=lambda day: floorbase(owed_at_due)*n('interest_rate')*D(months_inclusive(date.fromordinal(due.toordinal()+1),day))
        for k in range(max(1,months_inclusive(ay_start,p.filing_date))):
            if charge_b and p.filing_date>=ay_start: i_b+=floorbase(owed)*n('interest_rate')
            month_end=date(ay_start.year+(ay_start.month+k)//12,(ay_start.month+k)%12+1,1)
            while challans and challans[0][0]<month_end:
                day,paid_now=challans.pop(0)
                if day>due and owed_at_due is None: owed_at_due=owed
                run_up=i_b+i_c+(late_interest(day)+late_fee+revised_fee if day>due and p.return_kind!='revised' else ZERO)
                to_charges=min(paid_now,max(ZERO,run_up-settled)); settled+=to_charges; owed-=paid_now-to_charges
        if owed_at_due is None: owed_at_due=owed
        if p.filing_date>due and p.return_kind!='revised': i_a=late_interest(p.filing_date)   # a revised return replaces one already filed
        line('interest_234a','Interest · late filing (234A)',i_a,{'assessed_tax':assessed,'advance_tax':a['advance_tax'],'unpaid_on_due_date':max(ZERO,owed_at_due),'due_date':due.isoformat(),'filing_date':p.filing_date.isoformat()},['interest_rate','interest_round_base',due_key],'Tax unpaid on the due date, rounded down to ₹100 × rate × calendar months or part-months')
        line('interest_234b','Interest · advance-tax shortfall (234B)',i_b,{'assessed_tax':assessed,'advance_tax':a['advance_tax'],'self_assessment':a['self_assessment']},['interest_rate','advance_threshold','advance_paid_tolerance','interest_round_base'],'Applies below 90% advance payment; each month on the tax still unpaid, after self-assessment tax clears interest first; resident seniors without business excluded')
        line('interest_234c','Interest · instalment shortfall (234C)',i_c,{'instalments':instalments},['advance_schedule','interest_rate','interest_round_base'],'Instalment shortfalls with June/September tolerances; irregular-income relief requires review')
        line('fees','Late / revision fees',late_fee+revised_fee,{'late_fee':late_fee,'revision_fee':revised_fee},['late_fee_low','late_fee_high','revised_fee_low','revised_fee_high'],'Late fee only when filing required; revision fee only in extended revision period')
        balance=round_step(liability-ftc-relief89+ i_a+i_b+i_c+late_fee+revised_fee-credit,n('round_tax'))
        line('balance','Estimated balance (+ payable / − refund)',balance,{'annual_tax':liability,'foreign_credit':ftc,'interest':i_a+i_b+i_c,'fees':late_fee+revised_fee,'payments':credit},['round_tax'],'Round (tax − FTC + interest + fees − Indian payments) to nearest ten')
        upd=None
        if p.return_kind=='updated':
            # Section 140B: (1) no earlier return — tax, interest and fee after TDS, advance tax and reliefs;
            # (2) earlier return — also after its credits, plus any refund it brought, with advance-tax interest
            # less interest already paid. Additional tax = rate × (tax + interest).
            u=data.updated
            tax_part=liability-ftc-relief89-a['tds']-a['tcs']-a['advance_tax']
            if u.earlier_return=='yes':
                tax_part+=u.refund_received-u.earlier_tax_paid
                extra=floorbase(tax_part)
                ia=extra*n('interest_rate')*D(months_inclusive(date.fromordinal(due.toordinal()+1),p.filing_date)) if p.filing_date>due else ZERO
                ib=extra*n('interest_rate')*D(months_inclusive(date.fromisoformat(r('assessment_start')),p.filing_date)) if advance_needed and a['advance_tax']<assessed*n('advance_paid_tolerance') else ZERO
                interest_u=max(ZERO,ia+ib+i_c-u.earlier_interest_paid); fee_u=ZERO
            else:
                interest_u=i_a+i_b+i_c; fee_u=late_fee
            aggregate=max(ZERO,tax_part+interest_u)
            additional=round_step(aggregate*upd_rate,1)
            payable=round_step(tax_part+interest_u+fee_u+additional-a['self_assessment'],n('round_tax'))
            upd={'earlier_return':u.earlier_return,'tax':tax_part,'interest':interest_u,'fee':fee_u,'rate':upd_rate,'additional':additional,'paid':a['self_assessment'],'payable':payable,'refund_added':u.refund_received if u.earlier_return=='yes' else ZERO,'earlier_tax_paid':u.earlier_tax_paid if u.earlier_return=='yes' else ZERO}
            line('additional_tax_140b','Additional income-tax on the updated return (140B)',additional,{'tax_payable':tax_part,'interest':interest_u,'rate':upd_rate,'fee':fee_u},['updated_tiers','updated_148_extra'],'Rate (25% / 50% / 60% / 70% by months after the assessment year, +10% after a 148 notice) × (tax + interest payable)')
            balance=payable
            line('balance_updated','Amount to pay before filing the updated return',payable,upd,['round_tax'],'Tax + interest + fee + additional tax − self-assessment tax already paid for it')
        return {'flat_dividends':flat_dividends,'capital_losses':capital_losses,'portal_property_tax':portal_tax,'house_loss_bf_left':a['bf_house_loss']-bf_house_used,'updated':upd,'rebate_risk':rebate_risk,'relief_89':relief89,'relief_89_computed':computed89,'business_loss_cf':business_loss_cf+bf_b-bf_b_used,'speculative_loss_cf':speculative_loss+bf_s-bf_s_used,'total_income':total,'annual_tax':liability,'foreign_credit':ftc,'payments':credit,'interest':i_a+i_b+i_c,'fees':late_fee+revised_fee,'estimated_balance':balance,'trace':trace,'instalments':instalments,'house_loss_unabsorbed':max(ZERO,hp_for_total-hp)+hp_not_absorbed,'house_loss_not_absorbed':hp_not_absorbed,'ordinary_income':ordinary}, blockers, warnings

    def above_exemption():
        regime = 'old' if p.old_election_confirmed else 'new'
        exemption = r('new_slabs')[0][0] if regime == 'new' else r('old_slabs_' + (p.age if resident else 'under60'))[0][0]
        return work_out(regime)[0]['total_income'] > D(exemption)

    audit = audit_check(p, a, data.guide.answers, n, ae, above_exemption)
    audit_due = date.fromisoformat(r('audit_due'))
    # The report is due a month before the return (section 44AB, "specified date").
    audit['return_due'], audit['report_due'] = audit_due.isoformat(), add_months(audit_due, -1).isoformat()
    if p.audit in ('yes', 'no'):
        audit_yes = p.audit == 'yes'
        if audit['required'] is not None and audit['required'] != audit_yes:
            warnings.append('You answered that a tax audit is ' + ('' if audit_yes else 'not ') + 'required, but the turnover and answers here say it is ' + ('' if audit['required'] else 'not ') + 'required. Check with a CA; the due date depends on it.')
    elif not any_business:
        audit_yes = False
    elif audit['required'] is None:
        audit_yes = False
        blockers.append('Confirm audit applicability to establish the filing due date: ' + ('enter your F&O / intraday turnover (Intraday or F&O trading question)' if 'turnover' in audit['missing'] else 'say whether your work is one of the listed professions (Freelance question); if it is, declaring less than half of your receipts as profit needs an audit' if 'profession' in audit['missing'] else 'say whether cash receipts and payments were 5% or less (Shop, business or vehicles question)') + '.')
    else:
        audit_yes = audit['required']
    if audit_yes:
        blockers.append('A tax audit applies' + (': ' + '; '.join(audit['reasons']) if audit['reasons'] else '') + '. A chartered accountant must audit your accounts and file the audit report (Form 3CA/3CB with 3CD) before your return, which is then due by ' + f'{audit_due.day} {audit_due:%B %Y}.' + (' A late report costs a fee of ₹75,000, or ₹1,50,000 after a month (section 428(c)).' if year['act'] == '2025' else '') + ' Your full computation and a CA hand-off pack are ready under File it.')
    due_key = 'audit_due' if audit_yes else 'business_due' if business else 'nonbusiness_due'
    due = date.fromisoformat(r(due_key))
    if p.filing_date < today and data.guide.answers.get('already_filed') != 'yes':
        blockers.append(f'The filing date ({p.filing_date.strftime("%d %b %Y")}) has passed. Set it to the day you will actually file (Final checks), or answer that the return is already filed; interest and late fees depend on it.')
    if p.return_kind == 'original' and p.filing_date > due:
        blockers.append('The original-return date is after the statutory due date. Select the applicable late/correction path.')
    if p.return_kind == 'belated' and p.filing_date > date.fromisoformat(r('belated_end')):
        blockers.append('The belated-return window has ended for the selected date.')
    if p.return_kind == 'revised':
        blockers.append('Revised return requires the original acknowledgement, prior tax/interest and refund adjustments; no final correction liability is produced.')
        if p.filing_date > date.fromisoformat(r('revised_end')):
            blockers.append('The revised-return window has ended for the selected date.')
    if p.return_kind == 'updated':
        u = data.updated
        ay_end = date(int(pack['manifest']['income_end'][:4]) + 1, 3, 31)
        if not u.reviewed or u.earlier_return == 'unknown' or u.barred == 'unknown':
            blockers.append('Fill the updated-return (ITR-U) details in Final checks: whether you filed a return before, what it showed and paid, and the eligibility questions.')
        opens = date.fromisoformat(r('revised_end') if u.earlier_return == 'yes' else r('belated_end'))
        if p.filing_date <= opens:
            blockers.append(f'An updated return for this year can only be filed after {opens.strftime("%d %B %Y").lstrip("0")}. Until then a ' + ('revised' if u.earlier_return == 'yes' else 'belated')
                            + ' return costs less, with no additional tax: change the type of return in Final checks.')
        for months, rate in r('updated_tiers'):
            if p.filing_date <= date(ay_end.year + int(months) // 12, 3, 31):
                upd_rate = D(rate)
                break
        else:
            blockers.append('The time for an updated return for this year has ended: it is 48 months from the end of the assessment year (section 139(8A)).')
        if u.notice_148:
            upd_rate += n('updated_148_extra')
        if u.already_updated:
            blockers.append('Only one updated return is allowed for a year, and you have already filed one (section 139(8A)).')
        if u.barred == 'yes' and not u.notice_148:
            blockers.append('An updated return cannot be filed once a search, survey, assessment, reassessment, revision or prosecution has started for this year, or when the department has told you it has information about you under the Black Money, Benami or money-laundering laws or a tax treaty (section 139(8A) provisos). Speak to a chartered accountant.')
        blockers.append('ITR-U figures follow section 140B: additional tax of ' + f'{upd_rate * 100:.0f}%' + ' on the tax and interest payable. Interest here is an estimate; the portal works out the final 234A / 234B / 234C when you file.')
    has_loss = a['freelance_expenses'] > a['freelance_receipts'] or a['fno_profit'] < 0 or a['intraday_profit'] < 0
    if has_loss and p.filing_date > due and p.return_kind in ('original', 'belated'):
        warnings.append('A business or F&O loss can only be carried forward from a return filed by the due date (section 80).')

    # Losses go where they save most: every order that can matter is worked out and the cheapest is kept.
    # Having to file is one fact about the person, whatever the regime or the order of losses. Ask only when the figures do not settle it.
    if p.filing_required == 'unconfirmed':
        must_file = filing_is_mandatory(data, work_out('new')[0]['total_income'], D(r('new_slabs')[0][0]))
        if not must_file:
            blockers.append('Confirm whether filing is mandatory before calculating a late fee.')
    special = any(a[k] > 0 for k in SPECIAL_GAINS)
    slab_gains = a['stcg_other'] > 0 or a['foreign_stcg'] > 0
    short_loss = min(a['stcg_111a'], a['stcg_other'], a['foreign_stcg']) < 0 or a['bf_stcl'] > 0
    trading_loss = a['freelance_expenses'] > a['freelance_receipts'] or a['fno_profit'] < a['trading_expenses'] or a['intraday_profit'] < 0
    results = {}
    for regime in ('new', 'old'):
        choices = product(ORDERS if special and slab_gains and short_loss else ORDERS[:1], ORDERS if special and trading_loss else ORDERS[:1],
                          ORDERS if special and regime == 'old' and (a['self_interest'] or a['let_interest']) else ORDERS[:1])
        best = None
        for choice in choices:
            tried = work_out(regime, *choice)
            if best is None or tried[0]['annual_tax'] - tried[0]['foreign_credit'] < best[0]['annual_tax'] - best[0]['foreign_credit']:
                best, picked = tried, choice
        best[0]['loss_order_chosen'] = any(o != ORDERS[0] for o in picked)
        results[regime] = best[0]
        blockers.extend(best[1]); warnings.extend(best[2])

    if data.arrears and arrears_inner is not None:
        best=max(D(results[r_]['relief_89_computed']) for r_ in results)
        if best>0 and data.guide.answers.get('form10e') not in ('yes','no'):
            blockers.append(f'Salary arrears can lower your tax by about {rupees(best)} under section 89, but only if Form 10E is filed on the portal before the ITR. Say whether you will file it (Salary question).')
    old_available=p.old_election_confirmed and bool(p.old_election_reference)
    first=data.guide.answers.get('first_return')
    correcting=p.return_kind in ('revised','updated')
    if old_available and p.filing_date>due:
        # A return that corrects an on-time old-regime return keeps that regime (ITR-3 validation rule 36). With business
        # income an earlier Form 10-IEA also carries on by itself (section 115BAC(6)(i)).
        kept=correcting and first=='old' or bool(business) and data.guide.answers.get('iea_earlier')=='yes'
        if not kept:
            old_available=False
            if correcting and first not in ('old','new'):
                blockers.append('Say whether your first return was filed on time in the old regime (Final checks). A correction keeps the regime of the first return, so the figures use the new regime until then.')
            else:
                blockers.append('You chose the old regime, but it can only be used in a return filed by the due date ('+due.strftime('%d %b %Y')+'). '+('Your first return was in the new regime, and a correction filed later' if correcting else 'A belated return')+' must use the new regime: change the regime in Final checks.')
    elif not old_available and correcting and first=='old' and p.filing_date>due:
        blockers.append('Your first return was in the old regime. A correction filed after the due date must stay in it: choose the old regime in Final checks.')
    if not old_available:
        warnings.append('Old regime is shown for comparison. It applies only when you choose it in Final checks ' + ('(with Form 10-IEA if you have business income) ' if election_form(p.period) else '') + 'and file by the due date.')
    # The person's own choice decides; the comparison only advises.
    chosen='old' if old_available else 'new'
    if chosen=='old' and results['old']['annual_tax']>results['new']['annual_tax']:
        warnings.append('You chose the old regime, which costs more on these figures than the new regime.')
    risk=results['new']['rebate_risk']
    if risk and results['new']['annual_tax']<results['old']['annual_tax']<risk['annual_tax']:
        warnings.append(f'If gains are later counted towards the ₹12 lakh rebate limit, the new regime would cost {rupees(risk["annual_tax"])} and the old regime would be cheaper. Ask a CA before choosing.')
    up=results[chosen]['updated']
    if up is not None:
        if up['tax']+up['interest']<=0:
            blockers.append('An updated return must increase your tax. On these figures it would show no extra tax, or a refund, which section 139(8A) does not allow. The one exception, an updated return that only lowers a loss you claimed on time, is not worked out here.')
        if data.updated.earlier_return=='yes' and results[chosen]['annual_tax']<data.updated.earlier_tax:
            blockers.append(f'These figures give less tax ({rupees(results[chosen]["annual_tax"])}) than your earlier return ({rupees(data.updated.earlier_tax)}). An updated return cannot reduce the tax (section 139(8A)).')
    al_limit=n('al_income_limit') if 'al_income_limit' in rules else None
    al_needed=bool(al_limit) and results[chosen]['total_income']>al_limit
    if al_needed and not data.al.reviewed:
        year_end=date.fromisoformat(pack['manifest']['income_end']).strftime('%d %B %Y').lstrip('0')
        blockers.append(f'Your total income is above {rupees(al_limit)}, so the return needs Schedule AL: what you owned and owed on {year_end}, at cost' + ('; as a non-resident, only assets in India' if p.residency in ('NR','RNOR') else '') + '. Fill it in Final checks.')
    al=data.al
    al_total=sum((x.cost for x in al.properties),ZERO)+al.jewellery+al.art+al.vehicles+al.bank+al.shares+al.insurance+al.loans_given+al.cash+al.firm_interest
    capital_losses=results[chosen]['capital_losses']
    if results[chosen]['portal_property_tax']:
        warnings.append(f'You sold land or a building where 20% with indexation is cheaper. Your unused basic exemption or a loss also reduces that gain, and the portal may not allow for this: it could show tax of about {rupees(results[chosen]["portal_property_tax"])} instead of {rupees(results[chosen]["annual_tax"])}. The law is not settled on this, so check the figure there before you pay.')
    if results[chosen]['loss_order_chosen']:
        warnings.append('Your losses are set against the income where they save the most tax, which the Act lets you choose. The portal may fill them in differently: check that Schedule CG (table E), CYLA and BFLA match the amounts shown here, and correct them if not.')
    if capital_losses['short_term_unabsorbed'] or capital_losses['long_term_unabsorbed']:
        warnings.append('Unabsorbed capital losses are shown separately. Carry-forward eligibility depends on timely filing; it is not automatically claimed.')
    delta=abs(results['old']['annual_tax']-results['new']['annual_tax'])
    eligible, reasons=form_selection(data,a,results[chosen]['total_income'],r,ae,results[chosen]['house_loss_unabsorbed']+results[chosen]['house_loss_bf_left'])
    reconciliation=[]
    for cat in sorted({e.category for e in data.entries if e.role=='observation' and e.evidence.confirmed}):
        by_source=defaultdict(lambda:ZERO)
        for e in data.entries:
            if e.category==cat and e.role=='observation' and e.evidence.confirmed: by_source[e.evidence.source]+=e.amount
        for source,observed in by_source.items():
            if observed!=a[cat]:
                reconciliation.append({'category':cat,'source':source,'observed':observed,'entered':a[cat],'difference':observed-a[cat],'resolve':'Check source statement, transaction coverage and the original income / tax certificate.'})
    if reconciliation: blockers.append(f'{len(reconciliation)} reconciliation mismatch(es) need resolution.')
    if p.prior_refund and abs(min(ZERO,results[chosen]['estimated_balance']))>p.prior_refund:
        warnings.append('Estimated refund exceeds the supplied prior-year refund; reconcile withholding and income.')
    blockers=list(dict.fromkeys(blockers))
    warnings=list(dict.fromkeys(warnings))
    for result in results.values():
        result['final_payable_or_refund']=None if blockers else result['estimated_balance']
    actions,cautions=split_blockers(blockers)
    return {'status':'INCOMPLETE' if blockers else 'REVIEWABLE','blockers':blockers,'actions':actions,'cautions':cautions,'warnings':warnings,'regimes':results,'recommended_regime':None if blockers else chosen,'comparison_choice':chosen,'difference':delta,'old_election_available':old_available,'form':eligible,'form_reasons':reasons,'due_date':due.isoformat(),'audit':{**audit,'applies':audit_yes},'outside_scope':outside_scope,'updated_return':results[chosen]['updated'],'vehicles':ae if ae['rows'] else None,'schedule_al':{'needed':al_needed,'limit':al_limit,'reviewed':al.reviewed,'assets':al_total,'liabilities':al.liabilities},'relief_89':{'years':arrears_years,'regime':chosen,'computed':results[chosen]['relief_89_computed'],'allowed':results[chosen]['relief_89'],'form10e':data.guide.answers.get('form10e')} if data.arrears else None,'capital_losses':capital_losses,'loss_order_chosen':results[chosen]['loss_order_chosen'],'business_losses':{'carried_forward':results[chosen]['business_loss_cf'],'speculative_carried_forward':results[chosen]['speculative_loss_cf']},'reconciliation':reconciliation,'sales':sold['rows'] if sold else [],'confirmed_count':len(confirmed),'pending_count':len(pending),'input_totals':dict(a),'rules':pack['manifest'],'as_of':today.isoformat()}


def form_selection(data, a, total, r, ae=None, house_loss_left=ZERO):
    p=data.profile
    business=p.business_mode!='none' or a['freelance_receipts'] or a['fno_profit'] or a['intraday_profit'] or a['business_turnover'] or bool(data.vehicles)
    reasons=[]
    if p.residency!='ROR': reasons.append('ITR-1/4 require resident and ordinarily resident status.')
    if p.foreign_assets or data.foreign_assets or a['foreign_dividends'] or a['foreign_stcg'] or a['foreign_ltcg']: reasons.append('Foreign assets / income exclude ITR-1 and ITR-4; review FA, FSI and TR.')
    if total>D(r('itr1_income_limit')): reasons.append('Total income exceeds the ITR-1/4 limit.')
    if p.house_count>int(r('itr1_house_limit')): reasons.append('More than two house properties.')
    if a['stcg_111a'] or a['stcg_other'] or a['ltcg_other'] or a['foreign_stcg'] or a['foreign_ltcg']: reasons.append('Capital gains other than the limited 112A allowance.')
    if a['ltcg_112a']>D(r('itr1_ltcg_limit')) or a['ltcg_112a']<0: reasons.append('112A gains exceed the ITR-1/4 allowance, or there is a capital loss.')
    if a['bf_stcl'] or a['bf_ltcl']: reasons.append('Capital losses brought forward from earlier years need Schedule BFLA / CFL (ITR-2 or ITR-3).')
    if house_loss_left or a['bf_house_loss']: reasons.append('A house-property loss brought or carried forward needs Schedule BFLA / CFL (ITR-2 or ITR-3).')
    if a['bf_business_loss'] or a['bf_speculative_loss'] or a['trading_expenses']: reasons.append('Business losses brought forward or trading expenses need ITR-3.')
    for field,label in [('director','Company director'),('unlisted_shares','Unlisted shares'),('deferred_esop','Deferred ESOP tax'),('tds_194n','TDS under 194N'),('carry_forward_loss','Brought-forward/carry-forward loss')]:
        if getattr(p,field): reasons.append(label+' excludes the simplified forms.')
    if a['winnings'] or a['vda_profit'] or a['vda_loss']: reasons.append('Special-rate income requires additional schedules.')
    if a['agri_income']>D(r('agri_threshold')): reasons.append('Agricultural income above ₹5,000 needs Schedule EI in ITR-2 / ITR-3.')
    if p.complexities: reasons.append('Additional facts need detailed form eligibility review.')
    if business:
        profession_ok=p.business_mode=='44ada' and p.eligible_profession_confirmed or p.business_mode=='none'
        shop_ok=not a['business_turnover'] or p.business_44ad_confirmed
        if ae and ae['lower']: reasons.append('Goods-vehicle profit declared below the 44AE amount needs books of account and ITR-3.')
        if ae and len(ae['rows'])>10: reasons.append('More than 10 goods vehicles: 44AE and ITR-4 do not apply.')
        if (p.business_mode=='44ada' or a['business_turnover'] or data.vehicles) and profession_ok and shop_ok and not reasons and not a['fno_profit'] and not a['intraday_profit']:
            return 'ITR-4 candidate', ['Presumptive business or profession (44AD / 44ADA / 44AE); final exclusions still require verification.']
        return 'ITR-3', ['Business/professional or trading income excludes ITR-1 and ITR-2.']+reasons
    return ('ITR-2' if reasons else 'ITR-1 candidate'), reasons or ['Ordinary income within simplified-form limits; verify all statutory exclusions.']
