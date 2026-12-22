"""The online version is built from exact versions: each package it needs must have one, and one that is new enough."""
import re
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

HERE = Path(__file__).parent.parent


def test_every_package_of_the_online_version_is_pinned():
    lines = [x for x in (HERE / "requirements.txt").read_text().split("\n") if x and not re.match(r"#|chromadb|pytest", x)]  # as in the Dockerfile
    pinned = dict(x.split("==") for x in (HERE / "requirements.lock").read_text().split("\n") if x and not x.startswith("#"))
    pinned = {canonicalize_name(k): v for k, v in pinned.items()}
    for need in map(Requirement, lines):
        assert need.specifier.contains(pinned[canonicalize_name(need.name)]), need
