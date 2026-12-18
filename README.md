# week1-assessment

Invoice validator lab (`invoice_validator.py`) with deterministic JSON schema/business-rule validation, retry prompt generation, and a stubbed model-correction workflow (no API calls).

## Run

```bash
python invoice_validator.py
```

This runs validation on the built-in `SAMPLES`, demonstrates `validate_with_retries` using a stubbed `model_call`, and executes `run_tests()`.

## What It Validates

`validate(output)` returns a list of `{"field": ..., "reason": ...}` error dictionaries and checks:

- **Top-level type:** Input must be a JSON object (`dict`).
- **Required fields:** `invoice_number`, `invoice_date`, `vendor`, `currency`, `po_number`, `line_items`, `total`.
- **Strings:** `invoice_number` and `vendor` must be strings.
- **Invoice date:** `invoice_date` must be a valid calendar date in `YYYY-MM-DD` format.
- **Currency:** `currency` must be a string and one of `INR`, `USD`, or `EUR`.
- **PO number:** `po_number` must be a string or `null` (`None`).
- **Line items:** `line_items` must be an array of objects, each containing:
  - `description` (string)
  - `qty` (number, `> 0`, excluding booleans)
  - `unit_price` (number, `>= 0`, excluding booleans)
- **Total:** `total` must be a number (excluding booleans) matching the sum of `qty * unit_price` across all line items within a tolerance of `0.01`.

## Retry Workflow

- `build_retry_message(errors)` formats validation errors into a correction prompt without guessing missing values.
- `validate_with_retries(invoice, model_call=call_model, max_retries=2)` validates the initial invoice and performs up to `max_retries` correction attempts, returning:
  - `status`: `"PASS"` if no errors remain, otherwise `"SEND TO HUMAN REVIEW"`
  - `retries_used`: number of model calls attempted
  - `errors`: remaining validation errors
  - `invoice`: latest invoice dictionary
- `call_model(prompt)` is intentionally stubbed to return `None` and can be replaced with a real model integration if needed.

## Built-in Samples & Tests

- `SAMPLES` includes 3 sample invoices (Samples 1 and 3 pass; Sample 2 fails on `total` mismatch: expected `40400.00`, got `44000.00`).
- `run_tests()` verifies all 7 test groups, including the 2-retry limit.
