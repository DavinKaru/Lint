#!/usr/bin/env python3
"""Reports progress towards 1.0: which target share sources have test cases, and how many of
those cases are verified against a real share.

    python3 shared/tests/coverage.py              # summary
    python3 shared/tests/coverage.py --missing    # also list targets with no cases yet, and ⚠
                                                  #   targets with no case verified from a real share
    python3 shared/tests/coverage.py --checklist  # only the phone-session checklist: what to share
                                                  #   from which app, in order, and how to paste it back

Reads link-cases.json (the shared test set) and targets.json (the 1.0 target list). The device
tests in the checklist are hand-kept lists (IOS_DEVICE_TESTS and SHORT_LINK_TESTS below): remove one
when its issue closes.
"""
import json
import sys
import textwrap
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent

# Device tests from GitHub issues, in the order to run them. Hand-kept so this script never needs
# the network: remove an entry when its issue is closed.
IOS_DEVICE_TESTS = [
    (None, "Install the iOS app on a real iPhone (it has never run on one): open "
           "platforms/ios/Lint.xcodeproj, set your team for the Lint and LintShare targets, run "
           "the Lint scheme on the phone, then check Lint appears in the share sheet."),
    (4, "Messages shared alongside a link are kept. (a) In Notes, write "
        "'Great read: https://example.com/?utm_source=x&keep=1', select it and share to Lint: the "
        "result should be 'Great read: https://example.com/?keep=1'. (b) Share a post that comes "
        "with text from a messaging or social app: the text survives and only the link is cleaned. "
        "(c) Share a page from Safari: still a plain link with a preview, no duplicate text."),
]
SHORT_LINK_TESTS = [
    (7, "t.co", "X / Twitter", "Share a post's link that comes out as t.co/..."),
    (8, "fb.watch", "Facebook", "Share a video that comes out as fb.watch/..."),
    (9, "spoti.fi", "Spotify", "Share a track; it should land on open.spotify.com with si= gone."),
    (6, "spotify.link", "Spotify", "Same share as above: note whether the app gives spotify.link/..., "
        "spoti.fi/... or open.spotify.com/...?si=... Lint doesn't resolve spotify.link yet, so "
        "if that's what it gives, also open the link in a browser and paste where it lands."),
    (10, "vm.tiktok.com / vt.tiktok.com", "TikTok", "Share a video; it should land on "
         "tiktok.com/@user/video/... with _t, _r and similar share params gone."),
    (5, "d.didiglobal.com", "DiDi", "Needs a live trip. Lint doesn't resolve this one yet, so there's "
        "no loading screen: paste the trip-share text, then open the link in a browser and remove "
        "uuid, channel, source, terminalId and webappChannel one at a time, noting whether the page "
        "still loads after each. The text has the driver's name and plate: paste it to the managing "
        "thread only."),
]

PASTE_BACK = """\
PASTE BACK, one block per share (the raw text goes only to the managing thread in chat):

  Target: <name from this list, or the issue number>
  Platform: iOS | Android
  Shared text, exactly as the app shared it:
  ```
  <paste>
  ```
  Lint's result:
  ```
  <paste>
  ```
  Opened the right page? yes | no. Anything odd: <loading screen, missing text, wrong page...>

To get Lint's result, pick Copy (or Notes) in the share sheet Lint reopens. If an app only copies
a link, paste it into Notes and share it to Lint from there, and say so. Names, plates, addresses
and per-share tokens are replaced with placeholders before anything is committed: the repo is
public.
"""


def load():
    cases = json.loads((HERE / "link-cases.json").read_text(encoding="utf-8"))
    targets = json.loads((HERE / "targets.json").read_text(encoding="utf-8"))["targets"]

    by_source = defaultdict(list)
    for case in cases["clean"]:
        by_source[case["source"]].append(case)

    rows = defaultdict(lambda: {"total": 0, "covered": 0, "verified": 0})
    missing, risky_unverified, unverified = [], [], []
    for target in targets:
        own = [c for source in target["sources"] or [target["name"]] for c in by_source.get(source, [])]
        row = rows[target["category"] or "Uncategorised"]
        row["total"] += 1
        if own:
            row["covered"] += 1
            if any(c.get("verified") for c in own):
                row["verified"] += 1
            elif target["breakRisk"]:
                risky_unverified.append(target)
            else:
                unverified.append(target)
        else:
            missing.append(target)
    return cases, rows, missing, risky_unverified, unverified


def by_priority(target):
    return target["priority"] != "first", target["category"] or "", target["name"].casefold()


def print_summary(cases, rows, missing, risky_unverified) -> None:
    clean = cases["clean"]
    total = sum(r["total"] for r in rows.values())
    covered = sum(r["covered"] for r in rows.values())
    verified = sum(r["verified"] for r in rows.values())
    unverified_cases = sum(1 for c in clean if not c.get("verified"))

    print(f"Target sources: {covered}/{total} have test cases ({covered * 100 // total}%), "
          f"{verified} verified against a real share ({verified * 100 // total}%). 1.0 needs 95%.")
    print(f"{len(risky_unverified)} of the covered targets are ⚠ (some params make the link work) and have "
          f"no case verified from a real share yet (--missing lists them).")
    print(f"Test set: {len(clean)} clean cases ({unverified_cases} not yet verified from a phone), "
          f"{len(cases.get('unwrap', []))} unwrap cases, {len(cases['shortLinks'])} short-link cases.\n")
    print(f"{'Category':<22}{'Targets':>8}{'Covered':>9}{'Verified':>10}")
    for category, row in sorted(rows.items(), key=lambda item: item[0]):
        print(f"{category:<22}{row['total']:>8}{row['covered']:>9}{row['verified']:>10}")

    if "--missing" in sys.argv:
        print("\n⚠ with cases but no real share yet:")
        for target in sorted(risky_unverified, key=lambda t: (t["category"] or "", t["name"])):
            print(f"  {target['category'] or 'Uncategorised'}: {target['name']}")
        print("\nNo cases yet (first batch first):")
        for target in sorted(missing, key=by_priority):
            flag = " ⚠" if target["breakRisk"] else ""
            print(f"  [{target['priority']}] {target['category'] or 'Uncategorised'}: {target['name']}{flag}")


def wrap(text: str, indent: str, hang: int = 2) -> str:
    return textwrap.fill(text, width=100, initial_indent=indent, subsequent_indent=indent + " " * hang,
                         break_on_hyphens=False)


def print_target(target) -> None:
    flag = " ⚠" if target["breakRisk"] else ""
    print(f"  [ ] {target['name']}{flag} ({target['category'] or 'Uncategorised'}, {target['priority']})")
    for key, label in (("question", "OPEN QUESTION"), ("howToShare", "How"), ("check", "Check")):
        text = target.get(key)
        if text:
            if text.startswith("Unverified: "):
                label, text = f"{label} (unverified)", text[len("Unverified: "):]
            print(wrap(f"{label}: {text}", "        "))


def print_checklist(cases, rows, missing, risky_unverified, unverified) -> None:
    total = sum(r["total"] for r in rows.values())
    verified = sum(r["verified"] for r in rows.values())
    print(f"PHONE-SESSION CHECKLIST ({verified}/{total} targets verified against a real share; "
          f"1.0 needs 95%)\n")
    print(PASTE_BACK)

    print("1. iOS ON A REAL DEVICE")
    for issue, text in IOS_DEVICE_TESTS:
        print(wrap(f"[ ] {f'#{issue} ' if issue else ''}{text}", "  ", hang=4))

    print("\n2. SHORT LINKS ON A DEVICE (both platforms if you can). For each: Lint shows its loading")
    print("   screen, then the reopened share sheet carries the full link, which opens the right page.")
    for issue, host, app, text in SHORT_LINK_TESTS:
        print(wrap(f"[ ] #{issue} {host} ({app}): {text}", "  ", hang=4))

    print("\n3. ⚠ TARGETS WITH NO REAL SHARE YET (some params make the link work: check the cleaned")
    print("   link still opens the right page)")
    for target in sorted(risky_unverified, key=by_priority):
        print_target(target)
    if not risky_unverified:
        print("  (none)")
    noted = [t for t in unverified if any(t.get(k) for k in ("question", "howToShare", "check"))]
    if noted:
        print("\n   Other targets with notes or open questions:")
        for target in sorted(noted, key=by_priority):
            print_target(target)

    print("\n4. TARGETS WITH NO CASES YET (anything shared from these becomes the first case)")
    for target in sorted(missing, key=by_priority):
        print_target(target)
    if not missing:
        print("  (none)")

    rest = [t for t in unverified if t not in noted]
    print(f"\n5. EVERYTHING ELSE NOT YET VERIFIED ({len(rest)} targets; any ordinary share will do, "
          f"* = first batch)")
    by_category = defaultdict(list)
    for target in sorted(rest, key=by_priority):
        by_category[target["category"] or "Uncategorised"].append(
            ("*" if target["priority"] == "first" else "") + target["name"])
    for category in sorted(by_category):
        print(wrap(f"{category}: {', '.join(by_category[category])}", "  "))
    if not rest:
        print("  (none)")


def main() -> None:
    data = load()
    if "--checklist" in sys.argv:
        print_checklist(*data)
    else:
        print_summary(*data[:4])


if __name__ == "__main__":
    main()
