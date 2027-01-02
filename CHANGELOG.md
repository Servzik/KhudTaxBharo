# Changelog

## Unreleased

**A new look: stamp paper**
- The whole app now looks like the paper its stamp logo is printed on: fine wavy lines, woven borders, engraved rings and a tax slip with punched edges.
- It is printed in five inks that melt into each other, like a banknote, and each step has its own.
- Your refund or tax to pay is larger, and is the one thing on the page with the full border.
- Every question, button and figure is where it was.
- The links at the foot of the page have symbols. The one to the desktop version is gone from there; the downloads are still on GitHub.

**It moves when you do**
- Type an amount and a coin flies to your tax slip, where the figures roll to their new value.
- The rings are still until your mouse is over them. Then their inks light up and turn gently with it, like a banknote tilted to the light. On a phone they answer as you scroll.
- Each step has a small picture that acts out what the step is about, then rests.
- Your refund counts up, and when you have e-verified, your stamp comes down in a shower of marigold petals.
- If your device asks for less motion, nothing moves.

**The tax always follows what you type**
- Fixed: adding zeros to an amount that had commas, such as 12,00,000, left the old tax on the slip.
- If an amount can't be used yet, the old figures fade and the slip says why.
- Very large amounts fit their boxes, also on a phone. It works up to ₹99,99,999 crore. From ₹100 crore, it asks you to check the number of zeros.

**Easier to read**
- Lists and tables on the **Check my return** page are on plain sheets, so they are easier to read.
- Small phones: nothing is wider than the screen, and the document list uses the full width.

**The online version opens much faster**
- The home page is there at once. You can read it and type while the tax engine downloads behind it, and anything you press early is done as soon as it can be.
- The first visit downloads about 15 MB instead of 22. The document readers, the encryption and the PDF writer arrive in the background.
- If a part can't be downloaded, it says so, and you can try again without losing anything.
- If a piece of the page is lost on a weak connection, it loads again by itself. Before, it looked ready but no button worked.

## 1.3.1

**Easier to understand**
- The **?** beside each line of the calculation now explains it in plain words, with the sum for both regimes side by side and a link to the law.
- The lines have simpler names, such as **Tax for the year** and **Left to pay, or refund**.

**Your passphrase**
- One passphrase opens all your saved returns, and the app now says so.
- When you delete your last return, the passphrase goes with it.

**New address**
- The online version is now at <https://khudtaxbharo.github.io/>.

## 1.3.0

**A new name and look: KhudTaxBharo**
- TaxoraX is now **KhudTaxBharo**, “do your own tax” in Hindi. Another app was already called TaxoraX.
- A new hand-drawn logo and app icon: a stamp with a rupee that turns into a tick.
- After you e-verify, you get a “Filed by me” stamp to keep or share.
- Returns and backups saved under the old name open as before.

**Guides**
- Six short guides on the website: revising a return, 143(1) notices, F&O losses, freelancers, US shares, and the ₹12 lakh rebate with share gains.

**Any broker's report**
- Add an Excel or CSV file from any broker. If KhudTaxBharo doesn't know the layout, it shows the columns with its best guess. You check them, and it adds up the sales.
- Works for shares and equity funds, F&O, intraday, crypto and dividends.
- It works out short and long term from the dates, and leaves out sales from another year.
- If a row can't be read, or the total doesn't match the file's own, nothing is ticked and it says why.

## 1.2.0

**A new design**
- Start answering straight away. You set a passphrase only when you choose to save.
- **Your tax so far** sits beside the questions and updates as you type.
- The first page works out the tax on a salary before you start anything.
- **File it** opens one step at a time, with the portal's values inside the step that needs them.
- Choices are shown in full instead of in drop-down lists.
- A shared link now shows a cover picture and says plainly what TaxoraX does.
- A new home page, larger text, stronger contrast and bigger buttons on phones.
- If TaxoraX helped, you can support it by UPI. The app asks once, after you e-verify, and "No thanks" hides it. A small link stays at the bottom of the page.
- Filed with TaxoraX? You can say so in a short Google form. The app asks once, after you e-verify, and "No thanks" hides it. Nothing from your return goes with it.

**Easier to use**
- Amount boxes add up for you. Type `1,05,000 + 2,800` or `12,000 x 12`, or use the **× 12** and **Add another amount** buttons under the box.
- Problems show next to the box: letters in an amount, an empty box, or more tax deducted than you earned. The bar with the Continue button says it too.
- Nothing looks answered before you answer it.
- If you leave out bank interest, the app asks once. Most people have some.
- Continue goes straight to the next question still open.
- Crypto has its own question, apart from intraday and F&O.
- When you change an answer in a finished return, you go straight to the new estimate. It shows the figure before the change, and one press confirms it.
- Your estimate names your ITR form and why it is that one. A late fee comes with its reason.
- Until you enter the tax already deducted, you see "Tax for the year" and not a large amount "to pay".
- For a late return, the app says that rent, PPF and health insurance do not change your tax, and does not ask for them.
- If you enter rent without HRA, the app says the rent does not count and what is missing.
- **File it** lists the papers to have open before you start, and has a link straight to the values to copy.
- A tax notice shows the date to pay by and, if that has passed, about how much it is today. The made-up notice says that it is made up.
- The name of the person is shown on every page of a saved return.
- The app says plainly that software and IT work can use the 50% method.
- If you set aside income that had tax deducted, the app reminds you to check that tax.
- Locking hides your figures at once, and also clears a tax notice you had checked.
- Amounts read from a document can be taken out again in one press.
- My returns can rename and delete a return, and explains how to use a backup.
- A return you have not filed yet is worked out as of today. You no longer set the date yourself.
- To-do items and help texts are in plainer words. Your own pension is asked with salary.
- A new finished example of a salaried person.

**File it: the lines behind your totals**
- When TaxoraX has read your broker or exchange report, **File it** lists what the portal asks for behind each total. Press a figure to copy it.
- Crypto: one line for each sale, with the dates, cost and sale value.
- Shares: the total sale value and cost. In Schedule 112A, shares bought after 31 January 2018 go in as one line, with the fixed words the form wants. Only shares bought earlier need a line each. The app used to say that every share needs one.
- When in the year you made the gains, which the return also asks for.
- If the lines do not add up to the total you entered, the app says how much is missing.
- Freelancers and small businesses can note their cash, unpaid bills and other figures for 31 March, and copy them later. They change no tax and are not needed to finish.

**Fixed**
- An amount you had typed was lost if you pressed Save or Lock before Continue.
- The payment step could show a minus amount of tax to pay.
- On a phone, the message about a mistake could be hidden behind the bar at the bottom, or below a pop-up's visible part.
- Pressing Continue right after typing could do nothing, because the button moved.
- The idea about NPS paid by your employer assumed more than the limit allows, so it promised too large a saving.
- "Locked after 15 minutes" could appear right after you saved.
- The filing step for professionals under 44ADA could show a lower profit than the list to copy from.
- The old regime was offered to people filing late, who cannot choose it.
- The estimate could leave out the late-filing fee that **File it** included, so the two showed different amounts. They now always agree.
- **Final checks** could stay unfinished after every question was answered.
- Choosing nine or more kinds of income gave an "Invalid input" error.

**Tax rules checked against the department's latest ITR documents, and corrected**

Tax that was shown too high:
- An F&O or business loss now reduces share and property gains too, not only interest and rent. A home-loan loss does the same in the old regime.
- Short-term losses go where they save the most, instead of always against slab-rate gains first.
- Surcharge no longer jumps to 25% or 37% because of share gains or dividends alone.
- With two or more properties sold, each one gets the cheaper of 12.5% and 20% with indexation.
- Health insurance: the ₹50,000 limit applies when someone in the family is 60 or older.
- Listed bonds are long-term after 12 months.
- Tax you paid before filing now stops the interest from that month on.

Tax that was shown too low:
- Surcharge with farm income just above ₹50 lakh, ₹1 crore or ₹2 crore.
- Credit for US tax when you also had foreign share gains.
- Salary-arrears relief when one year was entered in two rows.
- Shares sold outside the stock exchange no longer use their 31 January 2018 value.
- Non-residents' Indian dividends are taxed at a flat 20%. The slab rates used before could be too low or too high.

Advice that was wrong or missing:
- Audit cases have until 21 November 2026 to file, and the audit report until 21 October. The department extended both dates.
- Revising a filed return: the app now shows the 31 March 2027 date. It used to say only an updated return was left. Choosing "Already filed" with "Revised" no longer fails.
- A revised or updated return keeps the regime of the first return, and an earlier Form 10-IEA still counts.
- Anyone with a shop, trucks, F&O or intraday trades is told to file Form 10-IEA for the old regime.
- A listed professional who declares less than half of receipts as profit is told an audit is needed.
- Seniors with a shop or trucks, and non-resident seniors, are told to pay advance tax.
- After 31 December, a refund is no longer promised. The app explains how to ask for the delay to be excused.
- Late filers are no longer told to use losses they cannot carry forward.
- Check my return says so when the app agrees with you and not with the department, and points to a rectification.
- Form 67 can still be filed after the return, until 31 March 2027.
- Non-residents cannot use 44AD or 44ADA, and the app now says so.
- House-property losses from earlier years can be entered.

**Tax year 2026–27, the first under the Income-tax Act, 2025**
- 101 of 103 rules are now confirmed against the new Act and Rules. The other two wait for the ITR forms, so figures stay marked as a draft.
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
- FY 2025-26 (AY 2026-27): supported.
- Tax year 2026-27 (Income-tax Act 2025): provisional, estimates only.

**Privacy**
- Runs only on your computer, with an encrypted vault.
