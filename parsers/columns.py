"""Read a broker's file nobody has taught the app, once the person says which column is which.

The app guesses the columns from their titles; the person checks them. Then every row is read or reported:
a row that can't be read, or a total that doesn't match the file's own, leaves the amounts unticked with the reason.
"""
import re
from datetime import date
from hashlib import sha256

from engine.lots import add_months
from engine.period import info as period_info, valid as period_valid
from engine.portal_lines import CLOSE

from .broker_reports import ZERO, ReportFailure, _add, _day, _num, _quantity, _sold, _text, read_workbook

# Checked in this order; a column is used once. Prices and percentages are never amounts.
ROLES = (('isin', r'isin'), ('gain_short', r'(short.?term|stcg|\bst\b).*(gain|profit|p\s*&\s*l)|^stcg$'), ('gain_long', r'(long.?term|ltcg|\blt\b).*(gain|profit|p\s*&\s*l)|^ltcg$'),
         ('bought', r'(buy|purchase|bought|acqui|entry|open).*(date|\bdt\b)|(date|\bdt\b).*(purchase|buy|acqui)'),
         ('sold', r'(sell|sale|sold|transfer|redem|exit|clos).*(date|\bdt\b)|(date|\bdt\b).*(sale|sell|transfer|redem)'),
         ('tds', r'\btds\b'), ('cost', r'(buy|purchase|acqui|entry|cost).*(value|amt|amount|cost|consideration)|^(total )?cost|invested'),
         ('sale_value', r'(sell|sale|sold|redem|transfer|exit).*(value|amt|amount|consideration|proceeds)|full value|proceeds|^consideration'),
         ('gain', r'(net|reali[sz]ed|taxable|total).*(gain|profit|p\s*&\s*l|p/l|pnl)|^(capital )?(gain|profit|p\s*&\s*l|p/l|pnl)|(gain|profit|p\s*&\s*l)|dividend|net (income|amount)'),
         ('term', r'\bterm\b|gain type|type of gain|holding type|^type$'), ('quantity', r'\bqty\b|quantity|units|no\.? of shares'),
         ('name', r'scrip|symbol|stock|security|instrument|scheme|fund|contract|coin|token|asset|company|particular|name'))
NOT_AMOUNT = re.compile(r'price|rate|\bnav\b|per (unit|share)|%|percent|average|\bavg\b', re.I)
TOTAL = re.compile(r'(grand |sub[- ]?|net |overall )*totals?( (short|long)[- ]term)?( (gain|profit|loss|p\s*&\s*l|value|amount)s?)?\s*:?$', re.I)   # not a company called Total
MONTHS = {m: i for i, m in enumerate(('jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'), 1)}
WHAT = {'equity': 'Shares and equity funds', 'intraday': 'Intraday trades', 'fno': 'F&O trades', 'crypto': 'Crypto sales', 'dividends': 'Dividends'}
DATES = ('bought', 'sold')


def _guess(row):
    found = {}
    for role, pattern in ROLES:
        for j, v in row:
            title = _text(v)
            if j not in found.values() and re.search(pattern, title, re.I) and not (role not in ('name',) + DATES and NOT_AMOUNT.search(title)):
                found[role] = j
                break
    return found


def _useful(found):
    return len(found) >= 2


def tables(filename, body, password=''):
    """Every list in the file that could hold sales: its columns, a few samples and the best guess."""
    out = []
    for name, rows in read_workbook(body, filename, password).items():
        for i, row in enumerate(rows):
            if len(row) < 2 or not all(isinstance(v, str) for _, v in row) or any(_num(v) for _, v in row):
                continue
            found = _guess(row)
            data = [r for r in rows[i + 1:] if len(r) >= 2 and any(_num(v) is not None for _, v in r) and not any(isinstance(v, str) and TOTAL.match(_text(v)) for _, v in r)]
            if not _useful(found) or not data:
                continue
            samples = lambda j: [str(v.date() if hasattr(v, 'date') else v)[:40] for r in data[:3] for k, v in r if k == j]
            out.append({'id': f'{i}:{name}', 'sheet': name, 'rows': len(data), 'guess': found, 'columns': [{'index': j, 'title': _text(v)[:60], 'samples': samples(j)} for j, v in row]})
    out.sort(key=lambda t: (-len(t['guess']), -t['rows']))
    return out[:8]


def _month_first(values):
    """Whether 03/04/2025 means 4 March here. Decided by the days above 12; a file with both orders is refused."""
    first = second = False
    for v in values:
        m = re.match(r'(\d{1,2})[-/.](\d{1,2})[-/.]\d{2,4}\b', _text(v)) if isinstance(v, str) else None
        if m:
            first, second = first or int(m[1]) > 12, second or int(m[2]) > 12
    if first and second:
        raise ReportFailure('The dates in this file are written in two different ways (day first and month first), so they can’t be read safely. Type the totals instead.')
    return second


def _when(v, month_first):
    if not isinstance(v, str):
        return _day(v) if v is not None else None
    s = _text(v)
    m = re.match(r'(\d{1,2})[-/. ]?([A-Za-z]{3})[a-z]*[-/. ,]*(\d{4}|\d{2})\b', s)
    if m and m[2].lower() in MONTHS:
        y, mth, d = int(m[3]), MONTHS[m[2].lower()], int(m[1])
    else:
        m = re.match(r'(\d{1,2})[-/.](\d{1,2})[-/.](\d{4}|\d{2})\b', s)
        if not m:
            return _day(s)
        y, mth, d = int(m[3]), int(m[1 if month_first else 2]), int(m[2 if month_first else 1])
    try:
        return date(y + 2000 if y < 100 else y, mth, d)
    except ValueError:
        return None


def _term(text):
    s = _text(text or '')
    return 'intraday' if re.search(r'intra|specul', s, re.I) else 'long' if re.search(r'long|ltcg|^lt$', s, re.I) else 'short' if re.search(r'short|stcg|^st$', s, re.I) else None


def _rs(v):
    from .broker_reports import D
    from engine.compute import rupees
    return rupees(D(v))


def read(filename, body, choice, period, password=''):
    """The chosen list, with the person's columns → the same suggestion a known report gives."""
    sheets = read_workbook(body, filename, password)
    try:
        at, name = str(choice['table']).split(':', 1)
        rows, what = sheets[name][int(at) + 1:], choice['what']
        cols = {k: int(v) for k, v in choice['columns'].items() if v not in (None, '', -1)}
        if what not in WHAT or not period_valid(period) or set(cols) - {r for r, _ in ROLES}:
            raise KeyError
    except (KeyError, ValueError, TypeError, IndexError, AttributeError):
        raise ReportFailure('That choice does not fit this file. Choose the list and its columns again.') from None
    if len(set(cols.values())) < len(cols):
        raise ReportFailure('You chose the same column for two things. Each column can be used once.')
    if not ({'gain', 'gain_short', 'gain_long'} & set(cols) or {'cost', 'sale_value'} <= set(cols)):
        raise ReportFailure('Choose the column with the gain or loss, or both the cost and the sale value.')
    split = {'gain_short', 'gain_long'} & set(cols)
    if what == 'equity' and not ({'bought', 'sold'} <= set(cols) or 'term' in cols or split):
        raise ReportFailure('To tell how long you held each share, choose both the buy date and the sell date, or a column that says short or long term.')
    header = dict(sheets[name][int(at)])
    order = {k: _month_first([v for r in rows for j, v in r if j in (cols.get('bought'), cols.get('sold'))]) for k in DATES}
    needs = [k for k in DATES if k in cols] if what in ('equity', 'crypto') else []
    trades, unread, totals = [], [], []
    for row in rows:
        vals = dict(row)
        get = lambda k: vals.get(cols[k]) if k in cols else None
        number = lambda k: _num(get(k)) if k in cols else None
        if len(row) < 2 or sum(get(k) is not None for k in cols) < min(2, len(cols)):
            continue
        if sum(_text(vals.get(j, '')) == _text(t) for j, t in header.items()) >= 2:
            continue                                       # the title row again, on a new page
        parts = [x for x in (number('gain_short'), number('gain_long')) if x is not None]
        gain = number('gain') if 'gain' in cols else sum(parts, ZERO) if parts else None
        cost, value = number('cost'), number('sale_value')
        if gain is None and not {'gain', 'gain_short', 'gain_long'} & set(cols) and cost is not None and value is not None:
            gain = value - cost
        if any(isinstance(v, str) and TOTAL.match(_text(v)) for v in vals.values()):
            if gain is not None:
                totals.append(gain)
            continue
        label = _text(get('name') or next((v for _, v in row if isinstance(v, str)), ''))[:60]
        days = {k: _when(get(k), order[k]) for k in DATES}
        term = None
        if what == 'equity':
            if days['bought'] and days['sold']:
                term = 'intraday' if days['bought'] == days['sold'] else 'long' if days['sold'] > add_months(days['bought'], 12) else 'short'
            elif 'term' in cols:
                term = _term(get('term'))
            elif split:
                term = 'long' if number('gain_long') else 'short'
        if gain is None or any(days[k] is None for k in needs) or (what == 'equity' and not term) or (days['bought'] and days['sold'] and days['bought'] > days['sold']):
            if gain is not None or any(_num(v) is not None for v in vals.values()):
                unread.append(label)
            continue
        trades.append({'name': label.upper() if what == 'crypto' else label, 'isin': _text(get('isin') or '')[:12], 'quantity': _quantity(get('quantity')), **days,
                       'cost': cost, 'sale_value': value, 'gain': gain, 'term': term, 'tds': number('tds') or ZERO})
    if not trades:
        raise ReportFailure('No sales could be read with these columns. Check the choices, or type the totals.')
    start, end = date(period_info(period)['fy0'], 4, 1), date(period_info(period)['fy0'] + 1, 3, 31)
    mine = [t for t in trades if t['sold'] is None or start <= t['sold'] <= end]
    if not mine:
        raise ReportFailure(f'This file has sales, but none of its sales are in {period_info(period)["range"]}, the year of this return.')
    everything = sum((t['gain'] for t in trades), ZERO)
    agrees = not totals or any(abs(everything - t) <= CLOSE for t in (totals[-1], sum(totals, ZERO)))
    warnings = []
    if not agrees:
        warnings.append(f'The gains in the rows add up to {_rs(everything)}, but the file’s own total is {_rs(totals[-1])}. Check the columns you chose. Until they match, nothing is ticked.')
    if unread:
        warnings.append(f'{len(unread)} row{"s" if len(unread) != 1 else ""} could not be read ({", ".join(unread[:3])}{"…" if len(unread) > 3 else ""}), so nothing is ticked. Check those in the file and correct the totals.')
    if len(mine) < len(trades):
        k = len(trades) - len(mine)
        warnings.append(f'{k} sale{"s" if k != 1 else ""} from another year {"were" if k != 1 else "was"} left out. Only {period_info(period)["range"]} counts here.')
    sure = agrees and not unread
    if what in ('equity', 'dividends') and not any(t['sold'] for t in mine):
        warnings.append(f'This file has no sale dates we can check. Make sure it covers only {period_info(period)["range"]}.')
    broker = _text(choice.get('broker') or 'Your broker')[:40]
    source, fields, sold = f'{name} · {len(mine)} rows, columns chosen by you', [], []
    total = lambda f, pick: sum((f(t) for t in mine if pick(t)), ZERO)
    add = lambda key, label, value, note='': _add(fields, key, label, value, source, note, sure)
    gain, every = (lambda t: t['gain']), (lambda t: True)
    if what == 'equity':
        for key, term, label in (('stcg_111a', 'short', 'Short-term gains on shares / equity funds'), ('ltcg_112a', 'long', 'Long-term gains on shares / equity funds')):
            group = [t for t in mine if t['term'] == term]
            if group:
                add(key, label, sum(map(gain, group), ZERO), 'Only for listed shares and equity funds. Debt, gold and international funds go in “Sold a house, land, gold or a fund”.')
                sold.append(_sold(key, broker, group, warnings) if sure else None)
        if any(t['term'] == 'intraday' for t in mine):
            add('intraday_profit', 'Intraday profit / loss (bought and sold the same day)', total(gain, lambda t: t['term'] == 'intraday'))
            add('intraday_turnover', 'Intraday turnover', total(lambda t: abs(t['gain']), lambda t: t['term'] == 'intraday'))
    elif what in ('intraday', 'fno'):
        add(what + '_profit', WHAT[what] + ': profit / loss', total(gain, every), 'Check that brokerage and charges are already deducted in this figure.')
        add(what + '_turnover', WHAT[what] + ': turnover', total(lambda t: abs(t['gain']), every), 'Each row counted as one contract.')
    elif what == 'crypto':
        add('vda_profit', 'Crypto profit (profitable sales only)', total(lambda t: max(ZERO, t['gain']), every), 'A crypto loss reduces nothing.')
        if 'tds' in cols:
            add('tds', 'Crypto TDS (1% under section 194S)', total(lambda t: t['tds'], every), 'Adds to any other TDS you have.')
        sold.append(_sold('vda_profit', broker, mine, warnings) if sure else None)
    else:
        add('dividends', f'Dividends ({broker} only)', total(gain, every), 'Your AIS lists dividends from every demat account. If you read the AIS, use its total instead.')
    return {'broker': broker, 'kind': 'columns', 'title': f'{broker} · {WHAT[what]} (columns chosen by you)', 'meta': {'period': period}, 'fields': fields, 'info': [], 'warnings': warnings,
            'sold': [s for s in sold if s], 'holdings': [], 'filename': filename[:120], 'sha256': sha256(body).hexdigest(),
            'check': {'read': len(mine), 'left_out': len(trades) - len(mine), 'total': str(everything.quantize(CLOSE / 500)), 'file_total': str(totals[-1].quantize(CLOSE / 500)) if totals else None, 'agrees': agrees}}
