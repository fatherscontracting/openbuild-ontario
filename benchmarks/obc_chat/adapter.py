"""Check the reviewed Chat sources locally. Never load the app or its data."""

import subprocess

from benchmarks.score import require


PEER = "obc_chat"
INPUTS = "partial Git checkout with the eight reviewed source files"
FILES = ("LICENSE", "README.md", "app.py", "requirements.txt", "src/chat.py",
         "src/database.py", "src/embeddings.py", "src/query_expander.py")
MISSING = (
    "Missing or unverified Ontario Building Code Chat commit, tree or inspected files.",
    "Restore the pinned source subset and repeat --report --inputs DIR without fetching data.",
)
BLOCKED = (
    "No verified keyless offline path. Both login routes depend on OpenAI for the query "
    "pipeline. Corpus and vector permissions are unverified. All six cases are blocked.",
    "Verify lawful corpus and vector access and an equivalent offline, zero-model path with "
    "visible citations at this pin. Require a reviewed amendment before execution.",
)


def verify(folder, peer):
    def git(*args):
        return subprocess.check_output(
            ["git", "--no-lazy-fetch", "--no-replace-objects", *args],
            cwd=folder, env={}, stderr=subprocess.DEVNULL, text=True, timeout=10,
        ).splitlines()

    head, tree, *blobs = git("rev-parse", "HEAD", "HEAD^{tree}", *("HEAD:" + f for f in FILES))
    require(head == peer["version"] and "git-tree:" + tree == peer["digest"],
            "unverified Chat pin")
    require(len(blobs) == len(FILES) and blobs == git("hash-object", "--no-filters", "--", *FILES),
            "modified Chat sources")


def request(query):
    return {"chat_input": query}
