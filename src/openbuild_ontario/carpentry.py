"""Material quantities from supplied dimensions, spacing and stock."""

from dataclasses import dataclass, field
from fractions import Fraction
from math import ceil

from .estimates import estimate_number, positive
from .results import Envelope, failure
from .roofing import roof_area
from .units import DimensionError, Quantity, UNITS, parse_measurement


def _board_feet(inputs):
    if inputs.keys() != {"thickness", "width", "length"}:
        raise ValueError("Supply actual thickness, width and length.")
    volume = Fraction(1)
    for key in ("thickness", "width", "length"):
        volume *= positive(inputs[key]).to(UNITS["in"]).value
    feet = Quantity(volume, UNITS["in3"]).to(UNITS["bf"])
    return {"board_feet": estimate_number(feet.value)}, {"board_feet": "bf"}, [
        "One rectangular board with actual dimensions. 1 bf = 144 in3.",
    ]


def _member_count(inputs):
    if inputs.keys() != {"span", "spacing"}:
        raise ValueError("Supply span and spacing.")
    span = positive(inputs["span"]).to(UNITS["m"]).value
    spacing = positive(inputs["spacing"]).to(UNITS["m"]).value
    return {"positions": ceil(span / spacing) + 1}, {"positions": "1"}, [
        "Include both ends. Use supplied spacing with a shorter final interval if needed.",
        "No spacing or sizing recommendation.",
    ]


@dataclass
class _Board:
    remaining: Fraction
    loss: Fraction = Fraction()
    pieces: list[Fraction] = field(default_factory=list)

    def take(self, piece: Fraction, kerf: Fraction) -> bool:
        loss = 0 if piece == self.remaining else kerf
        if piece + loss > self.remaining:
            return False
        self.remaining -= piece + loss
        self.loss += loss
        self.pieces.append(piece)
        return True

    def record(self):
        return {
            "pieces": [str(piece) for piece in self.pieces],
            "kerf_loss": str(self.loss), "offcut": str(self.remaining),
        }


def _cut_list(inputs):
    if inputs.keys() != {"stock_length", "kerf", "pieces"}:
        raise ValueError("Supply stock_length, kerf and pieces.")
    pieces = inputs["pieces"]
    if not isinstance(pieces, list) or not 1 <= len(pieces) <= 100:
        raise ValueError("Supply 1 to 100 pieces, repeating each length as needed.")
    # Bound the denominator of a summed offcut even for coprime piece denominators.
    for text in [inputs["stock_length"], inputs["kerf"], *pieces]:
        if not isinstance(text, str) or len(text) > 32:
            raise ValueError("Use cut measurements of at most 32 characters.")
    stock = positive(inputs["stock_length"])
    stock.to(UNITS["m"])
    kerf = parse_measurement(inputs["kerf"]).to(stock.unit).value
    lengths = [positive(piece).to(stock.unit).value for piece in pieces]
    boards: list[_Board] = []
    for length in sorted(lengths, reverse=True):
        if any(board.take(length, kerf) for board in boards):
            continue
        board = _Board(stock.value)
        if not board.take(length, kerf):
            raise ValueError("A piece cannot fit the supplied stock with the required kerf.")
        boards.append(board)
    result = {"stock_count": len(boards), "boards": [board.record() for board in boards]}
    return result, {"stock_count": "1", "boards": stock.unit.symbol}, [
        "Identical stock. First fit in descending length order, with no optimality guarantee.",
        "Charge one full kerf per piece unless it consumes the exact remainder.",
    ]


_CALCULATIONS = {
    "board_feet": _board_feet, "member_count": _member_count,
    "cut_list": _cut_list, "roof_area": roof_area,
}


def materials(operation: str, inputs: dict[str, object]) -> Envelope:
    try:
        result, units, assumptions = _CALCULATIONS[operation](inputs)
    except DimensionError as exc:
        return failure(operation, "dimension_mismatch", str(exc))
    except ValueError as exc:
        return failure(operation, "invalid_inputs", str(exc))
    normalized = {
        key: [piece.strip() for piece in value] if isinstance(value, list) else value.strip()
        for key, value in inputs.items()
    }
    return {
        "schema_version": 1, "operation": operation, "inputs": normalized,
        "result": result, "units": units, "assumptions": assumptions,
        "provenance": {"source": operation, "version": "1"},
        "warnings": [], "error": None,
    }
