"""Compare published chart cells without contacting a model."""
import json
from importlib.resources import files
from decimal import Decimal


def compare():
    data = json.loads(files("beatapi_grok_5").joinpath("scores.json").read_text(encoding="utf8"))
    for row in data["rows"]:
        a, b = row[2:]
        row.append(None if None in (a, b) else float(Decimal(str(b)) - Decimal(str(a))))
    data["columns"] = ["benchmark", "delta_unit", "baseline", "preview", "preview_minus_baseline"]
    return data


def main():
    print(json.dumps(compare(), indent=2))


if __name__ == "__main__":
    main()
