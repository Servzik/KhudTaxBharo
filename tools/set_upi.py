"""Set where donations go, or turn them off.

    python tools/set_upi.py name@bank      show the donation message, paying this UPI ID
    python tools/set_upi.py --off          hide it everywhere

It writes ui/support.js with the ID and its QR code together, so the two can never differ.
Everyone who uses the app can see the ID, and UPI apps show them the name on that bank account.
"""
import argparse
import json
import re
from pathlib import Path

from reportlab.graphics.barcode import qrencoder

FILE = Path(__file__).resolve().parents[1] / 'ui' / 'support.js'


def check(upi, allow_phone=False):
    upi = upi.strip()
    if not re.fullmatch(r'[A-Za-z0-9._-]{2,256}@[A-Za-z][A-Za-z0-9]{1,63}', upi):
        raise ValueError('That does not look like a UPI ID. It should look like name@bank.')
    if re.fullmatch(r'(?:91)?[6-9]\d{9}', upi.split('@')[0]) and not allow_phone:
        raise ValueError('This ID contains a phone number, and everyone would see it. Use another ID, or add --allow-phone.')
    return upi


def qr_path(text):
    """The dark squares of a QR code as one SVG path, a run at a time."""
    code = qrencoder.QRCode(None, qrencoder.QRErrorCorrectLevel.M)
    code.addData(text)
    code.make()
    size, path = code.getModuleCount(), []
    for y in range(size):
        x = 0
        while x < size:
            run = 0
            while x + run < size and code.isDark(y, x + run):
                run += 1
            if run:
                path.append(f'M{x} {y}h{run}v1h-{run}z')
            x += run or 1
    return ''.join(path), size


def script(upi):
    link = f'upi://pay?pa={upi}&pn=KhudTaxBharo&tn=KhudTaxBharo&cu=INR' if upi else ''
    qr, size = qr_path(link) if upi else ('', 0)
    config = json.dumps({'upi': upi, 'link': link, 'qr': qr, 'size': size})
    return ("'use strict';\n// Where donations go. Written by tools/set_upi.py, which keeps the ID and the QR code the same: do not edit by hand.\n"
            f'// With no ID, the app shows nothing about donations.\nconst SUPPORT = {config};\n')


def main():
    parser = argparse.ArgumentParser(description='Set the UPI ID for donations, or turn them off')
    parser.add_argument('upi', nargs='?', help='for example name@bank')
    parser.add_argument('--off', action='store_true', help='hide the donation message')
    parser.add_argument('--allow-phone', action='store_true', help='publish an ID that contains a phone number')
    args = parser.parse_args()
    if bool(args.upi) == args.off:
        parser.error('Give a UPI ID, or --off.')
    try:
        upi = '' if args.off else check(args.upi, args.allow_phone)
    except ValueError as problem:
        parser.error(str(problem))
    FILE.write_text(script(upi), encoding='utf-8', newline='\n')
    print(f'Donations go to {upi}. Scan the QR code once and check the name before you publish.' if upi else 'Donations are off.')


if __name__ == '__main__':
    main()
