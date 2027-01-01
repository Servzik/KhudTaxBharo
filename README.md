<div align="center">

<img src="ui/favicon.svg" width="72" alt="">

# KhudTaxBharo

**File your own Indian income-tax return.**<br>
Plain questions in, portal-ready numbers out. Nothing leaves your device.

### [Open KhudTaxBharo in your browser](https://servzik.github.io/KhudTaxBharo/)

Or download it: [Windows](https://github.com/Servzik/KhudTaxBharo/releases/latest/download/KhudTaxBharo-Windows.zip) · [Mac](https://github.com/Servzik/KhudTaxBharo/releases/latest/download/KhudTaxBharo-Mac.zip) · [Linux](https://github.com/Servzik/KhudTaxBharo/releases/latest/download/KhudTaxBharo-Linux.tar.gz)

[![Tests](https://github.com/Servzik/KhudTaxBharo/actions/workflows/tests.yml/badge.svg)](https://github.com/Servzik/KhudTaxBharo/actions/workflows/tests.yml)
[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL--3.0-256b5b.svg)](LICENSE)
![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-256b5b.svg)

[Why KhudTaxBharo](#why-khudtaxbharo) · [How it works](#how-it-works) · [Get started](#get-started) · [What it covers](#what-it-covers) · [Privacy](#privacy) · [Accuracy](#how-the-numbers-are-checked) · [Developers](#for-developers)

![The KhudTaxBharo home page, working out the tax on a ₹15 lakh salary](docs/images/home.jpg)

</div>

KhudTaxBharo is free, with no account, no ads and no tracking. It works on computers and phones. You can start answering straight away, and set a passphrase only when you want to save.

> [!IMPORTANT]
> KhudTaxBharo is a helper, not a tax adviser. It is not connected to or approved by the Income Tax Department. Compare its figures with the portal before you file, and ask a chartered accountant about anything unusual.

## Why KhudTaxBharo

| | |
|---|---|
| **Any broker's report** | Groww, Zerodha, INDmoney, Lemonn and CoinSwitch files are read straight away. For any other broker, add the Excel or CSV file, check which column is which, and it adds up every sale. If the total doesn't match the file's own, nothing is filled in. |
| **Private by design** | No account, no ads, no tracking. Your papers are read on your own device and your figures never leave it. |
| **Free for everyone** | No paid plan and no locked features. F&O, crypto, foreign shares, freelance and NRI returns are all included. |
| **Shows its working** | Open any line of the tax to see how it was worked out and the rule behind it. |
| **Finds the lower tax the law allows** | It compares the old and new regimes, puts your losses where they save the most, and picks the cheaper of the two methods for each older property you sold. |
| **Explains tax notices** | Open a 143(1) notice to see what the department changed, why, and what to do next. |
| **Tells you when it isn't sure** | Where the law can be read in two ways, it says so and shows what the difference could cost you. Where it can't work something out, it tells you plainly. |
| **Guides you to the finish** | Copy each value in the portal's own order, with the dates, late fees and interest that apply to you. |
| **Ready for the new Act** | The Income-tax Act, 2025 is in, with the new section and form numbers shown beside the old ones. |
| **Open and tested** | All the code is here to read. Over 750 automatic checks run on Windows, Mac and Linux. |

## How it works

<table>
<tr>
<td width="50%" valign="top">
<img src="docs/images/questions.jpg" alt="The salary question, with the tax so far shown beside it">
<h3>1. Your details</h3>
Answer one kind of income at a time, or let it read your Form 16, AIS and any broker's report. <b>Your tax so far</b> updates as you type, and every amount tells you where to find it.
</td>
<td width="50%" valign="top">
<img src="docs/images/estimate.jpg" alt="The estimate, showing a refund and how it was worked out">
<h3>2. Your estimate</h3>
See what you pay or get back, with the working line by line. It compares the old and new regimes, lists what is left to do, and suggests legal ways to save tax.
</td>
</tr>
<tr>
<td width="50%" valign="top">
<img src="docs/images/file-it.jpg" alt="The filing guide, with a copy button beside each portal value">
<h3>3. File it</h3>
Copy each value in the order the portal asks for it, and tick off the steps up to e-verification. Sales from your broker and exchange reports are listed the way the portal wants them. A simple ITR-1 can also be opened in the department's own filing tool, which saves most of the typing.
</td>
<td width="50%" valign="top">
<img src="docs/images/check.jpg" alt="A tax notice explained, with what was filed next to what the department worked out">
<h3>4. Check my return</h3>
Already filed, or got a tax notice? Open your ITR or the 143(1) notice to see what changed, why, and what to do next.
</td>
</tr>
</table>

<p align="center"><sub>All pictures use made-up figures.</sub></p>

**Guides:** [Revise a filed return](https://servzik.github.io/KhudTaxBharo/guides/revise-itr.html) · [143(1) notices](https://servzik.github.io/KhudTaxBharo/guides/tax-notice-143-1.html) · [F&O losses](https://servzik.github.io/KhudTaxBharo/guides/fno-loss-itr.html) · [Freelancers and 44ADA](https://servzik.github.io/KhudTaxBharo/guides/freelancer-44ada.html) · [US shares and Form 67](https://servzik.github.io/KhudTaxBharo/guides/us-shares-form-67.html) · [₹12 lakh rebate with share gains](https://servzik.github.io/KhudTaxBharo/guides/rebate-12-lakh-share-gains.html)

## Get started

### In your browser

Open **<https://servzik.github.io/KhudTaxBharo/>**. There is nothing to install. The first visit downloads about 30 MB, so use Wi-Fi if you can. The tax engine then runs inside your browser, and your return and documents are never uploaded.

### On your computer

1. Install [Python 3.12 or newer](https://www.python.org/downloads/). On Windows, tick **Add python.exe to PATH** while installing.
2. Download KhudTaxBharo, unpack it, and start it:

   | Computer | Download | Start it with |
   |---|---|---|
   | Windows | [KhudTaxBharo-Windows.zip](https://github.com/Servzik/KhudTaxBharo/releases/latest/download/KhudTaxBharo-Windows.zip) | Double-click `Start KhudTaxBharo.cmd` |
   | Mac | [KhudTaxBharo-Mac.zip](https://github.com/Servzik/KhudTaxBharo/releases/latest/download/KhudTaxBharo-Mac.zip) | Double-click `Start KhudTaxBharo.command` |
   | Linux | [KhudTaxBharo-Linux.tar.gz](https://github.com/Servzik/KhudTaxBharo/releases/latest/download/KhudTaxBharo-Linux.tar.gz) | Run `./start-khudtaxbharo.sh` |

3. Wait a few minutes the first time, while it installs what it needs. KhudTaxBharo then opens in your browser. Keep the window that appeared open while you use it, and close it to stop.

<details>
<summary><b>Windows says "protected your PC"</b></summary>

Choose **More info → Run anyway**.

</details>

<details>
<summary><b>Mac blocks the first start</b></summary>

This happens because KhudTaxBharo is not registered with Apple. Close the message, open **System Settings → Privacy & Security**, scroll down and choose **Open Anyway**. You do this once. On older versions of macOS, right-click the file and choose **Open** instead.

</details>

<details>
<summary><b>Linux commands</b></summary>

```bash
tar -xzf KhudTaxBharo-Linux.tar.gz
cd KhudTaxBharo-*/
./start-khudtaxbharo.sh
```

</details>

<details>
<summary><b>Moving to a newer version</b></summary>

Your returns are in the `data` folder inside the KhudTaxBharo folder, so a new download starts empty. In the old version choose **My returns → Download a backup**, then restore that file in the new one.

</details>

### Which one should I use?

| | Browser | Computer |
|---|---|---|
| Set-up | None | Python, then a few minutes |
| Works without internet | No | Yes, after the first start |
| Reads scanned (photo) PDFs | No | Yes |
| Your saved returns are kept | In that browser, encrypted | In a file on your computer, encrypted |
| You lose them if | You clear browsing data. Safari can also delete them after 7 days without a visit | You delete the folder |

Either way, **download a backup** and keep it somewhere safe. A backup from one opens in the other.

## What it covers

| Area | Included |
|---|---|
| **Forms** | ITR-1, ITR-2, ITR-3 and ITR-4 for individuals, and updated returns (ITR-U) |
| **Salary and pension** | HRA, arrears relief (section 89), family pension |
| **Work and business** | Freelance and professional work (44ADA or actual profit), small business (44AD), goods vehicles (44AE) |
| **Property** | Rent, home loans, and sales with indexation and sections 54, 54F and 54EC |
| **Investments** | Shares and mutual funds (with grandfathering), gold, interest and dividends |
| **Foreign** | Foreign shares and dividends, foreign-tax credit, Schedule FA |
| **Trading** | Crypto, intraday and F&O, including losses |
| **Other** | Winnings, agricultural income, Schedule AL, advance-tax plan, NRI and RNOR residency tests, and a tax-audit check with a hand-off file for your CA |

**Files it can read**

| File | Which ones |
|---|---|
| Form 16 and AIS (PDF) | Password-protected ones too, and scanned ones in the computer version |
| Broker and exchange tax reports | Groww, Zerodha, INDmoney, Lemonn and CoinSwitch. For any other, add its Excel or CSV file and match the columns yourself |
| Filed returns and tax notices | ITRs (PDF or JSON) and 143(1) intimations, for **Check my return** |

For anything you type yourself, **Where do I find this?** gives the steps for Groww, Zerodha, INDmoney, Upstox, Angel One, CAMS / KFintech, crypto exchanges, AIS and Form 26AS.

**Years**

| Year | Status |
|---|---|
| **FY 2025–26 (AY 2026–27)** | Supported |
| **Tax year 2026–27** (Income-tax Act 2025) | Ready for estimates, planning and advance tax. 101 of 103 rules are confirmed against the new Act. The other two wait for the department to publish the ITR forms, so figures are marked as a draft until then |

### What it does not do

- **It does not file for you.** You type the values into the portal, or open the ITR-1 file in the department's filing tool. Uploading a file directly needs a software ID that only the department can issue.
- **It is for individuals only.** HUFs, firms and companies are not supported.
- **Some old-regime deductions are missing:** 80DD, 80DDB, 80U, 80GG, 80EE, 80EEA, 80EEB, 80GGA, 80GGC and 80CCH.

<details>
<summary><b>More limits</b></summary>

- The ITR-1 file covers AY 2026–27, the new regime, and returns without rent or dividends.
- Check my return covers AY 2026–27.
- Lower tax-treaty (DTAA) rates for non-residents are not applied.
- Gains of non-residents on shares bought in foreign currency are worked out in rupees only.
- ITR-U interest is an estimate when an earlier return exists.
- The extra tax on share buybacks for promoters and holders of more than 10% is not calculated.
- Unlisted bonds and market-linked debentures are not a separate choice. Their gains are always short-term.

</details>

## Privacy

- **Your figures stay with you.** The computer version only answers to your own computer. The online page is blocked from connecting to any site but its own.
- **Saved returns are locked** with AES-256-GCM encryption, using a key made from your passphrase. **If you forget it, nobody can recover them.**
- **Some details are used once and never saved:** document passwords, and the name, PAN and birth date for the ITR-1 file.
- **Telling us you filed is your choice.** The app links to a short Google form. It opens only when you press the link, and nothing from your return goes with it.
- **Files you export are not locked.** Worksheets and the ITR-1 file can be read by anyone who has them, so store them carefully.

More in [SECURITY.md](SECURITY.md).

## How the numbers are checked

The rules are backed by the Income Tax Department's latest ITR documents: the return forms, the checks it runs on each return, its own tax calculator, and the Income-tax Act, 2025. On top of that:

- The tests include results from the department's calculator, hand-worked cases and randomly generated returns.
- One real ITR-3 matched its 143(1) intimation to the rupee.
- Two made-up ITR-1 files were checked screen by screen in the department's own filing tool.

[docs/VERIFICATION.md](docs/VERIFICATION.md) lists what has been checked independently and what has not.

## For developers

Python and FastAPI do the calculation. The interface is plain JavaScript and CSS with no build step. The online version runs the same Python code in the browser.

`python tools/bootstrap.py` sets everything up and starts the app. After that, run the tests with:

```powershell
.venv\Scripts\python -m pytest -q     # Windows
```

```bash
.venv/bin/python -m pytest -q         # Mac and Linux
```

| Folder | What it holds |
|---|---|
| `engine/` | Tax calculation and planning, using exact decimals |
| `rules/` | Rates, limits and dates for each year, each with its source |
| `parsers/` | Readers for Form 16, AIS, broker reports, filed returns and tax notices |
| `api/` | Local server and the encrypted storage |
| `ui/` | The interface. Colours and sizes live in `ui/theme.css` |
| `web/` | What the online version adds. `tools/build_web.py` builds it |
| `tools/` | Set-up and release scripts |
| `tests/` | Automated tests |

**Guides:** [User guide](docs/MANUAL_GUIDE.md) · [Updating tax rules](docs/UPDATING_RULES.md) · [Design decisions](docs/DECISIONS.md) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## Support KhudTaxBharo

KhudTaxBharo is free, and stays free. If it made filing easier, you can support the work with any amount by UPI: **`taxorax@ibl`**

The app has a QR code under **Support KhudTaxBharo** at the bottom of each page. Your UPI app shows the developer's name before you pay. A donation does not get an 80G deduction.

## License

Copyright © 2026 **[Servzik](https://github.com/Servzik)**, who created and develops KhudTaxBharo. It is free software under the [GNU Affero General Public License v3.0](LICENSE):

- Anyone may use, change and share it, including at work.
- If you share it, or run a changed version that other people use over a network, you must give them your source code under the same license and keep the credit to Servzik.
- It comes with no warranty.

To use it in a closed-source product you need a separate commercial license. Ask [Servzik](https://github.com/Servzik) by opening an issue, without confidential details.

The ITR schemas in `itr_mapping/` belong to the Income Tax Department and are not covered by that license. See [NOTICE.md](NOTICE.md).
