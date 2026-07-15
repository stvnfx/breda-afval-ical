# Breda Afvalkalender iCal

[Read this in English](README.md)

Maakt van je Breda afvalophaal schema een .ics bestand dat je kan abonneren in elke agenda app. Draait wekelijks als GitHub Action op je eigen fork. Geen server nodig.

Gebouwd door de Gemeente Breda Burgerportaal Android app reverse-engineeren. De app praat met een Firebase Cloud Function met daarachter een Mendix API. Anonieme Firebase auth staat aan op het project, dus je hebt geen echt gebruikersaccount nodig om de kalender op te halen.

## Instellen

Fork deze repo, dan:

1. Ga naar **Settings > Secrets and variables > Actions** en voeg een secret toe genaamd `SCHEDULES`. De waarde is een kommagescheiden lijst van postcodes met optionele namen:

   ```
   4817GW=thuis,4834AB=kantoor
   ```

   De naam wordt de .ics bestandsnaam. Je postcode staat alleen in deze versleutelde secret, nooit in de repo bestanden.

2. Ga naar de **Actions** tab en klik op "I understand my workflows, go ahead and enable them." GitHub zet geplande workflows uit op forks by default.

3. Trigger de workflow een keer handmatig: **Actions > Generate Afvalkalender iCal > Run workflow**. Dit maakt de `gh-pages` branch aan.

4. Ga naar **Settings > Pages**, zet source op de `gh-pages` branch, `/ (root)`.

5. Abonneer je agenda app op de URL:

   ```
   https://<jouw-gebruikersnaam>.github.io/breda-afval-ical/thuis.ics
   ```

Daarna ververst hij elke week zelf (zondag 02:00 UTC).

## Hoe het werkt

Het script haalt een anonieme Firebase JWT op, zoekt een addressId op voor elke postcode (elk huisnummer werkt, ze delen een kalender), haalt het ophaalschema op en schrijft een .ics bestand. Twee API calls per postcode per week.

Alle huizen op dezelfde postcode hebben hetzelfde ophaalschema, dus er is maar een address lookup per postcode nodig. Schema's verschillen wel tussen postcodegebieden, dus elke postcode heeft zijn eigen kalender opvraag nodig.

## Fractie codes

Dit zijn de afvaltype codes die in de kalender worden gebruikt, met hun Nederlandse namen:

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

## Lokaal draaien

```
SCHEDULES="4817GW=thuis" python3 scripts/generate_ical.py
```

Output gaat naar `./out/` by default. Aanpassen met `OUT_DIR=...`.

## Problemen oplossen

- **"calendar not available (code 251)"**: De gemeente heeft nog geen kalender gegenereerd voor die postcode. Probeer een nabijgelegen postcode, of wacht en probeer opnieuw.
- **Geen .ics bestanden gepubliceerd**: Check de Actions log. Meestal betekent het dat de `SCHEDULES` secret niet was ingesteld of dat de workflow nog uit staat op je fork.
- **GitHub Pages 404**: De `gh-pages` branch bestaat waarschijnlijk nog niet. Draai de workflow eerst een keer handmatig.
- **Agenda ververs niet**: Agenda apps cachen abonnementen. iOS checkt ongeveer een keer per dag. Geef het even tijd.

## Links

- [English README](README.md)
- [REST API documentatie](../afvalservice/REST_API.md)

## Opmerkingen

Niet verbonden met Gemeente Breda. Schema data komt van hun publieke API. Dit project maakt het alleen beschikbaar als iCal.

MIT licentie, zie LICENSE.