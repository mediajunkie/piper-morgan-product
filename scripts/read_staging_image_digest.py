#!/usr/bin/env python3
"""#2177: name staging's running image by digest, not by tag.

Reads `flyctl status --json` on stdin and prints `<repository>@sha256:<digest>` for the
image every started machine runs, or "" (the caller refuses) when there are no started
machines, when they disagree (a roll in progress), or when a machine carries no digest.
A tag only names an image, so the registry resolves it at pull time; a digest is the
image (Arch, 2026-10-25).

2775 (2026-12-21): on a refusal the CLI also prints which case it hit on stderr (no started
machine, no digest, machines disagree, flyctl printed nothing, output not JSON). stdout is
still "" in every one of them, so the caller refuses exactly as before. Whether flyctl's machine JSON carries `image_ref.digest` was
unverified when this was written, so a missing digest prints "" and the promotion refuses
before alpha changes, never falling back to the tag.

Concept: docs/internal/operations/deploy-environments-and-release-train.md
"""

from __future__ import annotations

import json
import re
import sys

_DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")


def _repository(image: str) -> str:
    """`registry.fly.io/app:tag` or `registry.fly.io/app@sha256:…` -> `registry.fly.io/app`."""
    name = image.split("@", 1)[0]
    head, _, last = name.rpartition("/")
    if ":" in last:
        last = last.split(":", 1)[0]
    return f"{head}/{last}" if head else last


def pinned_image(status: dict) -> str:
    started = [m for m in status.get("Machines") or [] if m.get("state") == "started"]
    pins = set()
    for machine in started:
        image = (machine.get("config") or {}).get("image") or ""
        ref = machine.get("image_ref") or machine.get("ImageRef") or {}
        digest = ref.get("digest") or ref.get("Digest") or ""
        if not image or not _DIGEST.match(digest):
            return ""
        pins.add(f"{_repository(image)}@{digest}")
    return pins.pop() if len(pins) == 1 else ""


def why_empty(status: dict) -> str:
    """Which of the refusing cases `pinned_image` hit, for the caller's error line (2775).

    Counts and states only, never an image name, so the line reads the same in a public log.
    """
    machines = status.get("Machines") or []
    started = [m for m in machines if m.get("state") == "started"]
    if not started:
        states = sorted({str(m.get("state")) for m in machines}) or ["none listed"]
        return f"no started machine ({len(machines)} machine(s); states: {', '.join(states)})"
    pins, undigested = set(), 0
    for machine in started:
        image = (machine.get("config") or {}).get("image") or ""
        ref = machine.get("image_ref") or machine.get("ImageRef") or {}
        digest = ref.get("digest") or ref.get("Digest") or ""
        if not image or not _DIGEST.match(digest):
            undigested += 1
        else:
            pins.add(f"{_repository(image)}@{digest}")
    if undigested:
        return f"no image digest on {undigested} of {len(started)} started machine(s)"
    if len(pins) > 1:
        return f"started machines disagree: {len(pins)} different images on {len(started)} machines (a roll in progress?)"
    return ""


def main(text: str) -> tuple[str, str]:
    """(ref for stdout, reason for stderr). Exactly one of them is non-empty; ref "" refuses."""
    if not text.strip():
        return "", "flyctl printed nothing (failed before output: auth, network or app name?)"
    try:
        status = json.loads(text)
    except ValueError:
        return "", f"flyctl output is not JSON ({len(text)} bytes; first line not shown)"
    if not isinstance(status, dict):
        return "", f"flyctl JSON is a {type(status).__name__}, not an object"
    try:
        ref = pinned_image(status)
        return ref, ("" if ref else why_empty(status) or "refused for a reason not named here")
    except AttributeError:
        return "", "flyctl JSON has an unexpected shape (a machine entry is not an object)"


if __name__ == "__main__":
    ref, why = main(sys.stdin.read())
    print(ref)
    if why:
        print(why, file=sys.stderr)
