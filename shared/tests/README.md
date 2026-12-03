# Shared link cases

`link-cases.json` is the test set both platforms are checked against: real shared links (or the
whole text an app shares) and exactly what Lint must turn them into. The Android tests
(`SharedLinkCasesTest.kt`) and the iOS tests (`SharedLinkCasesTests.swift`) each load this file and
assert every case, so a rule change that breaks a case fails on both. It's also how the 1.0 goal of
"cleans most of what people share" is measured (see the [1.0.0 milestone](https://github.com/DavinKaru/Lint/milestone/1)).

## The file

- **`clean`**: share text in, expected text out, run through `cleanFirstUrl`. For links that would
  break if cleaned, or sources Lint deliberately skips, `expected` is the same as `input`.
- **`shortLinks`**: whether a URL's host is one Lint resolves before cleaning
  (`isKnownShortLink`). Lookalike and full-length links belong here too, as `known: false`.
- **`unwrap`**: redirect links in, the real link out (`unwrap`). Wrappers Lint must leave alone
  have `expected` the same as `input`.
- **`deadEnds`**: whether a URL is a sign-in or consent page that resolving a short link stops
  before (`isDeadEnd`). Ordinary pages on the same sites belong here too, as `deadEnd: false`.

Each case records its `source` (the app or site); `clean` cases also record `category` (the same categories as the
[Link support board](https://github.com/users/DavinKaru/projects/1)), `verified` (the date it was
last checked against a real share from the app, or `null` for cases written from documentation
or by hand) and optional `notes`.

## Adding a case

1. Share a real link from the app and copy exactly what it shares.
2. **Replace anything personal** with a placeholder that keeps the shape: names, plate numbers,
   addresses, and per-share tokens or IDs (`sg`, `suid`, `si`, trip codes...). This file is public.
   The full list is under [Privacy](#privacy).
3. Add the case with today's date as `verified`, then run the tests on both platforms. CI runs
   them on every PR that touches `shared/`.

## Coverage

```
python3 shared/tests/coverage.py
```

prints progress towards 1.0: how many sources on the target list (`targets.json`, mirroring the
[Link support board](https://github.com/users/DavinKaru/projects/1)) have cases, and how many of
those are verified against a real share. It also counts the ⚠ targets (where some params make the
link work) that have cases but none verified from a real share yet: those are the ones to check on
a phone first. `--missing` lists them, and the targets with no cases yet.

When adding a source, add its case `source` name to the matching target's `sources` in `targets.json`.

## Phone sessions

```
python3 shared/tests/coverage.py --checklist
```

prints a checklist for a session of sharing real links from real apps, in this order:

1. Installing the iOS app on a real device (it has never run on one), and the iOS message test (#4).
2. The short-link device tests (#5 to #10), split in two. For links Lint resolves (t.co, fb.watch,
   spoti.fi, vm/vt.tiktok.com), Lint shows its loading screen and lands on the right page. Links it
   doesn't resolve yet (spotify.link, DiDi's d.didiglobal.com) come back unchanged, so the test is
   to open them in a browser and paste where they land.
3. ⚠ targets with no real share yet, first batch first, with their open questions called out. A
   block at the end, "Other targets with notes or open questions", lists other unverified targets
   that have notes, and any target with a `question`, verified or not.
4. Targets with no cases at all.
5. Every other target not yet verified, as one compact list by category.

Sections 3 to 5 come from `targets.json` and `link-cases.json`, so a target drops off once one of
its cases has a `verified` date. The exception is a target with an open `question`: it stays listed
until the question is removed, because one ordinary share doesn't answer every question. The device
tests are hand-kept lists at the top of `coverage.py`: remove one when its issue closes.

A target can carry optional notes for the checklist in `targets.json`:

- **`howToShare`**: how to get a share link out of the app, only where it isn't obvious. It starts
  with `Unverified:` when it wasn't checked against the app's current UI.
- **`check`**: what to look at in the shared text and in Lint's result.
- **`question`**: an open question the share should answer.

Remove a note once a real share has answered it.

### Pasting results back

For each share, paste one block like this to the managing thread:

````
Target: <name from the checklist, or the issue number>
Versions: <app + version>, <iOS | Android + version>, Lint <iOS | Android> <version or commit>
Shared text, exactly as the app shared it:
```
<paste>
```
Lint's result:
```
<paste>
```
Final URL in a browser: <only if Lint left a short or app link unchanged>
Original link opened the right page? yes | no
Cleaned link opened the right page? yes | no
How opened: same signed-in app | private window, signed out | someone else's device
Extra results: <for tests with several steps, one line per step>
Anything odd: <no loading screen, missing text, wrong page...>
````

- **Original link opened the right page?** separates an expired or broken link from one Lint broke.
- **How opened** matters for gift links, private files and invites: a link that only works signed
  in, in the sharer's own app, hasn't been tested.
- **Extra results** is for tests with several steps, such as removing DiDi's params one at a time
  or comparing two Canva links.

To get Lint's result, pick Copy (or Notes) in the share sheet Lint reopens. If an app only copies a
link, paste it into Notes and share it to Lint from there, and say so.

**If the app gives a short or app-specific link that Lint leaves unchanged**, also open it in a
browser and paste the final address-bar URL. Examples include `canva.link`, `calendar.app.google`,
`abnb.me`, `google.com/travel/flights/s/...`, `shop.app`, `spotify.link` and `d.didiglobal.com`. These
links are likely the biggest gap a phone session will find.

### Privacy

**Raw shares go only to the managing thread in chat. They never go into the repo, or into a GitHub
issue, PR or commit, even when a test is keyed by an issue number.** The repo is public. Before any
case is committed, these are replaced with placeholders that keep the shape (see
[Adding a case](#adding-a-case)):

- names, plate numbers and addresses;
- email addresses, and IDs that encode them: Google Calendar `eid` and `tok`, and the `Tid` and
  `Oid` in an old Teams `context=`;
- per-share tokens and IDs: `sg`, `suid`, `si`, trip codes and similar;
- live access secrets: Zoom `pwd`, Teams `p`, Dropbox `rlkey`, Medium `sk`, and NYT and Bloomberg
  gift tokens (`unlocked_article_code`, `accessToken`).
