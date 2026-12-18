"""
Invoice validator lab — no API calls.

Run:
    python invoice_validator.py

The model call is intentionally stubbed. Replace call_model(prompt) with your
own model integration if you later want automatic corrections.
"""
import json
import re
from datetime import date
from typing import Any

ALLOWED_CURRENCIES = {"INR", "USD", "EUR"}
TOLERANCE = 0.01


def add_error(errors, field, reason):
    errors.append({"field": field, "reason": reason})


def validate(output: Any) -> list[dict]:
    """Return validation errors as {'field': ..., 'reason': ...} dictionaries."""
    errors = []
    if not isinstance(output, dict):
        return [{"field": "$", "reason": "must be a JSON object"}]

    required = [
        "invoice_number", "invoice_date", "vendor", "currency",
        "po_number", "line_items", "total"
    ]
    for field in required:
        if field not in output:
            add_error(errors, field, "is required")

    # Stop checks that depend on missing or incorrectly typed parent fields.
    for field in ("invoice_number", "vendor"):
        if field in output and not isinstance(output[field], str):
            add_error(errors, field, "must be a string")

    if "invoice_date" in output:
        value = output["invoice_date"]
        if not isinstance(value, str):
            add_error(errors, "invoice_date", "must be a string in YYYY-MM-DD format")
        elif not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            add_error(errors, "invoice_date", "must use YYYY-MM-DD format")
        else:
            try:
                date.fromisoformat(value)
            except ValueError:
                add_error(errors, "invoice_date", "must be a valid calendar date")

    if "currency" in output:
        if not isinstance(output["currency"], str):
            add_error(errors, "currency", "must be a string")
        elif output["currency"] not in ALLOWED_CURRENCIES:
            add_error(errors, "currency", "must be one of INR, USD or EUR")

    if "po_number" in output and output["po_number"] is not None:
        if not isinstance(output["po_number"], str):
            add_error(errors, "po_number", "must be a string or null")

    items = output.get("line_items")
    valid_items = isinstance(items, list)
    if "line_items" in output and not valid_items:
        add_error(errors, "line_items", "must be an array")

    calculated_total = 0.0
    if valid_items:
        for index, item in enumerate(items):
            prefix = f"line_items[{index}]"
            if not isinstance(item, dict):
                add_error(errors, prefix, "must be an object")
                continue

            for field in ("description", "qty", "unit_price"):
                if field not in item:
                    add_error(errors, f"{prefix}.{field}", "is required")

            if "description" in item and not isinstance(item["description"], str):
                add_error(errors, f"{prefix}.description", "must be a string")

            qty_ok = (
                "qty" in item
                and isinstance(item["qty"], (int, float))
                and not isinstance(item["qty"], bool)
            )
            price_ok = (
                "unit_price" in item
                and isinstance(item["unit_price"], (int, float))
                and not isinstance(item["unit_price"], bool)
            )

            if "qty" in item and not qty_ok:
                add_error(errors, f"{prefix}.qty", "must be a number")
            elif qty_ok and item["qty"] <= 0:
                add_error(errors, f"{prefix}.qty", "must be greater than 0")

            if "unit_price" in item and not price_ok:
                add_error(errors, f"{prefix}.unit_price", "must be a number")
            elif price_ok and item["unit_price"] < 0:
                add_error(errors, f"{prefix}.unit_price", "must be greater than or equal to 0")

            if qty_ok and price_ok:
                calculated_total += item["qty"] * item["unit_price"]

    total_ok = (
        "total" in output
        and isinstance(output["total"], (int, float))
        and not isinstance(output["total"], bool)
    )
    if "total" in output and not total_ok:
        add_error(errors, "total", "must be a number")

    # Only compare when every line item has usable numeric values.
    if valid_items and total_ok:
        all_lines_numeric = all(
            isinstance(item, dict)
            and isinstance(item.get("qty"), (int, float)) and not isinstance(item.get("qty"), bool)
            and isinstance(item.get("unit_price"), (int, float)) and not isinstance(item.get("unit_price"), bool)
            for item in items
        )
        if all_lines_numeric and abs(calculated_total - output["total"]) > TOLERANCE:
            add_error(
                errors, "total",
                f"does not match sum of qty x unit_price "
                f"(expected {calculated_total:.2f}, got {output['total']:.2f})"
            )

    return errors


def build_retry_message(errors: list[dict]) -> str:
    lines = [
        "Please correct the invoice JSON using the original invoice.",
        "Fix every validation issue listed below. Do not guess missing values.",
        "Return only the corrected JSON object."
    ]
    for error in errors:
        lines.append(f"- {error['field']}: {error['reason']}")
    return "\n".join(lines)


def call_model(prompt: str):
    """Stub only: no API/network calls. Replace with a real model call if needed."""
    return None


def validate_with_retries(invoice: dict, model_call=call_model, max_retries=2):
    """Initial validation plus at most max_retries correction attempts."""
    current = invoice
    errors = validate(current)
    retries_used = 0

    while errors and retries_used < max_retries:
        prompt = build_retry_message(errors) + "\n\nCurrent JSON:\n" + json.dumps(current)
        corrected = model_call(prompt)
        retries_used += 1
        if corrected is None:
            break
        if isinstance(corrected, str):
            try:
                corrected = json.loads(corrected)
            except json.JSONDecodeError:
                errors = [{"field": "$", "reason": "model response was not valid JSON"}]
                continue
        current = corrected
        errors = validate(current)

    status = "PASS" if not errors else "SEND TO HUMAN REVIEW"
    return {"status": status, "retries_used": retries_used, "errors": errors, "invoice": current}


SAMPLES = [
    {
        "invoice_number": "INV-3879",
        "invoice_date": "2026-12-09",
        "vendor": "Patel Packaging",
        "currency": "EUR",
        "po_number": "PO-68",
        "line_items": [
            {"description": "Toner", "qty": 2, "unit_price": 1450},
            {"description": "Licence", "qty": 5, "unit_price": 1200},
        ],
        "total": 8900,
    },
    {
        "invoice_number": "INV-6434",
        "invoice_date": "2026-12-04",
        "vendor": "Kaveri Foods",
        "currency": "INR",
        "po_number": "PO-10",
        "line_items": [
            {"description": "Licence", "qty": 1, "unit_price": 1200},
            {"description": "Monitor", "qty": 4, "unit_price": 9800},
        ],
        "total": 44000,
    },
    {
        "invoice_number": "INV-5961",
        "invoice_date": "2026-12-03",
        "vendor": "Patel Packaging",
        "currency": "INR",
        # po_number is explicitly null because it was not supplied in the sample.
        "po_number": None,
        "line_items": [
            {"description": "Cable", "qty": 5, "unit_price": 250},
            {"description": "Router", "qty": 5, "unit_price": 3500},
            {"description": "Monitor", "qty": 1, "unit_price": 9800},
        ],
        "total": 28550,
    },
]


def run_tests():
    assert validate(SAMPLES[0]) == []
    assert len(validate(SAMPLES[1])) == 1
    assert validate(SAMPLES[1])[0]["field"] == "total"
    assert validate(SAMPLES[2]) == []

    bad = dict(SAMPLES[0])
    bad["po_number"] = 123
    assert any(e["field"] == "po_number" for e in validate(bad))

    bad = dict(SAMPLES[0])
    bad["line_items"] = [{"description": "X", "qty": 0, "unit_price": -1}]
    fields = {e["field"] for e in validate(bad)}
    assert "line_items[0].qty" in fields
    assert "line_items[0].unit_price" in fields

    bad = dict(SAMPLES[0])
    bad["invoice_date"] = "09/12/2026"
    assert any(e["field"] == "invoice_date" for e in validate(bad))

    # A deterministic fake model returns the same invalid invoice each time.
    # This verifies that the loop stops after exactly two retries.
    result = validate_with_retries(
        SAMPLES[1], model_call=lambda prompt: SAMPLES[1], max_retries=2
    )
    assert result["retries_used"] == 2
    assert result["status"] == "SEND TO HUMAN REVIEW"
    return "All 7 test groups passed, including the two-retry limit."


if __name__ == "__main__":
    print("VALIDATION RESULTS")
    for i, sample in enumerate(SAMPLES, 1):
        errors = validate(sample)
        print(f"Sample {i}: {'PASS' if not errors else 'FAIL'}")
        print(json.dumps(errors, indent=2))
    print("\nRETRY WORKFLOW (stubbed model call)")
    workflow = validate_with_retries(
        SAMPLES[1], model_call=lambda prompt: SAMPLES[1], max_retries=2
    )
    print(json.dumps({
        "status": workflow["status"],
        "retries_used": workflow["retries_used"],
        "errors": workflow["errors"]
    }, indent=2))
    print("\nTESTS")
    print(run_tests())
