"""Observe a single public call inside a fresh, isolated subject interpreter."""

from dataclasses import asdict
import json
from pathlib import Path
import sys


PACKAGES = {"baseline": "construction_calculators", "candidate": "openbuild_ontario"}


class SubjectFailure(Exception):
    pass


def observe(side, function, *args):
    # The catch covers only the invocation, never mapping, imports or serialization.
    try:
        return function(*args)
    except ArithmeticError as exc:
        frame = exc.__traceback__.tb_next
        if frame is None or frame.tb_frame.f_code is not function.__code__:
            raise
        trace = []
        while frame:
            module = frame.tb_frame.f_globals["__name__"]
            if module.split(".")[0] != PACKAGES[side]:
                raise
            trace.append({"module": module, "function": frame.tb_frame.f_code.co_name,
                          "line": frame.tb_lineno})
            frame = frame.tb_next
        request = asdict(args[0]) if side == "baseline" else args[1]
        raise SubjectFailure({"status": "failure", "details": "execution", "request": request,
                              "values": {"exception": type(exc).__name__, "trace": trace}}) from exc


if __name__ == "__main__":
    # Only the mapping module is shared. The isolated interpreter supplies the subject.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "buildvision"))
    import adapter

    side = sys.argv[1]
    call = {"candidate": adapter.candidate, "baseline": adapter.baseline}[side]
    try:
        result = call(json.load(sys.stdin), lambda fn, *args: observe(side, fn, *args))
    except SubjectFailure as exc:
        result, = exc.args
    print(json.dumps(result, allow_nan=False))
