"""The parts of the portal that want lines and not one total: shares sold, crypto sold, and the 31 March figures.

Nothing here changes the tax. The tax comes from the totals in the return; these lines come from the reports those
totals were read from, and are checked against them. Which line the form wants follows the department's validation
rules for ITR-3, AY 2026-27 (v1.0, 18 June 2026) and its instructions for the Schedule 112A file:

* Schedule 112A: shares bought after 31 January 2018 go in as one line. ISIN and name are fixed words, and the number
  and price are left empty (rule 492). Shares bought up to that day go in one by one (rules 485 to 488).
* Short-term listed shares (section 111A) are entered once, as totals (rule 443).
* Schedule VDA wants one line per sale. Income is sale value less cost, and only positive income is added up (501 to 504).
* Schedule CG, table F, splits the gains over five parts of the year (425 to 440).
* With 44AD, 44ADA or 44AE the balance-sheet part has to be filled, with 0 where there is nothing (283).
"""
from datetime import date
from decimal import Decimal

D = Decimal
ZERO = D('0')
GRANDFATHERED = date(2018, 1, 31)
QUARTERS = ('Up to 15 Jun', '16 Jun – 15 Sep', '16 Sep – 15 Dec', '16 Dec – 15 Mar', '16 – 31 Mar')
CLOSE = D('5')              # reports round each sale, so a few rupees between a total and its sales is not a difference


def quarter(day):
    """0 to 4, the part of the income year a day falls in."""
    k = (day.month, day.day)
    return 3 if k <= (3, 15) else 4 if k <= (3, 31) else 0 if k <= (6, 15) else 1 if k <= (9, 15) else 2 if k <= (12, 15) else 3


def _rupees(value):
    return D(value).quantize(D('1'))


def money(value):
    n = _rupees(value)
    digits, out = str(abs(n)), ''
    digits, out = (digits[:-3], ',' + digits[-3:]) if len(digits) > 3 else ('', digits)
    while digits:
        digits, out = digits[:-2], (',' if len(digits) > 2 else '') + digits[-2:] + out
    return {'show': ('−' if n < 0 else '') + '₹' + out, 'copy': str(n)}


def _word(text, copy=None):
    return {'show': text, 'copy': text if copy is None else copy}


def _pick(text):
    """Something to choose on the portal, so there is nothing to copy."""
    return {'show': text, 'copy': ''}


def _day(d):
    return {'show': f'{d.day} {d:%b %Y}', 'copy': f'{d:%d/%m/%Y}'}


def _number(value, places=4):
    text = f'{D(value).quantize(D(1).scaleb(-places)):f}'
    text = text.rstrip('0').rstrip('.') if '.' in text else text
    return _word(text or '0')


def table(columns, rows):
    return {'columns': list(columns), 'rows': [list(r) for r in rows]}


def as_text(t):
    """A table as one line per row, for the worksheet."""
    return ['; '.join(f'{c}: {cell["show"]}' for c, cell in zip(t['columns'], row) if cell['show']) for row in t['rows']]


def typed_total(data, key):
    return sum((e.amount for e in data.entries if e.category == key and e.role == 'input'), ZERO)


def shares(data, result, key, simple):
    """What to enter for listed shares held up to 12 months (stcg_111a) or longer (ltcg_112a).

    'tables' has the lines, 'complete' says whether they account for the whole gain in the return, 'rest' the part they do not.
    """
    long = key == 'ltcg_112a'
    reports = [r for r in data.sold if r.key == key]
    typed = [(s, x) for s in data.sales for x in result.get('sales', []) if x['id'] == s.id and s.asset == 'listed_equity' and x['category'] == key]
    explained = sum((r.gain for r in reports), ZERO)
    rest = typed_total(data, key) - explained
    out = {'tables': [], 'complete': abs(rest) <= CLOSE, 'rest': rest, 'explained': explained, 'count': sum(r.count for r in reports), 'unsure': [r.broker for r in reports if long and not r.count]}
    if not reports and not typed:
        return out
    sale = sum((r.sale_value for r in reports), ZERO) + sum((D(x['full_value']) for _, x in typed), ZERO)
    gain = explained + sum((D(x['gain']) for _, x in typed), ZERO)
    spent = sum((r.expenses for r in reports), ZERO) + sum((D(x['expenses']) for _, x in typed), ZERO)
    if simple:
        # ITR-1 and ITR-4 have two boxes, and the gain is one less the other. A 31 January 2018 value counts as cost.
        out['tables'].append(('Share sales, all together', table(('Total sale value', 'Total cost'), [[money(sale), money(_rupees(sale) - _rupees(gain))]])))
        return out
    if not long:
        out['tables'].append(('Short-term share sales, all together', table(('Sale value', 'Cost', 'Expenses'), [[money(sale), money(sale - spent - gain), money(spent)]])))
        return out
    older = [(r, None) for rep in reports for r in rep.rows] + [(s, x) for s, x in typed if s.bought <= GRANDFATHERED]
    value = lambda r, x: D(x['full_value']) if x else r.sale_value
    later_sale = sale - sum((value(r, x) for r, x in older), ZERO)
    later_cost = sum((r.cost for r in reports), ZERO) - sum((r.cost for r, x in older if not x), ZERO) + sum((D(x['cost_used']) for s, x in typed if s.bought > GRANDFATHERED), ZERO)
    later_spent = spent - sum((D(x['expenses']) for _, x in older if x), ZERO)
    if later_sale or later_cost:
        out['tables'].append(('Long-term shares bought after 31 January 2018, as one line', table(
            ('Bought', 'ISIN', 'Name', 'Sale value', 'Cost', 'Expenses'),
            [[_pick('After 31 Jan 2018'), _word('INNOTREQUIRD'), _word('CONSOLIDATED'), money(later_sale), money(later_cost), money(later_spent)]])))
    if older:
        lines = []
        for r, x in older:
            units, worth = (None, r.fmv) if x else (r.quantity, r.fmv)
            each = lambda total: _number(D(total) / units) if units else _pick('')
            lines.append([_word(r.description or 'Listed share') if x else _word(r.name), _word('' if x else r.isin), _number(units, 4) if units else _pick('Look up'), each(value(r, x)) if units else _pick('Look up'),
                          money(value(r, x)), money(r.cost), each(worth) if worth and units else money(worth) if worth else _pick('Look up')])
        out['tables'].append(('Long-term shares bought up to 31 January 2018, one line each', table(
            ('Name', 'ISIN', 'Number', 'Sale price each', 'Sale value', 'Cost', 'Value on 31 Jan 2018' + ('' if any(x for _, x in older) else ', each')), lines)))
    return out


def crypto(data):
    """One line per sale for Schedule VDA."""
    reports = [r for r in data.sold if r.key == 'vda_profit']
    rest = typed_total(data, 'vda_profit') - sum((r.gain for r in reports), ZERO)
    rows = sorted((r for rep in reports for r in rep.rows), key=lambda r: (r.sold, r.name))
    income = lambda r: _rupees(r.sale_value) - _rupees(r.cost)
    return {'tables': [(f'{len(rows)} crypto sales, one line each' if len(rows) != 1 else 'Your crypto sale', table(
                ('Coin', 'Bought', 'Sold', 'Cost', 'Sale value', 'Income'),
                [[_pick(r.name), _day(r.bought), _day(r.sold), money(r.cost), money(r.sale_value), {**money(income(r)), 'copy': ''}] for r in rows]))] if rows else [],
            'complete': bool(rows) and abs(rest) <= CLOSE, 'rest': rest, 'count': len(rows), 'losses': sum(1 for r in rows if income(r) < 0),
            'on_portal': sum((max(ZERO, income(r)) for r in rows), ZERO)}


def by_quarter(data, result, key):
    """The gain in each part of the year, or None when the reports cannot say (a typed total, or losses that were set off)."""
    reports = [r for r in data.sold if r.key == key]
    typed = [(s, x) for s in data.sales for x in result.get('sales', []) if x['id'] == s.id and x['category'] == key]
    if (not reports and not typed) or any(r.quarters is None for r in reports) or abs(typed_total(data, key) - sum((r.gain for r in reports), ZERO)) > CLOSE:
        return None
    sums = [sum((r.quarters[i] for r in reports), ZERO) for i in range(5)]
    for s, x in typed:
        sums[quarter(s.sold)] += D(x['taxable'])
    return None if any(q < 0 for q in sums) else sums


FIGURES = {'cash': 'Cash in hand', 'bank': 'Balance with banks', 'debtors': 'Money owed to you (sundry debtors)', 'creditors': 'Money you owe (sundry creditors)', 'stock': 'Unsold stock (stock-in-trade)'}


def year_end(data, simple):
    """Which 31 March figures this form asks for, and the ones entered. ITR-3 has no line for the bank balance."""
    trades = any(e.category == 'business_turnover' and e.amount for e in data.entries)
    wanted = ['creditors', 'stock', 'debtors', 'bank', 'cash'] if simple else ['debtors', 'creditors', 'stock', 'cash']
    given = {k: getattr(data.year_end, k) for k in wanted}
    if given['stock'] is None and not trades and any(v is not None for v in given.values()):
        given['stock'] = ZERO                       # a profession or a transporter has no goods for sale
    missing = [k for k in wanted if given[k] is None]
    filled = table([FIGURES[k] for k in wanted], [[money(given[k]) if given[k] is not None else _pick('Not entered') for k in wanted]]) if len(missing) < len(wanted) else None
    return {'wanted': wanted, 'ask': [k for k in wanted if k != 'stock' or trades], 'missing': missing, 'table': filled}
