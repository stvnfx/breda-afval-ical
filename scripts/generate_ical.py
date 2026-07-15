#!/usr/bin/env python3
"""Breda afvalkalender -> .ics generator.

Reads SCHEDULES="PC=NAME,PC=NAME" from env, fetches calendars via the
Burgerportaal REST API, writes .ics files to OUT_DIR.
"""
import os
import sys
import json
import time
import urllib.request
import urllib.error

SCHEDULES     = os.environ.get("SCHEDULES", "").strip()
FIREBASE_KEY   = "AIzaSyA6NkRqJypTfP-cjWzrZNFJzPUbBaGjOdk"
ORG_ID         = "452048812597352613"
BASE_URL       = "https://europe-west3-burgerportaal-production.cloudfunctions.net/exposed/v2"
OUT_DIR        = os.environ.get("OUT_DIR", "out")
USER_AGENT     = "breda-afval-ical/1.0"

# waste type codes -> Dutch names (from the municipality Firestore doc)
FRACTION_NAMES = {
    "GFT+E":    "Groente, fruit, tuinafval en etensresten",
    "REST":     "Restafval",
    "PBD":      "Plastic verpakkingen, blik en drinkpakken",
    "OPK":      "Papier en karton",
    "GLASWIT":  "Wit glas",
    "GLASBONT": "Gekleurd glas",
    "GROF":     "Overig grofvuil",
    "BOUW":     "Bouw- en sloopafval",
    "HOUTB":    "Hout",
    "KCA":      "Klein chemisch afval (KCA)",
    "SNOEI":    "Snoeihout",
    "TEXTIEL":  "Kleding en textiel",
    "WEB":      "Elektrische apparaten",
    "VO":       "Vet en olie",
    "MATRAS":   "Matrassen",
    "MS":       "Milieustation",
}

def http_get(url, jwt=None, timeout=15):
    headers = {"User-Agent": USER_AGENT}
    if jwt is not None:
        headers["authorization"] = jwt        # raw JWT, NO "Bearer " prefix
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())

def http_post_json(url, body, headers=None, timeout=15):
    data = json.dumps(body).encode()
    h = {"Content-Type": "application/json", "User-Agent": USER_AGENT}
    if headers: h.update(headers)
    req = urllib.request.Request(url, data=data, headers=h, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())

def mint_anon_jwt():
    """Anonymous Firebase sign-in. Returns a JWT valid for 1 hour."""
    r = http_post_json(
        "https://www.googleapis.com/identitytoolkit/v3/relyingparty/signupNewUser?key=" + FIREBASE_KEY,
        {"returnSecureToken": True},
    )
    if "idToken" not in r:
        raise RuntimeError(f"anonymous sign-in failed: {r}")
    return r["idToken"]

def find_address(jwt, postcode):
    # all houses on a postcode share the same calendar, so any house number works
    for hn in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20,
               21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 40, 50, 60, 100):
        try:
            r = http_get(f"{BASE_URL}/organisations/{ORG_ID}/address?zipcode={postcode}&housenumber={hn}", jwt)
            if isinstance(r, list) and r:
                return r[0]
        except urllib.error.HTTPError as e:
            if e.code == 401 and hn == 1:
                raise
            continue
        except Exception:
            continue
    return None

def fetch_calendar(jwt, address_id):
    return http_get(f"{BASE_URL}/organisations/{ORG_ID}/address/{address_id}/calendar", jwt)

def fold(line):
    """RFC 5545 line folding."""
    out = []
    while len(line) > 75:
        out.append(line[:75])
        line = " " + line[75:]
    out.append(line)
    return "\r\n".join(out)

def dtstamp_utc_now():
    return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())

def date_only(iso_date):
    return iso_date[:10].replace("-", "")

def build_ics(nickname, postcode, address, calendar):
    street    = address.get("street", "")
    housenr   = address.get("housenumber", "")
    addition  = address.get("addition", "") or ""
    full_addr = f"{street} {housenr}{addition}".strip()
    cal_name  = f"Afvalkalender {full_addr} ({postcode})"

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//breda-afval-ical//NONSGML v1.0//EN",
        f"X-WR-CALNAME:{cal_name}",
        "X-WR-TIMEZONE:Europe/Amsterdam",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
    ]
    now = dtstamp_utc_now()
    for evt in calendar:
        frac   = evt.get("fraction", "REST")
        cdate  = evt.get("collectionDate", "")
        if not cdate: continue
        uid    = evt.get("uuid", f"{postcode}-{cdate}-{frac}")
        name   = FRACTION_NAMES.get(frac, frac)
        period = evt.get("placementPeriod") or ""
        pdesc  = evt.get("placementDescription") or ""
        desc   = f"{frac}: {name}"
        if period: desc += f" | periode: {period}"
        if pdesc: desc += f" | {pdesc}"
        lines.append("BEGIN:VEVENT")
        lines.append(f"UID:{uid}@breda-afval-ical")
        lines.append(f"DTSTAMP:{now}")
        lines.append(f"DTSTART;VALUE=DATE:{date_only(cdate)}")
        lines.append(f"SUMMARY:{frac} - {name}")
        lines.append(f"DESCRIPTION:{desc}")
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(fold(l) for l in lines) + "\r\n"

def build_index(items, generated_at):
    rows = []
    for nickname, postcode, address, count in items:
        street   = address.get("street", "")
        housenr  = address.get("housenumber", "")
        addition = address.get("addition", "") or ""
        full     = f"{street} {housenr}{addition}".strip()
        rows.append(
            f"<li><a href=\"{nickname}.ics\">{nickname}.ics</a> "
            f"&mdash; {full} ({postcode}), {count} pickups</li>"
        )
    return f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><title>Breda Afvalkalender iCal</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>body{{font-family:-apple-system,system-ui,sans-serif;max-width:600px;margin:2em auto;padding:0 1em;line-height:1.5;color:#222}}a{{color:#0366d6}}code{{background:#f6f8fa;padding:.1em .4em;border-radius:3px}}</style>
</head><body>
<h1>Breda Afvalkalender (iCal)</h1>
<p>Generated {generated_at}.</p>
<p>Subscribe your calendar app to any URL below. The URL pattern is
<code>https://&lt;username&gt;.github.io/breda-afval-ical/&lt;name&gt;.ics</code>.</p>
<ul>{''.join(rows)}</ul>
<p><small>Data &copy; Gemeente Breda.</small></p>
</body></html>
"""

def parse_schedules(spec):
    out = []
    for pair in spec.split(","):
        pair = pair.strip()
        if not pair: continue
        if "=" in pair:
            pc, name = pair.split("=", 1)
        else:
            pc, name = pair, pair
        pc = pc.upper().replace(" ", "")
        name = name.strip().replace(" ", "-") or pc
        if not name.endswith(".ics"):
            # restrict to URL-safe chars
            safe = "".join(c for c in name if c.isalnum() or c in "-_")
            name = (safe or pc) + ".ics"
        out.append((pc, name))
    return out

def main():
    if not SCHEDULES:
        print("error: SCHEDULES secret is not set")
        print('format: SCHEDULES="4817GW=home,4834AB=office"')
        sys.exit(1)

    schedules = parse_schedules(SCHEDULES)
    if not schedules:
        print("error: no schedules parsed from SCHEDULES")
        sys.exit(1)

    os.makedirs(OUT_DIR, exist_ok=True)
    print(f"Minting anonymous Firebase JWT...")
    jwt = mint_anon_jwt()
    print(f"OK (valid 1h)")

    index_items = []
    for postcode, filename in schedules:
        print(f"[{postcode}] resolving address...")
        try:
            address = find_address(jwt, postcode)
        except urllib.error.HTTPError as e:
            if e.code == 401:
                print("  JWT expired, re-minting...")
                jwt = mint_anon_jwt()
                address = find_address(jwt, postcode)
            else:
                print(f"  HTTP error {e.code}: skipping")
                continue
        if not address:
            print(f"  no valid address found for postcode {postcode}: skipping")
            continue
        street = address.get("street", "")
        housenr = address.get("housenumber", "")
        print(f"  -> {street} {housenr} (addressId={address['addressId']})")

        print(f"[{postcode}] fetching calendar...")
        cal = fetch_calendar(jwt, address["addressId"])
        if not isinstance(cal, list):
            errcode = cal.get("MessageCode", "?") if isinstance(cal, dict) else "?"
            err_m   = cal.get("Message", "?")     if isinstance(cal, dict) else "?"
            print(f"  calendar not available (code={errcode}, msg={err_m!r}): skipping")
            continue
        print(f"  -> {len(cal)} pickup events")

        ics = build_ics(filename[:-4], postcode, address, cal)
        out_path = os.path.join(OUT_DIR, filename)
        with open(out_path, "w", encoding="utf-8", newline="\r\n") as f:
            f.write(ics)
        print(f"  wrote {out_path}")
        index_items.append((filename[:-4], postcode, address, len(cal)))

    if not index_items:
        print("no calendars generated: nothing to publish")
        sys.exit(2)

    generated_at = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
    html = build_index(index_items, generated_at)
    with open(os.path.join(OUT_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    print(f"\nGenerated {len(index_items)} calendar file(s) in ./{OUT_DIR}/")

if __name__ == "__main__":
    main()