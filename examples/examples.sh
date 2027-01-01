#!/usr/bin/env bash
# Example runs for the booking deposit calculator.
# Run from the repository root: bash examples/examples.sh
set -e
cd "$(dirname "$0")/.."

echo "=== Restaurant group booking, 20% deposit, cancelled 4 days before ==="
python3 booking_deposit_calculator.py --total 850 --deposit-percent 20 --guests 10 --cancel-days 4

echo
echo "=== Fixed deposit, stricter cancellation policy ==="
python3 booking_deposit_calculator.py --total 600 --deposit-fixed 150 --guests 6 --full-refund-days 14 --partial-refund-days 5 --partial-refund-percent 25

echo
echo "=== Catering order in PKR ==="
python3 booking_deposit_calculator.py --total 60000 --deposit-fixed 15000 --guests 30 --currency PKR
