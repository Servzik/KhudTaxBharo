"""Labels and dates for an income period, derived from its id.

Two kinds of period exist:

* ``ayYYYY-YY`` – an assessment year under the Income-tax Act, 1961. The
  income is earned in the previous financial year (``ay2026-27`` covers
  1 Apr 2025 – 31 Mar 2026).
* ``tyYYYY-YY`` – a tax year under the Income-tax Act, 2025, which applies
  from 1 April 2026. Income and year coincide (``ty2026-27`` covers
  1 Apr 2026 – 31 Mar 2027) and there is no separate assessment year.

Everything a user reads about "which year" comes from here, so supporting a
new year needs a rules pack, not code changes.
"""
import re

PATTERN = re.compile(r'(ay|ty)(\d{4})-(\d{2})')

# 1961 Act section -> Income-tax Act, 2025 section, each read in the enacted text (as amended by
# the Finance Act, 2026) on incometaxindia.gov.in. Sources: rules/ita2025/ty2026-27/crosswalk.csv.
CROSSWALK_2025 = {
    '10(13A)': 'Schedule III, item 11', '16(ia)': '19(1)', '16(iii)': '19(1)', '24(a)': '22(1)(a)', '24(b)': '22(1)(b)',
    '44AA': '62', '44AB': '63', '44AD': '58', '44AD(4)': '58(7)', '44ADA': '58', '44AE': '58', '48': '72', '50AA': '76', '50C': '78', '54': '82',
    '54EC': '85', '54F': '86', '55(2)(ac)': '90(7)', '57(iia)': '93(1)(d)', '71(3A)': '109(1)(b)', '71B': '110', '72': '112',
    '73': '113', '74': '111', '80': '121', '80C': '123', '80CCD(1B)': '124(3)', '80CCD(2)': '124(1)', '80D': '126', '80E': '129',
    '80G': '133', '80GG': '134', '80TTA': '153', '80TTB': '153', '87A': '156', '89': '157', '90': '159', '91': '160',
    '111A': '196', '112': '197', '112A': '198', '115A': '207', '115BAC': '202', '115BB': '194', '115BBH': '194', '115BBJ': '194',
    '139': '263', '139(1)': '263(1)', '139(4)': '263(4)', '139(5)': '263(5)', '139(8A)': '263(6)', '139(9)': '263(7)', '140A': '266', '140B': '267',
    '143(1)': '270(1)', '148': '280', '194S': '393(1)', '208': '404', '211': '408', '234A': '423', '234B': '424', '234C': '425',
    '234F': '428(a)', '234-I': '428(b)', '288A': '516', '288B': '516',
}
RULES_2026 = {'Rule 2A': 'Rule 279', 'Rule 21A': 'Rule 73', 'Rule 119A': 'Rule 269', 'Rule 128': 'Rule 76'}
# Old form -> new form (Income-tax Rules, 2026), from the department's own table of forms.
FORMS_2026 = {'Form 16A': 'Form 131', 'Form 16B': 'Form 132', 'Form 16': 'Form 130', 'Form 26AS': 'Form 168', 'Form 67': 'Form 44',
              'Form 10E': 'Form 39', 'Form 10BE': 'Form 114', 'Form 3CA/3CB with 3CD': 'Form 26', '26QB': 'Form 141'}
FORMS_SOURCE = 'https://www.incometaxindia.gov.in/faqs-and-guidance-notes-on-forms-as-per-income-tax-rules-2026'


def _terms():
    """Old wording -> new wording shown for a year under the 2025 Act, longest first.

    The old name stays in brackets: brokers, employers and older help pages still use it.
    Section numbers that are plain digits (54, 89, 148) are only replaced after "section" or "u/s".
    """
    t = {old: f'{new} (old {old})' for old, new in FORMS_2026.items()}
    t.update({old: f'{new} (old {old[5:]})' for old, new in RULES_2026.items()})
    t['26AS'] = 'Form 168'
    t['80C / 80CCC / 80CCD(1)'] = '123 (old 80C / 80CCC / 80CCD(1))'
    t['80TTA / 80TTB'] = t['80TTA/80TTB'] = t['80TTA/TTB'] = '153 (old 80TTA / 80TTB)'
    t['115BB / 115BBJ'] = '194 (old 115BB / 115BBJ)'
    t['44AD / 44ADA'] = '58 (old 44AD / 44ADA)'
    t['234A/B/C'] = '423 / 424 / 425 (old 234A/B/C)'
    for old, new in CROSSWALK_2025.items():
        if old.isdigit():
            for word in ('section', 'Section', 'u/s'):
                t[f'{word} {old}'] = f'{word} {new} (old {old})'
        else:
            t[old] = f'{new} (old {old})'
    t['234-I'] = '428(b) (old 234-I)'
    return sorted(({'old': k, 'new': v} for k, v in t.items()), key=lambda x: -len(x['old']))


TERMS_2025 = _terms()
_TERM_RE = re.compile(r'(?<![A-Za-z0-9“-])(?:' + '|'.join(re.escape(t['old']) for t in TERMS_2025) + r')(?![A-Za-z0-9]|\(\d|-[A-Z])')
_TERM_NEW = {t['old']: t['new'] for t in TERMS_2025}


def law_text(text: str, period: str) -> str:
    """Text written with 1961 Act names, as it should read for this period."""
    if info(period)['act'] != '2025' or not text:
        return text

    def one(m):   # ui/guided.js lawText does the same
        if text[max(0, m.start() - 10):m.start()].endswith(('Schedule ', 'old ', '1961 Act: ')):
            return m[0]
        new = _TERM_NEW[m[0]]
        # "(87A)" reads better as "(156, old 87A)" than "(156 (old 87A))".
        return new[:-1].replace(' (old ', ', old ') if text[m.end():m.end() + 1] == ')' and new.endswith(')') and ' (old ' in new else new
    return _TERM_RE.sub(one, text)


def election_form(period: str) -> str | None:
    """The separate form for choosing the old regime with business income. Rule 136 of the
    Income-tax Rules, 2026 replaced Form 10-IEA with a choice made in the return itself."""
    return None if info(period)['act'] == '2025' else 'Form 10-IEA'


CHANGES_2025 = (
    ('Old regime with business income', 'You now choose it inside the return itself. There is no Form 10-IEA any more. The return must still be filed by the due date.', 'Rule 136'),
    ('Share buybacks', 'When a company buys back your shares, only your profit is taxed, as a capital gain. Last year the whole amount was taxed as a dividend.', 'Section 69'),
    ('Loans to buy shares', 'Interest on the loan can no longer be deducted from dividends or mutual-fund income.', 'Section 93(2)'),
    ('Rent (HRA)', 'Bengaluru, Hyderabad, Pune and Ahmedabad now get the 50% limit, like the four metros. Old regime only.', 'Rule 279'),
    ('Software and IT work', 'Information technology is now named in the Act as a profession that can use the 50% method.', 'Section 62(4)'),
    ('Foreign tax credit', 'Form 67 is now Form 44. If the foreign tax is ₹1,00,000 or more, a chartered accountant must verify it.', 'Rule 76'),
    ('Salary arrears relief', 'Form 10E is now Form 39, and must be filed by the due date of the return.', 'Rule 73'),
    ('Late audit report', 'If you need a tax audit, a late report now costs a fee of ₹75,000, or ₹1,50,000 after a month.', 'Section 428(c)'),
    ('Fixing a mistake', 'You can revise a return until 31 March 2028. A fee of ₹1,000 or ₹5,000 applies after 31 December 2027.', 'Sections 263(5), 428(b)'),
    ('Names you will see', 'Form 16 is now Form 130, and Form 26AS and AIS are together Form 168. Losses from earlier years still carry forward.', 'Section 536'),
)
UNCHANGED_2025 = 'Tax slabs, the ₹12 lakh rebate, the standard deduction, capital-gains rates and advance-tax dates are the same as last year.'


def valid(period: str) -> bool:
    m = PATTERN.fullmatch(period or '')
    if not m:
        return False
    start = int(m[2])
    return int(m[3]) == (start + 1) % 100


def info(period: str) -> dict:
    m = PATTERN.fullmatch(period or '')
    if not m or not valid(period):
        raise ValueError('Unknown income period: ' + str(period))
    kind, year = m[1], int(m[2])
    fy0 = year - 1 if kind == 'ay' else year
    fy1 = fy0 + 1
    fy = f'{fy0}–{str(fy1)[2:]}'
    if kind == 'ay':
        ay = f'{fy1}–{str(fy1 + 1)[2:]}'
        return {'id': period, 'kind': 'ay', 'act': '1961', 'fy0': fy0, 'fy1': fy1,
                'range': f'1 Apr {fy0}–31 Mar {fy1}', 'fy_label': f'FY {fy}', 'ay_label': f'AY {ay}',
                'year_line': f'FY {fy} · AY {ay}', 'portal_year': f'Assessment Year {ay}', 'short': f'AY {ay}',
                'fa_year': fy0, 'provisional': False}
    return {'id': period, 'kind': 'ty', 'act': '2025', 'fy0': fy0, 'fy1': fy1,
            'range': f'1 Apr {fy0}–31 Mar {fy1}', 'fy_label': f'Tax year {fy}', 'ay_label': None,
            'year_line': f'Tax year {fy} · Income-tax Act 2025', 'portal_year': f'Tax Year {fy}', 'short': f'Tax year {fy}',
            'fa_year': fy0, 'provisional': True, 'terms': TERMS_2025, 'unchanged': UNCHANGED_2025,
            'changes': [{'title': t, 'text': x, 'law': law} for t, x, law in CHANGES_2025]}


def section(period: str, old: str) -> str:
    """Section number as the period's Act numbers it (1961 numbers are the default)."""
    if info(period)['act'] == '2025':
        return CROSSWALK_2025.get(old, old + ' (1961 Act)')
    return old
