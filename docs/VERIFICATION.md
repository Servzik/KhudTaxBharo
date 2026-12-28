# What has been independently checked

"Independent" means a result this app did not produce: the Income Tax Department's own processing or calculator. Each item below is also an automated test, so a later change that breaks it fails the test suite.

## AY 2026-27 (FY 2025-26, Income-tax Act 1961)

| Evidence | What it confirms | Test |
|---|---|---|
| **CPC intimation u/s 143(1)** for one real ITR-3, the department's "As computed" column. The amounts are private, so the case is kept out of this repository | 44ADA income; intraday (speculative) income; interest and dividends; current-year capital loss set-off and the short- and long-term losses carried forward; crypto (VDA) at 30%; 87A rebate limited to slab tax; cess; total income and tax, to the rupee; ITR-3 due date 31 Aug 2026 | A made-up case with the same mix of income: `tests/golden/ay2026-27/cases.json` → `itr3_profession_losses_crypto`. Put your own intimation in `tests/private/` to run it locally |
| **Official Income & Tax Calculator** (Advance), ₹12.1 lakh filed 6 Dec 2026 | Slab tax; rebate marginal relief; cess; 234A ₹520, 234B ₹936, 234C ₹521, 234F ₹5,000; total ₹17,380; non-business due date 31 Jul 2026 | `tests/golden/ay2026-27/official_calculator.json` |
| **Official calculator** (Advance), 7 cases with gains, read 27 Dec 2026 | 111A at 20%; 112 and 112A at 12.5% with the ₹1.25 lakh exemption; basic exemption used against gains; rebate limited to slab tax; rebate marginal relief with gains | same file |
| **ITR-3 validation rules** v1.0 (18 June 2026) and the instructions for the Schedule 112A file, read 28 Dec 2026 from copies on other sites because the department's site blocks automated reading | Which lines **File it** lists: one line for shares bought after 31 Jan 2018, one each for older ones (485 to 492); short-term shares as totals (443); one line per crypto sale (501 to 504); gains by part of the year (425 to 440); 31 March figures with the simple methods (283). Not yet tried on the portal itself | `tests/test_portal_lines.py` |
| **Filed ITR-3**, Schedule FA heading | Schedule FA covers the calendar year ending 31 Dec 2025 | (`fa_calendar_year` rule) |

## Tax Year 2026-27 (Income-tax Act 2025)

| Evidence | What it confirms | Test |
|---|---|---|
| **Official calculator** (Basic), 8 cases | Both regimes' slabs at ₹7L, ₹12L, ₹13L, ₹17.25L, ₹25L and ₹50.1L; old-regime senior and super-senior exemptions | `tests/golden/ty2026-27/official_calculator.json` |
| **Official calculator** (Advance), 3 cases | Section 156 rebate with marginal relief at ₹12.1L; surcharge with marginal relief at ₹50.1L and ₹1.001 crore | same file |
| **Official calculator** (Advance), 7 cases with gains, read 27 Dec 2026 | Sections 196, 197 and 198: the same points as for AY 2026-27 above | same file |
| **The Act and Rules as published by the department**, read 27 Dec 2026 | 101 of 103 rules, each with its section and page. `al_income_limit` and `fa_calendar_year` wait for the ITR forms | `tests/test_tax_year_2026_27.py` |
| Calculator form | Due date 31 Jul 2027 under section 263(1) | — |

The Basic calculator skips surcharge marginal relief at ₹1 crore, as its own note says: it shows ₹30,89,268. The Advance calculator applies it and gives ₹29,61,920, the same as this app.

## The ₹12 lakh rebate limit with gains

The new-regime limit can be read two ways when a return has gains, crypto or winnings.

- **Leaving them out** gives less tax. The department's Advance calculator does this for both years (read 27 December 2026). Its AY 2026-27 checks for ITR-1 (rule 191) and ITR-4 (rule 227) say "excluding LTCG".
- **Counting them** gives more tax. Section 87A says "total income", and so do section 156(2)(b) of the 2025 Act, ITR-2 rule 484 and ITR-3 rule 988.

The app uses the department's figure and shows the higher one as a risk. `tests/test_rebate_limit.py` holds the calculator's results. The calculator has no crypto field, so crypto follows the same rule without a direct check. No processed return with this mix has been checked yet. Versions before 1.1.1 showed only the higher figure.

## Check my return

- One real AY 2026-27 ITR-3 (84 pages) was read on 27 December 2026. 21 of its 22 totals equalled the "as provided by taxpayer" column of the department's notice for the same return. The other was a ₹10 refund that the notice shows as zero.
- The real notice was read from its text, not from the PDF file itself. The files are private and are not in this repository.
- An older ITR-3 and an older ITR-1 were also read and added up. Those years are refused in the app because their rules are not included.
- ITR-2, ITR-4 and filed JSON files follow the same labels or official field names, and have not been tried on real ones. A file whose figures do not add up is refused.

## The ITR-1 draft file

Two made-up returns were loaded into the department's own tool (ITDe-Filing 2026, version 1.2.6) on 27 December 2026 and checked screen by screen. The tool worked out the tax itself.

- Both imported, every section was confirmed, and income, deductions, tax, cess and late fee matched to the rupee.
- Late-filing interest was ₹248 in the tool and ₹245 in this app in one case. The tool uses the exact unpaid tax; this app first rounds it down to ₹100. The amount to pay was the same, ₹10,210.
- Not checked: the tool's final validation, which comes after a signed declaration, and filing. No real return has been filed this way yet.

## Checked against the latest ITR documents, December 2026

The calculation and the advice text were checked against the law and the department's published validation rules for ITR-3 (AY 2026-27).

- About 330 hand-worked cases, plus 600 random returns compared with a separately written calculator.
- Validation rules used: 36 (regime in a revised return), 120 (non-residents and 44AD), 470 (property by property), 577 and 580 (losses across heads), 697 and 700 (health-insurance limits).
- Each correction has a test in `tests/test_rule_corrections.py`.

Left open, because no official source settles them:

- **House-property loss in the new regime.** The department's form carries it forward (rule 617), but section 115BAC(3) can be read to say it lapses. The app follows the form and says this.
- **Property with indexation and an unused basic exemption.** The portal may charge more than the app, because of the order in which it applies the two. The app shows both figures.
- **Advance tax with 44AD or 44ADA income and F&O or trucks together.** The app uses four instalments, the safer reading.
- **Shares bought in foreign currency by a non-resident** (first proviso to section 48). Not worked out.

## Not yet independently checked

- The Zerodha reader follows Zerodha's published layout and has not been tried on a real file.
- 44ADA limits and the cash-receipts test.
- Old-regime deductions (80C, 80D, NPS), HRA and house property.
- The foreign-tax credit cap. The app follows Rule 128's average-rate method, but no department-processed example exists yet.
- Updated-return (ITR-U) additional-tax tiers.
- Brought-forward loss set-off (Schedule BFLA). Next year's 143(1) will be the check.

## Approval record

- **AY 2026-27:** approved between 6 and 7 December 2026, and again on 28 December 2026 after two changes: the due date for audit cases (21 November 2026, CBDT Circular 07/2026) and the flat 20% on a non-resident's dividends (section 115A(1)(a)). All 103 rules are marked verified, and the approval is tied to the exact content of the rule files.
- **Tax Year 2026-27:** not approved yet. 101 of 103 rules were checked against the Act and Rules in December 2026. The definitions in section 2 were read in the Act as passed, not the copy amended by the Finance Act 2026. Approval waits for the ITR forms.

## Approving a pack

When you are satisfied, record the review:

```powershell
.venv\Scripts\python cli.py rules-approve ay2026-27 --reviewer "Your name" --evidence "143(1) intimation + official calculator, see docs/VERIFICATION.md"
```

This marks the remaining rules verified and stores the exact content hash. The app then stops calling results a draft for that year. Any later rules update automatically returns the pack to unverified until it is reviewed again.
