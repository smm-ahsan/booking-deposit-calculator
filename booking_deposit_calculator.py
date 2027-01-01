#!/usr/bin/env python3
"""Booking deposit calculator for restaurants, salons and caterers.

Work out how much deposit to take for a booking, the balance still due,
the deposit per guest, and how much of the deposit is refundable if the
customer cancels with a given number of days of notice.

All money maths uses Decimal and is exact to the cent. Standard library
only, no dependencies.
"""

import argparse
import sys
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

CENT = Decimal("0.01")
HUNDRED = Decimal("100")


def money(value):
    """Round a Decimal to the nearest cent, half up."""
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def parse_decimal(text):
    """argparse type: parse a finite Decimal or fail with a clear message."""
    try:
        value = Decimal(text)
    except (InvalidOperation, ValueError):
        raise argparse.ArgumentTypeError(f"not a valid number: {text!r}")
    if not value.is_finite():
        raise argparse.ArgumentTypeError(f"not a finite number: {text!r}")
    return value


def format_money(amount, currency):
    """Format a Decimal amount as e.g. 'EUR 1,250.00'."""
    return f"{currency} {money(amount):,.2f}"


def format_percent(percent):
    """Format a Decimal percent without trailing zeros, e.g. '20' or '12.5'."""
    text = format(Decimal(percent).normalize(), "f")
    return text


@dataclass(frozen=True)
class BookingDeposit:
    total: Decimal
    deposit: Decimal
    balance_due: Decimal
    guests: int
    deposit_per_guest: Decimal
    balance_per_guest: Decimal
    total_per_guest: Decimal
    currency: str
    deposit_percent: Decimal  # effective percent of the total
    full_refund_days: int
    partial_refund_days: int
    partial_refund_percent: Decimal


def validate_policy(full_refund_days, partial_refund_days, partial_refund_percent):
    if full_refund_days < 0 or partial_refund_days < 0:
        raise ValueError("cancellation policy days cannot be negative")
    if partial_refund_days >= full_refund_days:
        raise ValueError(
            "partial-refund days must be less than full-refund days "
            f"({partial_refund_days} is not less than {full_refund_days})"
        )
    if not (Decimal("0") <= partial_refund_percent <= HUNDRED):
        raise ValueError("partial refund percent must be between 0 and 100")


def calculate_booking(
    total,
    deposit_percent=None,
    deposit_fixed=None,
    guests=1,
    currency="EUR",
    full_refund_days=7,
    partial_refund_days=3,
    partial_refund_percent=Decimal("50"),
):
    """Calculate deposit, balance due and per-guest amounts.

    Exactly one of deposit_percent and deposit_fixed must be given.
    Raises ValueError on invalid input.
    """
    total = Decimal(total)
    if total <= 0:
        raise ValueError("total must be greater than zero")
    total = money(total)

    if (deposit_percent is None) == (deposit_fixed is None):
        raise ValueError("give exactly one of deposit percent or deposit fixed")

    if not isinstance(guests, int) or isinstance(guests, bool) or guests < 1:
        raise ValueError("guests must be a whole number of at least 1")

    currency = str(currency).strip().upper()
    if len(currency) != 3 or not currency.isalpha():
        raise ValueError("currency must be a 3-letter code such as EUR, GBP or PKR")

    partial_refund_percent = Decimal(partial_refund_percent)
    validate_policy(full_refund_days, partial_refund_days, partial_refund_percent)

    if deposit_percent is not None:
        deposit_percent = Decimal(deposit_percent)
        if not (Decimal("0") < deposit_percent <= HUNDRED):
            raise ValueError("deposit percent must be greater than 0 and at most 100")
        deposit = money(total * deposit_percent / HUNDRED)
        effective_percent = deposit_percent
    else:
        deposit_fixed = Decimal(deposit_fixed)
        if deposit_fixed <= 0:
            raise ValueError("deposit fixed amount must be greater than zero")
        deposit = money(deposit_fixed)
        if deposit > total:
            raise ValueError("deposit cannot be more than the booking total")
        effective_percent = (deposit / total * HUNDRED).quantize(
            CENT, rounding=ROUND_HALF_UP
        )

    if deposit <= 0:
        raise ValueError("deposit rounds to zero; increase the deposit")

    balance_due = money(total - deposit)

    return BookingDeposit(
        total=total,
        deposit=deposit,
        balance_due=balance_due,
        guests=guests,
        deposit_per_guest=money(deposit / guests),
        balance_per_guest=money(balance_due / guests),
        total_per_guest=money(total / guests),
        currency=currency,
        deposit_percent=effective_percent,
        full_refund_days=full_refund_days,
        partial_refund_days=partial_refund_days,
        partial_refund_percent=partial_refund_percent,
    )


def refund_percent_for_days(cancel_days, full_refund_days=7,
                            partial_refund_days=3,
                            partial_refund_percent=Decimal("50")):
    """Refund percent of the deposit for a cancellation notice period."""
    if cancel_days < 0:
        raise ValueError("cancel days cannot be negative")
    validate_policy(full_refund_days, partial_refund_days,
                    Decimal(partial_refund_percent))
    if cancel_days >= full_refund_days:
        return HUNDRED
    if cancel_days >= partial_refund_days:
        return Decimal(partial_refund_percent)
    return Decimal("0")


def refund_for_days(deposit, cancel_days, full_refund_days=7,
                    partial_refund_days=3,
                    partial_refund_percent=Decimal("50")):
    """Return (refund_percent, refund_amount, amount_kept) for a notice period."""
    deposit = money(Decimal(deposit))
    percent = refund_percent_for_days(
        cancel_days, full_refund_days, partial_refund_days, partial_refund_percent
    )
    refund = money(deposit * percent / HUNDRED)
    kept = money(deposit - refund)
    return percent, refund, kept


def cancellation_tiers(booking):
    """The three policy tiers as (label, percent, refund, kept) rows."""
    tiers = []
    specs = [
        (f"{booking.full_refund_days}+ days before", HUNDRED),
        (
            f"{booking.partial_refund_days}-{booking.full_refund_days - 1} days before",
            booking.partial_refund_percent,
        ),
        (f"Under {booking.partial_refund_days} days before", Decimal("0")),
    ]
    for label, percent in specs:
        refund = money(booking.deposit * percent / HUNDRED)
        tiers.append((label, percent, refund, money(booking.deposit - refund)))
    return tiers


def render(booking, cancel_days=None):
    cur = booking.currency
    lines = [
        "Booking deposit",
        f"Guests: {booking.guests}",
        "",
        f"Booking total: {format_money(booking.total, cur)}",
        f"Deposit due now ({format_percent(booking.deposit_percent)}%): "
        f"{format_money(booking.deposit, cur)}",
        f"Balance due: {format_money(booking.balance_due, cur)}",
        "",
        f"Total per guest: {format_money(booking.total_per_guest, cur)}",
        f"Deposit per guest: {format_money(booking.deposit_per_guest, cur)}",
        f"Balance per guest: {format_money(booking.balance_per_guest, cur)}",
        "",
        "Cancellation policy (refund of deposit):",
    ]
    for label, percent, refund, kept in cancellation_tiers(booking):
        lines.append(
            f"  {label}: {format_percent(percent)}% refund "
            f"({format_money(refund, cur)} back, {format_money(kept, cur)} kept)"
        )
    if cancel_days is not None:
        percent, refund, kept = refund_for_days(
            booking.deposit,
            cancel_days,
            booking.full_refund_days,
            booking.partial_refund_days,
            booking.partial_refund_percent,
        )
        day_word = "day" if cancel_days == 1 else "days"
        lines += [
            "",
            f"If cancelled {cancel_days} {day_word} before: "
            f"{format_percent(percent)}% refund, "
            f"{format_money(refund, cur)} back, {format_money(kept, cur)} kept",
        ]
    return "\n".join(lines)


def build_parser():
    parser = argparse.ArgumentParser(
        description=(
            "Booking deposit calculator for restaurants, salons and caterers: "
            "deposit due now, balance due, deposit per guest and cancellation "
            "refund amounts."
        )
    )
    parser.add_argument("--total", type=parse_decimal, required=True,
                        help="total booking amount, e.g. 850 or 850.50")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--deposit-percent", type=parse_decimal,
                       help="deposit as a percent of the total, e.g. 20")
    group.add_argument("--deposit-fixed", type=parse_decimal,
                       help="deposit as a fixed amount, e.g. 150")
    parser.add_argument("--guests", type=int, default=1,
                        help="number of guests (default: 1)")
    parser.add_argument("--currency", default="EUR",
                        help="3-letter currency code (default: EUR)")
    parser.add_argument("--cancel-days", type=int, default=None,
                        help="days of notice if the customer cancels; "
                             "shows the exact refund for that notice period")
    parser.add_argument("--full-refund-days", type=int, default=7,
                        help="cancel at least this many days before for a "
                             "full deposit refund (default: 7)")
    parser.add_argument("--partial-refund-days", type=int, default=3,
                        help="cancel at least this many days before for a "
                             "partial deposit refund (default: 3)")
    parser.add_argument("--partial-refund-percent", type=parse_decimal,
                        default=Decimal("50"),
                        help="percent of the deposit refunded in the partial "
                             "tier (default: 50)")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.cancel_days is not None and args.cancel_days < 0:
        parser.error("--cancel-days cannot be negative")
    try:
        booking = calculate_booking(
            total=args.total,
            deposit_percent=args.deposit_percent,
            deposit_fixed=args.deposit_fixed,
            guests=args.guests,
            currency=args.currency,
            full_refund_days=args.full_refund_days,
            partial_refund_days=args.partial_refund_days,
            partial_refund_percent=args.partial_refund_percent,
        )
    except ValueError as exc:
        parser.error(str(exc))
    print(render(booking, cancel_days=args.cancel_days))
    return 0


if __name__ == "__main__":
    sys.exit(main())
