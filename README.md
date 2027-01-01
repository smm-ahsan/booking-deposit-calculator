# Booking Deposit Calculator — Restaurant, Salon and Catering Deposit, Balance Due and Cancellation Refund

A small command-line booking deposit calculator written in Python. It works
out how much deposit to take for a booking, the balance still due, the
deposit per guest, and how much of the deposit is refundable if the customer
cancels with different amounts of notice.

Use it for restaurant group bookings, salon and spa appointments, catering
orders, venue hire and any small business that takes a booking deposit to
protect against no-shows and late cancellations.

## What it does

- Calculates the deposit from a percentage of the total (`--deposit-percent`)
  or a fixed deposit amount (`--deposit-fixed`).
- Shows the balance due after the deposit.
- Splits the total, deposit and balance per guest.
- Shows a three-tier cancellation policy: full deposit refund with enough
  notice, a partial refund in the middle tier, and no refund at short notice.
- With `--cancel-days`, shows the exact refund and amount kept for that
  notice period, so you can answer a cancelling customer on the spot.
- The policy tiers are configurable: `--full-refund-days`,
  `--partial-refund-days` and `--partial-refund-percent`.
- Uses decimal arithmetic exact to the cent, so money values never drift
  the way floating-point maths can.
- Validates input: the deposit cannot exceed the total, guests must be at
  least 1, and the currency must be a 3-letter code such as EUR, GBP or PKR.

## Installation

No dependencies. You only need Python 3.

```bash
git clone https://github.com/smm-ahsan/booking-deposit-calculator.git
cd booking-deposit-calculator
python3 booking_deposit_calculator.py --help
```

If you downloaded the files another way, just open the folder and run the
script with `python3` as shown below.

## Usage

### Restaurant group booking: 20% deposit, cancelled 4 days before

```bash
python3 booking_deposit_calculator.py --total 850 --deposit-percent 20 --guests 10 --cancel-days 4
```

Output:

```text
Booking deposit
Guests: 10

Booking total: EUR 850.00
Deposit due now (20%): EUR 170.00
Balance due: EUR 680.00

Total per guest: EUR 85.00
Deposit per guest: EUR 17.00
Balance per guest: EUR 68.00

Cancellation policy (refund of deposit):
  7+ days before: 100% refund (EUR 170.00 back, EUR 0.00 kept)
  3-6 days before: 50% refund (EUR 85.00 back, EUR 85.00 kept)
  Under 3 days before: 0% refund (EUR 0.00 back, EUR 170.00 kept)

If cancelled 4 days before: 50% refund, EUR 85.00 back, EUR 85.00 kept
```

### Fixed deposit with a stricter cancellation policy

A salon or caterer that wants two weeks of notice for a full refund, and
only 25% back in the partial tier:

```bash
python3 booking_deposit_calculator.py --total 600 --deposit-fixed 150 --guests 6 --full-refund-days 14 --partial-refund-days 5 --partial-refund-percent 25
```

Output:

```text
Booking deposit
Guests: 6

Booking total: EUR 600.00
Deposit due now (25%): EUR 150.00
Balance due: EUR 450.00

Total per guest: EUR 100.00
Deposit per guest: EUR 25.00
Balance per guest: EUR 75.00

Cancellation policy (refund of deposit):
  14+ days before: 100% refund (EUR 150.00 back, EUR 0.00 kept)
  5-13 days before: 25% refund (EUR 37.50 back, EUR 112.50 kept)
  Under 5 days before: 0% refund (EUR 0.00 back, EUR 150.00 kept)
```

### Other currencies

```bash
python3 booking_deposit_calculator.py --total 60000 --deposit-fixed 15000 --guests 30 --currency PKR
```

## Options

| Option | Meaning |
| --- | --- |
| `--total` | Total booking amount (required) |
| `--deposit-percent` | Deposit as a percent of the total, e.g. `20` |
| `--deposit-fixed` | Deposit as a fixed amount, e.g. `150` |
| `--guests` | Number of guests (default: 1) |
| `--currency` | 3-letter currency code (default: EUR) |
| `--cancel-days` | Days of notice if the customer cancels |
| `--full-refund-days` | Notice needed for a full deposit refund (default: 7) |
| `--partial-refund-days` | Notice needed for a partial refund (default: 3) |
| `--partial-refund-percent` | Percent refunded in the partial tier (default: 50) |

Exactly one of `--deposit-percent` and `--deposit-fixed` is required.

## Features

- Percent or fixed booking deposit, with the effective percent shown either way
- Balance due and per-guest deposit, balance and total
- Configurable cancellation refund tiers with exact refund amounts
- Exact decimal money maths, rounded half up to the cent
- Clear validation errors instead of silent wrong answers
- Standard library only, single file, runs anywhere Python 3 runs

## Tests

```bash
python3 -m unittest -v
```

## License

MIT. See [LICENSE](LICENSE).

Made by [SMM Ahsan](https://github.com/smm-ahsan), a social media marketing
agency in Malta helping restaurants and small businesses get more bookings.
