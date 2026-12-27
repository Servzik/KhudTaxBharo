# Changelog

## 1.2.0

**A new design**
- Start answering straight away. You set a passphrase only when you choose to save.
- **Your tax so far** sits beside the questions and updates as you type.
- The first page works out the tax on a salary before you start anything.
- **File it** opens one step at a time, with the portal's values inside the step that needs them.
- Choices are shown in full instead of in drop-down lists.
- A new home page, larger text, stronger contrast and bigger buttons on phones.

**Fixed**
- The estimate could leave out the late-filing fee that **File it** included, so the two showed different amounts. They now always agree.
- **Final checks** could stay unfinished after every question was answered.
- Choosing nine or more kinds of income gave an "Invalid input" error.

**Tax year 2026–27, the first under the Income-tax Act, 2025**
- 100 of 102 rules are now confirmed against the new Act and Rules. The other two wait for the ITR forms, so figures stay marked as a draft.
- "What changed this year" lists the changes that affect you, with the section for each.
- New section and form numbers are shown with the old ones beside them: 156 (old 87A), Form 130 (old Form 16).
- Old regime with business income: chosen in the return itself. The app no longer asks for Form 10-IEA for this year.
- Share buybacks are explained as capital gains instead of dividends.
- Foreign tax of ₹1,00,000 or more: the app says a chartered accountant must verify Form 44 (old Form 67).
- Arrears relief: the app says Form 39 (old Form 10E) is due by the return's due date.
- From 1 January 2027, new returns start with this year. AY 2026–27 stays available for revised and updated returns.

**Mac and Linux downloads**
- There is now a download for each system: Windows, Mac and Linux. On a Mac you double-click `Start TaxoraX.command`; on Linux you run `./start-taxorax.sh`.
- Both set everything up the first time, install new parts after an update, and open the browser. Closing the window stops TaxoraX.
- On Ubuntu and Debian it works even when the `python3-venv` package is missing.
- If scanned-PDF reading can't be installed on a computer, everything else still works.

**Check my return (AY 2026–27)**
- Open the return you filed, or the tax notice you got after it was processed (143(1)). The app shows what you filed, what the department worked out and its own figures side by side.
- Each difference is explained by its cause, with what to do next and the dates that matter.
- Reads the portal's "Download Form" PDF, the filed JSON and the emailed notice, including its password. The file is read on your device and not kept.
- The app now accepts PDFs straight from the income-tax portal, which start with a few stray bytes. It used to refuse them.

**Return file for the department's tool (ITR-1, AY 2026–27)**
- "Make my return file" on the filing page creates a draft that opens in the Income Tax Department's own free filing tool, so you skip most of the typing. The tool checks it and files it.
- It asks for your name, PAN and date of birth, uses them for that file only, and never saves them.
- It covers salary, interest, family pension, other income and long-term share gains in the new regime. If any income doesn't fit yet, the app says so and makes no file.

**Both years**
- Listed ETFs now count as long-term after 12 months. Tick "listed" when you add the sale.

## 1.1.1 (27 December 2026)

**Tax was shown too high for some people with gains.** It affects new-regime returns where total income is above ₹12 lakh only because of capital gains, crypto or winnings. Other income was between ₹4 lakh and about ₹12.7 lakh. The tax shown could be about ₹62,400 too high, or more with surcharge.

- The ₹12 lakh rebate limit is now tested the way the department's own calculator does it: gains, crypto and winnings are left out.
- The law can also be read the stricter way. When that matters, the app says how much more you could be asked for later.
- If you already used TaxoraX for such a return, open it again and compare the tax with the portal.

## 1.1.0 (20 December 2026)

**Online version**
- TaxoraX now opens at <https://servzik.github.io/TaxoraX/>, with nothing to install.
- The whole tax engine runs inside your browser. Your return and documents are never uploaded.
- Your returns are kept in that browser, encrypted with your passphrase. The app says when they are not backed up yet, and where they are kept.
- Backups move between the online and desktop versions.
- Only one tab can be open at a time, so two tabs can't overwrite each other.
- Scanned PDFs need the desktop version.

**Other**
- Releases are tested and published automatically.

## 1.0.0 (20 December 2026)

First public release.

**Filing**
- Guided questions for ITR-1, ITR-2, ITR-3 and ITR-4, with "Where do I find this?" help for each broker and document.
- Old and new regime compared side by side, with the break-even amount and who can still choose the old regime.
- A line-by-line working of the tax, laid out like a CA's computation.
- "Fill the portal": every value in the portal's order, with copy buttons and ticks.
- Deadlines, late fees and interest (234A, 234B, 234C, 234F), a filing checklist and tax-saving ideas.
- Advance-tax planner.

**Income**
- Salary, HRA, arrears relief (section 89), pension and family pension.
- Freelance and professional work (44ADA or actual profit), small business (44AD) and goods vehicles (44AE).
- Rent and home loans, interest, dividends, winnings and agricultural income.
- Capital gains by total or sale by sale, with grandfathering, indexation, section 50AA, stamp-duty value (50C) and exemptions 54, 54F and 54EC.
- Foreign income, foreign-tax credit and Schedule FA.
- Crypto, intraday and F&O. Losses are set off and carried forward.

**Special cases**
- Tax-audit check and a hand-off file for a chartered accountant.
- Schedule AL above ₹1 crore.
- Non-residents and RNOR, with the residency tests.
- Updated returns (ITR-U).

**Documents**
- Reads Form 16 and AIS PDFs, including password-protected and scanned ones.
- Reads reports from Groww, INDmoney, Lemonn, CoinSwitch and Zerodha. The Zerodha layout has not been tried on a real file.

**Rules**
- FY 2025-26 (AY 2026-27): approved by the developer.
- Tax year 2026-27 (Income-tax Act 2025): provisional, estimates only.

**Privacy**
- Runs only on your computer, with an encrypted vault.
