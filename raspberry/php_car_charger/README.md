# php_car_charger

Lisää `car_charger`-tauluun (kanta `porssisahkonet`) latausjakson, joka alkaa nykyhetkestä.

## Endpoint

`GET /car_charger/start_now`

| Parametri | Arvot | Oletus | Kuvaus |
|---|---|---|---|
| `hours` | 1, 2, 3 | 1 | Latausjakson pituus tunteina |
| `power_charging` | true, false | false | false -> `solar` (10 A), true -> `solar_max` (16 A) |

## Esimerkit

Oletus (1 h, 10 A):

```
curl -L "http://<palvelin>/car_charger/start_now"
```

2 h teholatauksella (16 A):

```
curl -L "http://<palvelin>/car_charger/start_now?hours=2&power_charging=true"
```

Vastaus:

```json
{
  "success": true,
  "message": "Charging period added",
  "data": {
    "id": 1,
    "start_time": "2026-10-03 12:00:00",
    "end_time": "2026-10-03 14:00:00",
    "hours": 2,
    "period_type": "solar_max"
  },
  "manager": {
    "triggered": true,
    "exit_code": 0
  }
}
```

## Asennus

1. Kopioi `.env.example` nimelle `.env` ja täytä tietokantatunnukset.
2. Aja `./apache_setup.sh`.

Asennus lisää kohdehakemiston `.env`-tiedostoon `CAR_CHARGER_MANAGER_DIR`-asetuksen,
joka osoittaa lähdekoodin vieressä olevaan `porssisahko`-hakemistoon. Jos asetus
on jo olemassa, sen arvo säilytetään. Myös olemassa oleva kohdehakemiston `.env`
säilytetään uudelleenasennuksessa.

`start_now` käynnistää lataushallinnan välittömästi latausjakson tallennuksen jälkeen.
Komento vastaa cron-ajoa: se käyttää hakemiston `venv/bin/python3`-tulkkia
ja kirjoittaa tulosteen tiedostoon `logs/cron_car_charger.log`.
Verkkopalvelimen käyttäjällä on oltava oikeudet ajaa skripti ja tulkki, lukea
skriptin `.env` sekä kirjoittaa lokiin. Cron-ajo jatkuu normaalisti.

Vastaus odottaa managerin päättymistä. `manager.exit_code` kertoo prosessin
paluuarvon, mutta ei takaa, että lataus alkoi. Jos käynnistys epäonnistuu,
vastaus sisältää `manager.error`-kentän; latausjakso on silti tallennettu.
