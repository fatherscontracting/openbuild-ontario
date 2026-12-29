"""One offline Python call. The only input on stdin is the original query."""

from hashlib import sha256
from importlib.metadata import version
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys


def package_digest(root):
    digest = sha256()
    for path in sorted(root.rglob("*")):
        if path.suffix in {".py", ".json"}:
            digest.update(path.relative_to(root).as_posix().encode() + b"\0")
            digest.update(sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def search(folder, query):
    spec = spec_from_file_location("mcp_server", folder / "mcp_server.py")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    maps = folder / "fixture"
    engine = module.BuildingCodeMCP(maps_dir=str(maps))
    if not module.FUZZY_AVAILABLE or module.PYMUPDF_AVAILABLE or engine.pdf_paths:
        raise ValueError("unexpected engine mode")
    if version("rapidfuzz") != "4.0.1" or version("mcp") != "1.30.0":
        raise ValueError("unexpected dependencies")
    if engine.maps != {"lab": json.loads((maps / "lab.json").read_bytes())}:
        raise ValueError("unexpected map inventory")
    result = engine.search_code(query=query, limit=3)
    # Same JSON encoding as the peer's call_tool. No stdio framing measured.
    return json.dumps(result, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    text = sys.stdin.buffer.read().decode("utf-8")
    if sys.argv[1] == "lookup":
        import openbuild_ontario
        from openbuild_ontario.results import encode

        if package_digest(Path(openbuild_ontario.__file__).parent) != sys.argv[2]:
            raise ValueError("installed package differs from checkout")
        response = encode(openbuild_ontario.run("lookup", {"query": text}))
    else:
        response = search(Path(sys.argv[2]), text)
    sys.stdout.buffer.write(response.encode("utf-8"))
