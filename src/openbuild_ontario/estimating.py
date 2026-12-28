"""Caller-priced estimates and comparable bid scopes, using exact decimal inputs."""

from copy import deepcopy
from decimal import Decimal
from fractions import Fraction
import re

from .results import Envelope, failure
from .units import DimensionError, Unit, parse_measurement


_HOUR = Unit("h", "time", Fraction(1))


def _fields(value: object, names: set[str], label: str) -> None:
    if not isinstance(value, dict) or value.keys() != names:
        raise ValueError(f"Expected {label} fields: {', '.join(sorted(names))}.")


def _currency(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch("[A-Z]{3}", value):
        raise ValueError("Supply currency as three uppercase letters.")
    return value


def _decimal(value: object, field: str, places: int = 2) -> Fraction:
    if type(value) is float:
        value = format(Decimal(str(value)), "f")
    elif type(value) is int:
        value = str(value)
    if not isinstance(value, str) or not re.fullmatch(rf"[0-9]{{1,16}}(?:\.[0-9]{{1,{places}}})?", value):
        raise ValueError(f"Supply nonnegative {field} with up to 16 whole and {places} decimal digits.")
    return Fraction(value)


def _rounded(value: Fraction, scale: int = 100) -> int:
    """Round a nonnegative exact value half up to integer cents or rate units."""
    return (2 * value.numerator * scale + value.denominator) // (2 * value.denominator)


def _money(cents: int) -> str:
    return f"{'-' if cents < 0 else ''}{abs(cents) // 100}.{abs(cents) % 100:02d}"


def _percent(rate: Fraction) -> str:
    scaled = _rounded(rate, 1_000_000)
    return f"{scaled // 1_000_000}.{scaled % 1_000_000:06d}"


def _estimate(inputs):
    _fields(inputs, {"currency", "hours", "hourly_rate", "allowance",
                     "contingency_base", "contingency_percent"}, "estimate")
    currency = _currency(inputs["currency"])
    hours = parse_measurement(inputs["hours"], extra_units=(_HOUR,)).to(_HOUR).value
    labour = _rounded(hours * _decimal(inputs["hourly_rate"], "hourly_rate", 6))
    allowance = _rounded(_decimal(inputs["allowance"], "allowance"))
    bases = {"labour": labour, "allowance": allowance, "subtotal": labour + allowance}
    base = inputs["contingency_base"]
    if not isinstance(base, str) or base not in bases:
        raise ValueError("Choose labour, allowance or subtotal for contingency_base.")
    percent = _decimal(inputs["contingency_percent"], "contingency_percent", 6)
    contingency = _rounded(bases[base] * percent / 100, 1)
    result = {key: _money(value) for key, value in bases.items()}
    result.update(contingency=_money(contingency), cost=_money(bases["subtotal"] + contingency))
    return result, dict.fromkeys(result, currency), [
        "Round hours times hourly rate to cents, half up. Add the fixed allowance once.",
        f"Apply contingency once to {base}, rounded half up to cents. Cost excludes markup.",
    ]


def _price(inputs):
    if ("markup_percent" in inputs) == ("margin_percent" in inputs):
        raise ValueError("Supply exactly one of markup_percent or margin_percent.")
    field = "markup_percent" if "markup_percent" in inputs else "margin_percent"
    _fields(inputs, {"currency", "cost", field}, "pricing")
    currency = _currency(inputs["currency"])
    cost = _decimal(inputs["cost"], "cost")
    if not cost:
        raise ValueError("Supply positive cost. Percentages are undefined at zero cost and price.")
    percent = _decimal(inputs[field], field, 6)
    if field == "markup_percent":
        price = cost * (1 + percent / 100)
    else:
        if percent >= 100:
            raise ValueError("Supply margin_percent below 100.")
        price = cost / (1 - percent / 100)
    profit = price - cost
    cents = _rounded(price)
    margin = _percent(100 * profit / price)
    if margin == "100.000000":
        raise ValueError("Reduce markup_percent. Margin rounds to 100% at six places.")
    result = {
        "cost": _money(_rounded(cost)), "price": _money(cents),
        "profit": _money(cents - _rounded(cost)),
        "markup_percent": _percent(100 * profit / cost),
        "margin_percent": margin,
    }
    units = {"cost": currency, "price": currency, "profit": currency,
             "markup_percent": "%", "margin_percent": "%"}
    return result, units, [
        "Markup uses cost. Margin uses selling price. Both use the unrounded price.",
        "Round price half up to cents before subtracting cost. Show rates half up to six places.",
    ]


def _scope(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch("[a-z][a-z0-9_]{0,63}", value):
        raise ValueError("Supply a lowercase scope ID such as fixture_installation.")
    return value


def _bid(bid, scopes, name):
    _fields(bid, {"currency", "lines"}, name)
    currency = _currency(bid["currency"])
    lines = bid["lines"]
    if not isinstance(lines, list) or len(lines) > len(scopes):
        raise ValueError(f"Supply at most one line per scope in {name}.")
    by_scope = {}
    known = 0
    for line in lines:
        if not isinstance(line, dict):
            raise ValueError(f"Supply line objects in {name}.")
        scope = _scope(line.get("scope"))
        if scope not in scopes or scope in by_scope:
            raise ValueError(f"Unexpected or duplicate scope {scope} in {name}.")
        status = line.get("status")
        fields = {"scope", "status"}
        if status in ("included", "allowance"):
            fields.add("amount")
        elif status == "excluded":
            if "plug" in line:
                fields.add("plug")
        elif status != "unknown":
            raise ValueError(f"Supply included, allowance, excluded or unknown status for {name}.{scope}.")
        _fields(line, fields, f"{name}.{scope}")
        amount = None
        if "amount" in line or "plug" in line:
            field = "plug" if status == "excluded" else "amount"
            cents = _rounded(_decimal(line[field], f"{name}.{scope}.{field}"))
            known += cents
            amount = _money(cents)
        by_scope[scope] = {"status": status, "amount": amount}
    for scope in scopes:
        by_scope.setdefault(scope, {"status": "unknown", "amount": None})
    return currency, known, {"lines": by_scope, "known_total": _money(known)}


def _compare(inputs):
    _fields(inputs, {"scopes", "a", "b"}, "comparison")
    scopes = inputs["scopes"]
    if not isinstance(scopes, list) or not 1 <= len(scopes) <= 100:
        raise ValueError("Supply 1 to 100 required scopes.")
    if len({_scope(scope) for scope in scopes}) != len(scopes):
        raise ValueError("Supply each required scope only once.")
    currency, total_a, a = _bid(inputs["a"], scopes, "a")
    other, total_b, b = _bid(inputs["b"], scopes, "b")
    if currency != other:
        raise ValueError("Supply both bids in the same currency.")
    gaps = [f"{name}.{scope}" for name, bid in (("a", a), ("b", b))
            for scope in scopes if bid["lines"][scope]["amount"] is None]
    result = {"a": a, "b": b, "gaps": gaps,
              "difference": None if gaps else _money(total_b - total_a)}
    return result, dict.fromkeys(("amount", "known_total", "difference"), currency), [
        "Match scope IDs exactly. Sum stated amounts and explicit exclusion plugs once.",
        "Omissions are unknown. Difference is b minus a only when every scope is priced.",
    ]


def estimating(operation: str, inputs: dict[str, object]) -> Envelope:
    calculate = {"cost_estimate": _estimate, "markup_margin": _price, "compare_quotes": _compare}
    try:
        result, units, assumptions = calculate[operation](inputs)
    except DimensionError as exc:
        return failure(operation, "dimension_mismatch", str(exc))
    except ValueError as exc:
        return failure(operation, "invalid_inputs", str(exc))
    return {
        "schema_version": 1,
        "operation": operation,
        "inputs": deepcopy(inputs),
        "result": result,
        "units": units,
        "assumptions": assumptions,
        "provenance": {"source": operation, "version": "1"},
        "warnings": [],
        "error": None,
    }
