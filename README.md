# Breda Afvalkalender iCal

[Lees dit in het Nederlands](README.nl.md)

Turns your Breda waste pickup schedule into an .ics file you can subscribe to from any calendar app. Runs as a weekly GitHub Action on your fork. No server needed.

Built by reverse-engineering the Gemeente Breda Burgerportaal Android app. The app talks to a Firebase Cloud Function backed by a Mendix API. Anonymous Firebase auth is enabled on the project, so no real user account is needed to read the calendar.

## Setup

Fork this repo, then:

1. Go to **Settings > Secrets and variables > Actions** and add a secret called `SCHEDULES`. The value is a comma-separated list of postcodes with optional names:

   ```
   4817GW=home,4834AB=office
   ```

   The name becomes the .ics filename. Your postcode lives only in this encrypted secret, never in the repo files.

2. Go to the **Actions** tab and click "I understand my workflows, go ahead and enable them." GitHub disables scheduled workflows on forks by default.

3. Manually trigger the workflow once: **Actions > Generate Afvalkalender iCal > Run workflow**. This creates the `gh-pages` branch.

4. Go to **Settings > Pages**, set source to the `gh-pages` branch, `/ (root)`.

5. Subscribe your calendar app to the URL:

   ```
   https://<your-username>.github.io/breda-afval-ical/home.ics
   ```

After that it refreshes weekly on its own (Sundays 02:00 UTC).

## How it works

The script mints an anonymous Firebase JWT, looks up an addressId for each postcode (any house number works, they share a calendar), fetches the pickup schedule, and writes an .ics file. Two API calls per postcode per week.

All houses on the same postcode get the same pickup schedule, so it only needs one address lookup per postcode. Schedules do differ between postcode areas though, so each postcode needs its own calendar fetch.

## Fraction codes

These are the waste type codes used in the calendar, with their Dutch names:

- GFT+E: Groente, fruit, tuinafval en etensresten
- REST: Restafval
- PBD: Plastic verpakkingen, blik en drinkpakken
- OPK: Papier en karton
- GLASWIT: Wit glas
- GLASBONT: Gekleurd glas
- GROF: Overig grofvuil
- BOUW: Bouw- en sloopafval
- HOUTB: Hout
- KCA: Klein chemisch afval
- SNOEI: Snoeihout
- TEXTIEL: Kleding en textiel
- WEB: Elektrische apparaten
- VO: Vet en olie
- MATRAS: Matrassen
- MS: Milieustation

## Running locally

```
SCHEDULES="4817GW=home" python3 scripts/generate_ical.py
```

Output goes to `./out/` by default. Override with `OUT_DIR=...`.

## Troubleshooting

- **"calendar not available (code 251)"**: The municipality hasn't generated a calendar for that postcode yet. Try a nearby postcode, or wait and check again.
- **No .ics files published**: Check the Actions log. Usually means the `SCHEDULES` secret wasn't set or the workflow is still disabled on your fork.
- **GitHub Pages 404**: The `gh-pages` branch may not exist yet. Run the workflow manually first.
- **Calendar not refreshing**: Calendar apps cache subscribed feeds. iOS checks roughly once a day. Give it time.

## Notes

Not affiliated with Gemeente Breda. Schedule data comes from their public API. This project just makes it available as iCal.

MIT licensed, see LICENSE.