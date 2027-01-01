"""Generate synthetic Form 16 and AIS PDFs (fictitious names and numbers).

Used by the tests and by "Try a sample" in the app. The layout follows the
prescribed Form 16 (Rule 31) and the AIS sections closely enough to exercise
the readers; real documents should always be reviewed on screen.

    python tools/make_sample_documents.py
"""
from io import BytesIO
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]

FORM16 = [
    'FORM NO. 16',
    '[See rule 31(1)(a)]',
    'PART A',
    'Certificate under section 203 of the Income-tax Act, 1961 for tax deducted at source on salary',
    'Name and address of the Employer: EXAMPLE TECHNOLOGIES PRIVATE LIMITED, BENGALURU',
    'PAN of the Deductor AAACE0000E TAN of the Deductor BLRE12345F',
    'PAN of the Employee ABCDE1234F Assessment Year 2026-27',
    'Period with the Employer From 01-Apr-2025 To 31-Mar-2026',
    'Summary of amount paid/credited and tax deducted at source thereon in respect of the employee',
    'Quarter(s) Receipt Numbers Amount paid/credited Amount of tax deducted (Rs.) Amount of tax deposited (Rs.)',
    'Q1 QVBTXYZA 450000.00 38700.00 38700.00',
    'Q2 QVBTXYZB 450000.00 38700.00 38700.00',
    'Q3 QVBTXYZC 450000.00 38700.00 38700.00',
    'Q4 QVBTXYZD 450000.00 38700.00 38700.00',
    'Total (Rs.) 1800000.00 154800.00 154800.00',
    'PART B (Annexure)',
    'Details of Salary Paid and any other income and tax deducted',
    'Whether opting out of taxation u/s 115BAC(1A)? No',
    '1. Gross Salary',
    '(a) Salary as per provisions contained in section 17(1) 1740000.00',
    '(b) Value of perquisites under section 17(2) (as per Form No. 12BA, wherever applicable) 60000.00',
    '(c) Profits in lieu of salary under section 17(3) (as per Form No. 12BA, wherever applicable) 0.00',
    '(d) Total 1800000.00',
    '(e) Reported total amount of salary received from other employer(s) 0.00',
    '2. Less: Allowances to the extent exempt under section 10',
    '(e) House rent allowance under section 10(13A) 0.00',
    '(h) Total amount of exemption claimed under section 10 0.00',
    '3. Total amount of salary received from current employer [1(d)-2(h)] 1800000.00',
    '4. Less: Deductions under section 16',
    '(a) Standard deduction under section 16(ia) 75000.00',
    '(c) Tax on employment under section 16(iii) 0.00',
    '5. Total amount of deductions under section 16 [4(a)+4(b)+4(c)] 75000.00',
    '6. Income chargeable under the head "Salaries" [(3+1(e)-5)] 1725000.00',
    '9. Gross total income (6+8) 1725000.00',
    '10. Deductions under Chapter VI-A Gross Amount Deductible Amount',
    '(d) Total deduction under section 80C, 80CCC and 80CCD(1) 150000.00 0.00',
    '(f) Deduction in respect of contribution by Employer to pension scheme under section 80CCD (2) 0.00 0.00',
    '(g) Deduction in respect of health insurance premia under section 80D 25000.00 0.00',
    '11. Aggregate of deductible amount under Chapter VI-A 0.00',
    '12. Total taxable income (9-11) 1725000.00',
    '13. Tax on total income 145000.00',
    '16. Health and education cess 5800.00',
    '17. Tax payable (13+15+16-14) 150800.00',
    '19. Net tax payable (17-18) 150800.00',
]

AIS = [
    'Annual Information Statement (AIS)',
    'Financial Year 2025-26 Assessment Year 2026-27',
    'Part A - General Information',
    'PAN ABCDE1234F Name SAMPLE TAXPAYER',
    'Part B1 - Information relating to tax deducted or collected at source (TDS/TCS)',
    'SR. NO. INFORMATION CODE INFORMATION DESCRIPTION INFORMATION SOURCE COUNT AMOUNT',
    '1 TDS-192 Salary received (Section 192) EXAMPLE TECHNOLOGIES PRIVATE LIMITED (BLRE12345F) 4 18,00,000',
    'SR. NO. QUARTER DATE OF PAYMENT/CREDIT AMOUNT PAID/CREDITED TDS DEDUCTED TDS DEPOSITED STATUS',
    '1 Q1 (Apr-Jun) 30/06/2025 4,50,000 38,700 38,700 Active',
    '2 Q2 (Jul-Sep) 30/09/2025 4,50,000 38,700 38,700 Active',
    '3 Q3 (Oct-Dec) 31/12/2025 4,50,000 38,700 38,700 Active',
    '4 Q4 (Jan-Mar) 31/03/2026 4,50,000 38,700 38,700 Active',
    '2 TDS-194A Interest other than "Interest on securities" SAMPLE BANK LIMITED (MUMS99999A) 1 40,000',
    '1 Q4 (Jan-Mar) 31/03/2026 40,000 4,000 4,000 Active',
    '3 TDS-194 Dividend EXAMPLE INDUSTRIES LIMITED (DELE11111B) 2 3,000',
    '1 Q2 (Jul-Sep) 15/08/2025 1,800 0 0 Active',
    '2 Q4 (Jan-Mar) 10/02/2026 1,200 0 0 Active',
    'Part B2 - Information relating to Specified Financial Transactions (SFT)',
    '1 SFT-016(SB) Interest income (Savings bank) SAMPLE BANK LIMITED (AAACS0000S.AB001) 1 12,000',
    '2 SFT-016(TD) Interest income (Time deposit) SAMPLE BANK LIMITED (AAACS0000S.AB001) 1 40,000',
    '3 SFT-015 Dividend income EXAMPLE INDUSTRIES LIMITED (AAACE1111E.AZ001) 2 5,000',
    '4 SFT-018 Sale of securities and units of mutual fund SAMPLE BROKING LIMITED (AAACB2222B.AB002) 12 2,40,000',
    'Part B7 - Other Information',
    '1 TDS-194J Fees for professional or technical services SAMPLE CLIENT LLP (DELS22222C) 1 0',
]


# New-format AIS (Form 168, Income-tax Act 2025): every TDS is section 393, so the
# description says what the income is. Layout follows a real Tax Year 2026-27 AIS;
# all names and amounts here are fictitious.
AIS_TY = [
    'Annual Information Statement (AIS - Form 168) Tax Year (T.Y.) 2026-27',
    'Part A - General Information',
    'ABCDE1234F XXXX XXXX 1234 SAMPLE TAXPAYER',
    '------ Annual Information Statement (Part B) ------',
    '(All amount values are in INR)',
    'Part B1-Information relating to tax deducted or collected at source',
    'Dividend',
    'SR. NO. INFORMATION CODE INFORMATION DESCRIPTION INFORMATION SOURCE COUNT AMOUNT',
    '1 TDS-393(1)[Table: S.No. 7] Dividend received (Section 393(1) [Table: S.No. 7]) EXAMPLE MOTORS LIMITED (CHEE11111A) 1 142',
    'SR. NO. QUARTER DATE OF PAYMENT/CREDIT AMOUNT PAID/CREDITED TDS DEDUCTED TDS DEPOSITED STATUS',
    '1 Q1(Apr-Jun) 03/06/2026 142 0 0 Active',
    'SR. NO. INFORMATION CODE INFORMATION DESCRIPTION INFORMATION SOURCE COUNT AMOUNT',
    '2 TDS-393(1)[Table: S.No. 7] Dividend received (Section 393(1) [Table: S.No. 7]) SAMPLE ENERGY LIMITED (MUME22222B) 1 25',
    'SR. NO. QUARTER DATE OF PAYMENT/CREDIT AMOUNT PAID/CREDITED TDS DEDUCTED TDS DEPOSITED STATUS',
    '1 Q1(Apr-Jun) 20/05/2026 25 0 0 Active',
    '2 Q1(Apr-Jun) 20/05/2026 25 0 0 Inactive',
    'Interest',
    'SR. NO. INFORMATION CODE INFORMATION DESCRIPTION INFORMATION SOURCE COUNT AMOUNT',
    '3 TDS-393(1)[Table: S.No. 5] Interest other than interest on securities (Section 393(1) [Table: S.No. 5]) SAMPLE BANK LIMITED (MUMS99999A) 1 60,000',
    'SR. NO. QUARTER DATE OF PAYMENT/CREDIT AMOUNT PAID/CREDITED TDS DEDUCTED TDS DEPOSITED STATUS',
    '1 Q2(Jul-Sep) 30/09/2026 60,000 6,000 6,000 Active',
    'Part B2-Information relating to specified financial transaction (SFT)',
    'Sale of securities and units of mutual fund',
    'SR. NO. INFORMATION CODE INFORMATION DESCRIPTION INFORMATION SOURCE COUNT AMOUNT',
    '1 SFT-2518-EMF(M) Sale of unit of equity oriented mutual fund (RTA) SAMPLE RTA LIMITED (AAACR3333R) 15 74,973.00',
    'Purchase of securities and units of mutual funds',
    '2 SFT-2518(Pur) Purchase of mutual funds (SFT - 2518) SAMPLE RTA LIMITED (AAACR3333R) 2 24,999',
    'Part B3-Information relating to payment of taxes',
    'SR. NO. FINANCIAL MAJOR HEAD MINOR HEAD TAX (A) SURCHARGE (B) EDUCATION OTHERS (D) TOTAL (A+B+C BSR CODE DATE OF CHALLAN',
    '1 2025-26 Income Tax Self 150 0 0 0 150 0510002 13/07/2026 64280',
    '2 2026-27 Income Tax Advance 10,000 0 0 0 10,000 0510002 15/09/2026 11111',
    'Part B4-Information relating to demand and refund',
]


# --------------------------------------------------- filed returns and tax notices

FOOT = ['*If the return is verified after 30 days of transmission of return data electronically, then date of verification will be considered as date of filing the',
        'return (Notification No.05 of 2022 dated 29-07-2022 issued by the DGIT (Systems), CBDT).']
# What the portal puts in front of the PDFs it generates.
PORTAL_PREFIX = b'\xac\xed\x00\x05ur\x00\x13[Ljava.lang.Object;' + b'\x00' * 219


def indian(n):
    n = int(n); s, out = str(abs(n)), ''
    s, out = (s[:-3], ',' + s[-3:]) if len(s) > 3 else ('', s)
    while s:
        s, out = s[:-2], (',' if len(s) > 2 else '') + s[-2:] + out
    return ('-' if n < 0 else '') + out


def _v(values):
    return lambda k: indian(values.get(k, 0))


def itr3_lines(values, year='2026-27'):
    """The tax pages of a filed ITR-3, laid out as in the portal's "Download Form" PDF."""
    v = _v(values)
    due, refund = indian(max(0, values['balance'])), indian(max(0, -values['balance']))
    return ['Acknowledgement Number : 100000000000001 Date of Filing : 13-Jul-2026*', 'INDIAN INCOME TAX RETURN',
            'FORM (For individuals and HUFs having income from profits and gains of business or profession) Assessment Year',
            f'ITR3 (Please see Rule 12 of the Income-tax Rules,1962) {year}', 'PART A - GENERAL', *FOOT, '\f',
            'Total 5,000', 'Enter the totals in Part B - TI', '\f',
            'PART B - TI - COMPUTATION OF TOTAL INCOME', f'1 Salaries (6 of Schedule S) 1 {v("salary")}', *FOOT, '\f',
            'Acknowledgement Number : 100000000000001 Date of Filing : 13-Jul-2026*',
            f'2 Income from house property (3 of Schedule-HP) (enter nil if loss) 2 {v("house")}', '3 Profits and gains from business or profession',
            'Profit and gains from business other than speculative business', f'i 3i {v("business")}', 'and specified business (A37 of Schedule-BP) (enter nil if loss)',
            f'v Total (3i + 3ii + 3iii+3iv) (enter nil if 3v is a loss) 3v {v("business")}', '4 Capital gains', 'a Short term',
            f'd Capital gain chargeable @ 30% u/s 115BBH (C2 of schedule CG) 4d {v("crypto")}', f'e Total capital gains (4c + 4d) 4e {v("capital_gains")}', '5 Income from other sources',
            f'a 5a {v("other_sources")}', f'd Total (5a + 5b + 5c)(enter nil if loss) 5d {v("other_sources")}',
            f'10 Gross Total income (8 - 9) (total of serial no (i) to (xiii) of column 5 of Schedule BFLA + 5b + 3iv ) 10 {indian(values["total_income"] + values.get("deductions", 0))}',
            f'c Total (12a +12b) [limited upto (10-11)] 12c {v("deductions")}', f'14 Total income (10 - 12c-13) 14 {v("total_income")}',
            f'18 Losses of current year to be carried forward (total of row xix of Schedule CFL) 18 {v("losses_cf")}', *FOOT, '\f',
            'PART B - TTI - COMPUTATION OF TAX LIABILITY ON TOTAL INCOME', 'c Health and Education Cess on (1a + 1b) above 1c 0', '2 Tax payable on total income 2',
            f'a Tax at normal rates on 17 of Part B-TI 2a {v("normal_tax")}', f'b Tax at special rates (total of col (ii) of Schedule-SI) 2b {v("special_tax")}',
            f'e Rebate u/s 87A 2e {v("rebate")}', 'iii On [(2f) - (16(ii) of schedule SI - tax on income referred in 2G(ii)above )] 2giii', f'iii Total (ia + iia) 2giv {v("surcharge")}',
            f'h Health and Education Cess on (2f+2giv) 2h {v("cess")}', f'i Gross tax liability (2f+2giv+2h) 2i {v("annual_tax")}',
            f'a Section 89 (Please ensure to submit Form 10E to claim this relief) 6a {v("relief_89")}', f'b Section 90/ Section 90A (2 of Schedule TR) 6b {v("foreign_credit")}', 'c Section 91 (3 of Schedule TR) 6c 0',
            f'd Total (6a + 6b + 6c) 6d {indian(values.get("relief_89", 0) + values.get("foreign_credit", 0))}',
            f'a Interest for default in furnishing the return (section 234A) 8a {v("interest_234a")}', f'b Interest for default in payment of advance tax (section 234B) 8b {v("interest_234b")}',
            f'c Interest for deferment of advance tax (section 234C) 8c {v("interest_234c")}', f'd Fee for default in furnishing return of income (section 234F) 8d {v("fees")}',
            'da Fee for furnishing revised return of income (section 234-I) 8d 0', f'e Total Taxes Paid (10a+10b+10c + 10d) 10e {v("payments")}',
            f'11 Amount payable (Enter if 9 is greater than 10e, else enter 0) 11 {due}',
            f'12 Refund (If 10e is greater than 9)(Refund, if any, will be directly credited into the bank account) 12 {refund}', *FOOT, '\f',
            'SCHEDULE TDS1 - DETAILS OF TAX DEDUCTED AT SOURCE FROM SALARY', 'Total 0', 'Note: Please enter total of column 5 in 10b of Part B-TTI']


def itr1_lines(values, year='2026-27'):
    """A filed ITR-1 (Sahaj)."""
    v = _v(values)
    return ['Acknowledgement Number : 100000000000002 Date of Filing : 13-Jul-2026*', 'INDIAN INCOME TAX RETURN', f'ITR1 [For individuals being a resident] {year}', 'PART B GROSS TOTAL INCOME',
            f"v Income chargeable under the head 'Salaries' (iii - iv) B1 {v('salary')}", f'B3 Income from Other Sources B3 {v("other_sources")}', f'C21 Total deductions (Add items C1 to C18) {v("deductions")} {v("deductions")}',
            f'Total Income {v("total_income")}', 'PART D - COMPUTATION OF TAX PAYABLE', f'D1 Tax payable on total income D1 {v("normal_tax")}', f'D2 Rebate u/s 87A D2 {v("rebate")}',
            f'D3 Tax after rebate D3 {indian(values["normal_tax"] - values.get("rebate", 0))}', f'D4 Health and education Cess @4% on D3 D4 {v("cess")}', f'D5 Total Tax and Cess D5 {v("annual_tax")}',
            f'D6 Relief u/s 89 (Please ensure to submit Form 10E to claim this relief) D6 {v("relief_89")}', f'D7 Interest u/s 234A D7 {v("interest_234a")}', f'D8 Interest u/s 234B D8 {v("interest_234b")}',
            f'D9 Interest u/s 234C D9 {v("interest_234c")}', f'D10 Fee u/s 234F D10 {v("fees")}', f'D12 Total Taxes Paid D12 {v("payments")}',
            f'D13 Amount payable (D11-D12) (if D11>D12) D13 {indian(max(0, values["balance"]))}', f'D14 Refund (D12 - D11) (if D12 > D11) D14 {indian(max(0, -values["balance"]))}']


def notice_lines(filed, computed, year='2026-27', form='ITR3', old=False):
    """A 143(1) intimation: what the person filed, next to what the department computed."""
    two = lambda k: f'{indian(filed.get(k, 0))} {indian(computed.get(k, 0))}'
    both = lambda f: f'{indian(f(filed))} {indian(f(computed))}'
    get = lambda d, k: d.get(k, 0)
    choice = 'Yes Yes' if old else 'No No'
    head = ['Intimation u/s 143(1)', 'Amount in Rs', 'Sl.No. Particulars Reporting Heads', 'As provided by As Computed u/s', 'Taxpayer 143(1)']
    return [f'Your Return for A.Y. {year} has been processed.', 'ITR Form Type Date of Filing Intimation Order Date Due Date', f'{form} Original 13/07/2026 21/09/2026 31/08/2026', 'RETURN DETAILS', *head[2:],
            f'01 Taxation option Opting for Old Tax Regime {choice}', f'02 Income Details Total Income {two("total_income")}', '\f', *head,
            f'01 HEADS OF INCOME Salaries {two("salary")}', f'02 Income from house property {two("house")}', f'03 Profit and gains from business or profession {two("business")}',
            f'04 Capital gains {two("capital_gains")}', f'05 Income from other sources {two("other_sources")}', '12 SPECIAL INCOME (i) Income chargeable to tax at special rate u/s 115BBE 0 0',
            f'(c) Total (13a + 13b) {two("deductions")}', f'15 Total income [11-13(c)-14] {two("total_income")}', '17 Net agricultural income/ any other income for rate purpose 0 0',
            f'19 Losses of current year to be carried forward {two("losses_cf")}', '(c) Health and education cess, @4% on (21a+21b) above 0 0',
            f'22 TAX PAYABLE ON TOTAL (a)Tax at normal rates on 18 of PartB-TI {two("normal_tax")}', 'INCOME', f'(b) Tax at special rates {two("special_tax")}', '(c) Rebate on agricultural income 0 0',
            f'(e) Rebate u/s 87A {two("rebate")}', '(i) 25% of 16 (ii) of Schedule SI 0 0', f'(iv) Total (ia + iia) {two("surcharge")}', f'(h) Health and education cess @ 4% on (22f+ 22g(iv)) {two("cess")}',
            f'(i) Gross Tax Liability [22i=(22f+22g(iv)+22h)] {two("annual_tax")}', '\f', *head,
            f'26 TAX RELIEF (a) Section 89 {two("relief_89")}', f'(b) Section 90/90A {two("foreign_credit")}', '(c) Section 91 0 0', f'28 INTEREST AND FEE (a) Interest u/s 234A {two("interest_234a")}', 'PAYABLE',
            f'(b) Interest u/s 234B {two("interest_234b")}', f'(c) Interest u/s 234C {two("interest_234c")}', f'(d) Fee u/s 234F {two("fees")}', '(e) Fee u/s 234-I 0 0',
            f'(f) Total Interest and fee payable[28f=(28a+28b+28c+28d+28e)] {both(lambda d: sum(get(d, k) for k in ("interest_234a", "interest_234b", "interest_234c", "fees")))}',
            f'(e) Total tax paid [30e={{30(a)+30(b)+30(c)+30(d)}}] {two("payments")}', f'31 Balance [31=(29-30e)] {two("balance")}']


# One made-up freelancer. The department accepted everything except 8,000 of the tax said to be paid.
FILED = {'business': 1200000, 'crypto': 10000, 'capital_gains': 50000, 'other_sources': 30000, 'total_income': 1280000, 'normal_tax': 64500, 'special_tax': 11000, 'rebate': 34500,
         'cess': 1640, 'annual_tax': 42640, 'payments': 42640, 'balance': 0}
COMPUTED = {**FILED, 'payments': 34640, 'balance': 8000}


def pdf(lines, password=None):
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4, encrypt=password)
    y = 800
    for line in lines:
        if line == '\f' or y < 50:
            c.showPage(); y = 800
            if line == '\f': continue
        c.setFont('Helvetica', 8)
        c.drawString(36, y, line)
        y -= 14
    c.save()
    return buf.getvalue()


def main():
    out = ROOT / 'examples'
    (out / 'form16-sample.pdf').write_bytes(pdf(FORM16))
    (out / 'ais-sample.pdf').write_bytes(pdf(AIS))
    (out / 'ais-locked-sample.pdf').write_bytes(pdf(AIS, 'abcde1234f01011990'))   # made-up PAN + date of birth
    (out / 'itr3-sample.pdf').write_bytes(PORTAL_PREFIX + pdf(itr3_lines(FILED)))
    (out / 'notice-sample.pdf').write_bytes(pdf(notice_lines(FILED, COMPUTED)))
    print('Wrote examples/itr3-sample.pdf and notice-sample.pdf')
    print('Wrote examples/form16-sample.pdf, ais-sample.pdf and ais-locked-sample.pdf (password abcde1234f01011990)')


if __name__ == '__main__':
    main()
