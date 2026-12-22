# BillWatch

Find subscriptions, price increases and duplicate charges in your bank or card statement. It runs on your own computer and sends your data nowhere.

## Features
- Weekly, biweekly, monthly and yearly recurring charges
- Price increase and ended free trial warnings
- Same-day duplicate charge warnings
- Cancellation email drafts

## Run
Needs Python 3.8 or newer. No packages to install.

    python app.py

Open http://127.0.0.1:8000 and choose `sample_statement.csv` to try it.

## CSV format
A header row with `Date`, `Description` and `Amount` (or `Debit`). Add a header if your bank's export has none.

## Limits
Results are estimates. Check your statement before cancelling or disputing anything.

## Contributing
Pull requests for more bank formats are welcome. Never attach a real statement to an issue.
