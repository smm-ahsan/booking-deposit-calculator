#!/usr/bin/env python3
"""Tests for booking_deposit_calculator. Run: python3 -m unittest -v"""

import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal

from booking_deposit_calculator import (
    calculate_booking,
    cancellation_tiers,
    format_money,
    main,
    refund_for_days,
    refund_percent_for_days,
)


class TestDepositCalculation(unittest.TestCase):
    def test_percent_deposit_and_balance(self):
        b = calculate_booking(total=Decimal("850"), deposit_percent=Decimal("20"),
                              guests=10)
        self.assertEqual(b.deposit, Decimal("170.00"))
        self.assertEqual(b.balance_due, Decimal("680.00"))
        self.assertEqual(b.deposit_percent, Decimal("20"))

    def test_fixed_deposit_and_effective_percent(self):
        b = calculate_booking(total=Decimal("600"), deposit_fixed=Decimal("150"),
                              guests=6)
        self.assertEqual(b.deposit, Decimal("150.00"))
        self.assertEqual(b.balance_due, Decimal("450.00"))
        self.assertEqual(b.deposit_percent, Decimal("25.00"))

    def test_per_guest_amounts(self):
        b = calculate_booking(total=Decimal("850"), deposit_percent=Decimal("20"),
                              guests=10)
        self.assertEqual(b.total_per_guest, Decimal("85.00"))
        self.assertEqual(b.deposit_per_guest, Decimal("17.00"))
        self.assertEqual(b.balance_per_guest, Decimal("68.00"))

    def test_money_rounds_half_up_to_cent(self):
        # 10% of 99.95 = 9.995 -> 10.00 (half up, Decimal exact, no float error)
        b = calculate_booking(total=Decimal("99.95"), deposit_percent=Decimal("10"))
        self.assertEqual(b.deposit, Decimal("10.00"))
        self.assertEqual(b.balance_due, Decimal("89.95"))

    def test_full_deposit_leaves_zero_balance(self):
        b = calculate_booking(total=Decimal("200"), deposit_percent=Decimal("100"))
        self.assertEqual(b.deposit, Decimal("200.00"))
        self.assertEqual(b.balance_due, Decimal("0.00"))

    def test_currency_normalised_and_formatted(self):
        b = calculate_booking(total=Decimal("1250"), deposit_fixed=Decimal("250"),
                              currency="eur")
        self.assertEqual(b.currency, "EUR")
        self.assertEqual(format_money(b.deposit, b.currency), "EUR 250.00")
        self.assertEqual(format_money(Decimal("1250"), "EUR"), "EUR 1,250.00")


class TestCancellationPolicy(unittest.TestCase):
    def test_default_tier_boundaries(self):
        self.assertEqual(refund_percent_for_days(7), Decimal("100"))
        self.assertEqual(refund_percent_for_days(30), Decimal("100"))
        self.assertEqual(refund_percent_for_days(6), Decimal("50"))
        self.assertEqual(refund_percent_for_days(3), Decimal("50"))
        self.assertEqual(refund_percent_for_days(2), Decimal("0"))
        self.assertEqual(refund_percent_for_days(0), Decimal("0"))

    def test_refund_amounts(self):
        percent, refund, kept = refund_for_days(Decimal("170"), 4)
        self.assertEqual(percent, Decimal("50"))
        self.assertEqual(refund, Decimal("85.00"))
        self.assertEqual(kept, Decimal("85.00"))
        percent, refund, kept = refund_for_days(Decimal("170"), 1)
        self.assertEqual((refund, kept), (Decimal("0.00"), Decimal("170.00")))

    def test_custom_policy_tiers(self):
        percent, refund, kept = refund_for_days(
            Decimal("300"), 10,
            full_refund_days=14, partial_refund_days=5,
            partial_refund_percent=Decimal("25"),
        )
        self.assertEqual(percent, Decimal("25"))
        self.assertEqual(refund, Decimal("75.00"))
        self.assertEqual(kept, Decimal("225.00"))

    def test_cancellation_tiers_rows(self):
        b = calculate_booking(total=Decimal("850"), deposit_percent=Decimal("20"),
                              guests=10)
        tiers = cancellation_tiers(b)
        self.assertEqual(len(tiers), 3)
        self.assertEqual(tiers[0][2], Decimal("170.00"))  # full refund
        self.assertEqual(tiers[1][2], Decimal("85.00"))   # 50% refund
        self.assertEqual(tiers[2][2], Decimal("0.00"))    # no refund


class TestValidation(unittest.TestCase):
    def test_both_or_neither_deposit_rejected(self):
        with self.assertRaises(ValueError):
            calculate_booking(total=Decimal("100"))
        with self.assertRaises(ValueError):
            calculate_booking(total=Decimal("100"),
                              deposit_percent=Decimal("20"),
                              deposit_fixed=Decimal("20"))

    def test_invalid_total_and_guests(self):
        with self.assertRaises(ValueError):
            calculate_booking(total=Decimal("0"), deposit_percent=Decimal("20"))
        with self.assertRaises(ValueError):
            calculate_booking(total=Decimal("100"), deposit_percent=Decimal("20"),
                              guests=0)

    def test_deposit_out_of_range(self):
        with self.assertRaises(ValueError):
            calculate_booking(total=Decimal("100"), deposit_percent=Decimal("101"))
        with self.assertRaises(ValueError):
            calculate_booking(total=Decimal("100"), deposit_fixed=Decimal("150"))
        with self.assertRaises(ValueError):
            calculate_booking(total=Decimal("100"), deposit_fixed=Decimal("0"))

    def test_invalid_currency_and_policy(self):
        with self.assertRaises(ValueError):
            calculate_booking(total=Decimal("100"), deposit_percent=Decimal("20"),
                              currency="EURO")
        with self.assertRaises(ValueError):
            calculate_booking(total=Decimal("100"), deposit_percent=Decimal("20"),
                              full_refund_days=3, partial_refund_days=7)
        with self.assertRaises(ValueError):
            refund_percent_for_days(-1)


class TestCli(unittest.TestCase):
    def test_cli_percent_with_cancel_days(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["--total", "850", "--deposit-percent", "20",
                         "--guests", "10", "--cancel-days", "4"])
        text = out.getvalue()
        self.assertEqual(code, 0)
        self.assertIn("Deposit due now (20%): EUR 170.00", text)
        self.assertIn("Balance due: EUR 680.00", text)
        self.assertIn("Deposit per guest: EUR 17.00", text)
        self.assertIn("If cancelled 4 days before: 50% refund", text)

    def test_cli_fixed_deposit_other_currency(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["--total", "60000", "--deposit-fixed", "15000",
                         "--guests", "30", "--currency", "PKR"])
        text = out.getvalue()
        self.assertEqual(code, 0)
        self.assertIn("Deposit due now (25%): PKR 15,000.00", text)
        self.assertIn("Balance due: PKR 45,000.00", text)

    def test_cli_rejects_both_deposit_flags(self):
        with redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                main(["--total", "100", "--deposit-percent", "20",
                      "--deposit-fixed", "20"])


if __name__ == "__main__":
    unittest.main()
