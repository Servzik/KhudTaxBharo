<div align="center">

# TaxoraX

**File your own Indian income-tax return. Plain questions in, portal-ready numbers out, and nothing leaves your device.**

### [Open TaxoraX in your browser →](https://servzik.github.io/TaxoraX/)

or download it for [Windows](https://github.com/Servzik/TaxoraX/releases/latest/download/TaxoraX-Windows.zip) · [Mac](https://github.com/Servzik/TaxoraX/releases/latest/download/TaxoraX-Mac.zip) · [Linux](https://github.com/Servzik/TaxoraX/releases/latest/download/TaxoraX-Linux.tar.gz)

Developed by [Servzik](https://github.com/Servzik)

[![Tests](https://github.com/Servzik/TaxoraX/actions/workflows/tests.yml/badge.svg)](https://github.com/Servzik/TaxoraX/actions/workflows/tests.yml)
[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL--3.0-256b5b.svg)](LICENSE)
![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-256b5b.svg)

![TaxoraX home screen](docs/images/home.jpg)

</div>

With TaxoraX you can:

- **Work out your tax.** Answer questions in everyday language, or let it read your Form 16, AIS and broker reports. It compares the old and new regimes and shows every step of the working.
- **File your return.** It shows exactly what to type on the Income Tax portal, in the portal's own order.
- **Check a return you already filed.** Open your ITR or the department's tax notice to see what changed, why, and what to do.
- **Plan ahead.** See your advance-tax dates and amounts, and legal ways to save tax.

It runs on your own device, in your browser or as a desktop app. There is no account, no cloud and no tracking.

> **Please read:** TaxoraX is a free helper, not a tax adviser, and it is not connected to or approved by the Income Tax Department. Check its figures against the portal before you file, and ask a chartered accountant about anything unusual.

## Get started

### Online

Open **<https://servzik.github.io/TaxoraX/>**. There is nothing to install. The first visit downloads about 30 MB, so use Wi-Fi if you can.

The page brings the whole tax engine into your browser and works there. Your return and documents are **never uploaded**.

### Online or desktop?

| | Online | Desktop |
|---|---|---|
| Install | Nothing | Python 3.12 or newer |
| Where your returns are kept | In that browser, on that device, encrypted | In a file on your computer, encrypted |
| **You lose them if** | You clear browsing data. Safari can also delete them after 7 days without a visit | You delete the folder |
| Scanned (photo) PDFs | No | Yes |
| Works without internet | No | Yes, after setup |

With either one, download an **Encrypted backup** and keep it somewhere safe. A backup from one opens in the other.

### Desktop

First get [Python 3.12 or newer](https://www.python.org/downloads/). On Windows, tick **Add python.exe to PATH** while installing. Then choose your computer:

| [**Windows**](https://github.com/Servzik/TaxoraX/releases/latest/download/TaxoraX-Windows.zip) | [**Mac**](https://github.com/Servzik/TaxoraX/releases/latest/download/TaxoraX-Mac.zip) | [**Linux**](https://github.com/Servzik/TaxoraX/releases/latest/download/TaxoraX-Linux.tar.gz) |
|---|---|---|
| Unzip it and double-click **`Start TaxoraX.cmd`** | Unzip it and double-click **`Start TaxoraX.command`** | Unpack it and run **`./start-taxorax.sh`** |

The first start installs what it needs, which takes a few minutes. TaxoraX then opens in your browser. Keep the window that appeared open while you use it, and close it to stop TaxoraX. After the first start it works without the internet.

#### Windows

If a blue "protected your PC" box appears, choose **More info → Run anyway**.

#### Mac

macOS blocks the first start, because TaxoraX is not registered with Apple. Close that message, open **System Settings → Privacy & Security**, scroll down and choose **Open Anyway**. You do this once. On older versions of macOS, right-click the file and choose **Open** instead.

#### Linux

```bash
tar -xzf TaxoraX-Linux.tar.gz
cd TaxoraX-*/
./start-taxorax.sh
```

#### Updating

Your returns are in the `data` folder inside the TaxoraX folder, so a new download starts empty. Before you switch, save **My returns → Encrypted backup** in the old version, then restore it in the new one.

## How it works

| | |
|---|---|
| **1. Your details** | One kind of income at a time. Every amount has **Where do I find this?**, with steps for Groww, Zerodha, INDmoney, Upstox, Angel One, CAMS / KFintech, crypto exchanges, AIS and Form 26AS. |
| **2. Your estimate** | What you owe or get back, old vs new regime, a line-by-line working, what is left to do, and ways to save tax. |
| **3. File it** | Every value in the order the portal asks for it, with copy buttons, and a checklist through to e-verification. For a simple ITR-1 it can also make a file that opens in the department's own filing tool, which saves most of the typing. |
| **4. Check my return** | After you file, open your ITR or the 143(1) notice. You see what you filed, what the department worked out and the app's own figures side by side, with each difference explained. |

![The tax estimate](docs/images/estimate.jpg)

![Fill the portal](docs/images/file-it.jpg)

![Check my return, explaining a made-up tax notice](docs/images/check.jpg)

The pictures use made-up figures.

## What it covers

**Forms:** ITR-1, ITR-2, ITR-3 and ITR-4 for individuals, and updated returns (ITR-U).

**Income**
- Salary and pension, HRA, arrears relief (section 89), family pension
- Freelance and professional work (44ADA or actual profit), small business (44AD), goods vehicles (44AE)
- Rent and home loans
- Shares, mutual funds, property and gold, with grandfathering, indexation and sections 54, 54F and 54EC
- Foreign shares and dividends, foreign-tax credit and Schedule FA
- Crypto, intraday and F&O, including losses
- Interest, dividends, winnings and agricultural income

**Reads these files on your computer**
- Form 16 and AIS PDFs, including password-protected and scanned ones
- Tax reports from Groww, INDmoney, Lemonn, CoinSwitch and Zerodha
- Filed ITRs (PDF or JSON) and 143(1) tax notices, for **Check my return**

**Also:** advance-tax planner, Schedule AL, tax-audit check with a hand-off file for your CA, and residency tests for NRI and RNOR.

### Years

| Year | Status |
|---|---|
| **FY 2025–26 (AY 2026–27)** | Supported. Rules approved by the developer. |
| **Tax year 2026–27** (Income-tax Act 2025) | Ready for estimates, planning and advance tax. 101 of 103 rules are confirmed against the new Act; the other two wait for the department to publish the ITR forms. Figures are marked as a draft until then. |

### Known limits

- It does not file for you. You type the values into the portal, or open its ITR-1 file in the department's filing tool. Uploading a file directly needs a software ID that only the department can issue.
- The ITR-1 file covers AY 2026–27, the new regime, and returns without rent or dividends.
- Check my return covers AY 2026–27.
- Lower tax-treaty (DTAA) rates for non-residents are not applied.
- ITR-U interest is an estimate when an earlier return exists.
- The extra tax on share buybacks for promoters and holders of more than 10% is not calculated.
- Unlisted bonds and market-linked debentures are not a separate choice. Their gains are always short-term.
- Some old-regime deductions are not covered: 80DD, 80DDB, 80U, 80GG, 80EE, 80EEA, 80EEB, 80GGA, 80GGC and 80CCH.
- Gains of non-residents on shares bought in foreign currency are worked out in rupees only.
- HUFs, firms and companies are not supported.

## Your privacy

- Returns are encrypted with AES-256-GCM, using a key made from your passphrase. The desktop version keeps them in `data/local.vault`. The online version keeps the same encrypted file in your browser's storage.
- The online page is blocked from connecting to any site but its own, so it can't send your details elsewhere in the background.
- **If you forget the passphrase, nobody can recover the file.** Keep a copy from **My returns → Encrypted backup**.
- The desktop version only answers to your own computer (`127.0.0.1`).
- Document passwords, and the name, PAN and birth date for the ITR-1 file, are used once and never saved.
- Exported worksheets and the ITR-1 file are normal, readable files. Store them carefully.

More in [SECURITY.md](SECURITY.md).

## How the numbers are checked

The rules are backed by the Income Tax Department's latest ITR documents: the return forms, the checks it runs on each return, its own tax calculator, and the Income-tax Act, 2025.

The test suite includes results from the department's own calculator, hand-worked cases and randomly generated returns. One real ITR-3 was also matched to its 143(1) intimation, to the rupee, and two made-up ITR-1 files were checked screen by screen in the department's own filing tool. GitHub runs the tests on Windows, Mac and Linux. [docs/VERIFICATION.md](docs/VERIFICATION.md) lists what has been checked independently and what has not.

## For developers

Start it once with the starter for your system, or `python tools/bootstrap.py`. Then run the tests:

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
| `api/` | Local FastAPI server and the encrypted vault |
| `ui/` | The interface: plain JavaScript and CSS, no build step |
| `web/` | What the online version adds. `tools/build_web.py` builds it |
| `tools/` | The starter's setup script, and the scripts that pack each release |
| `tests/` | Automated tests |

- [User guide](docs/MANUAL_GUIDE.md)
- [Updating tax rules and adding a year](docs/UPDATING_RULES.md)
- [Design decisions](docs/DECISIONS.md)
- [Contributing](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)

## License and credits

Copyright © 2026 **[Servzik](https://github.com/Servzik)**, who created and develops TaxoraX.

It is free software under the [GNU Affero General Public License v3.0](LICENSE). In short:

- Anyone may use, change and share it, including at work.
- If you share it, or run a changed version that other people use over a network, you must give them your source code under the same license and keep the credit to Servzik.
- It comes with no warranty.

**Want to use it in a closed-source product?** That needs a separate commercial license. Ask [Servzik](https://github.com/Servzik) by opening an issue, without confidential details.

The ITR schemas in `itr_mapping/` belong to the Income Tax Department and are not covered by that license. See [NOTICE.md](NOTICE.md).
