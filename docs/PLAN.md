# Plan: Govee LAN Scenes

Stand 2026-12-07. Technische Grundlage: [protocol.md](protocol.md).

## Ziel

Eine Home-Assistant-Integration (HACS), die nur die Szenen der Govee-Home-App liefert, lokal per UDP. Das Licht selbst
(an, aus, Helligkeit, Farbe) steuert, was der Nutzer ohnehin hat, zum Beispiel Matter. Die Integration ersetzt nichts
und legt keine Licht-Entität an.

Abgrenzung: `casi-3/ha-govee-local-scenes` bietet dieselben Szenen als Effektliste einer LAN-Licht-Entität und ersetzt
dafür die eingebaute Integration. Wer Govee per Matter betreibt, bekäme damit jede Leuchte doppelt.

## Aufbau

```
custom_components/govee_lan_scenes/
  __init__.py       Einrichtung eines Eintrags, Abbau
  config_flow.py    Einrichtung (Suche oder von Hand), Optionen
  catalog_store.py  Katalog je Modell laden und in .storage ablegen
  player.py         gemeinsamer Szenen-Spieler je Eintrag (sendet, merkt die letzte Szene)
  device_link.py    zu welchem Geraet die Entitaeten eines Eintrags gehoeren
  select.py         select "Szene" und "Lieblingsszene"
  button.py         Knopf "Szenenkatalog neu laden"
  const.py
  manifest.json  strings.json  icons.json  translations/
  brand/            icon.png, icon@2x.png (eigene Grafik, erzeugt mit tools/make_icon.py)
  core/     reines Python, keine Home-Assistant-Importe
            catalog.py   Bibliothek der Govee-App lesen -> Szenenliste je Modell
            packets.py   Szene -> Pakete (Rahmen, Pruefsumme, Kopfregel je Modell)
            rules.py     Regeltabelle der Modelle
            transport.py UDP senden, Suche im Netzwerk
tests/core/   laufen ueberall (auch unter Windows)
  data/catalogs/  vollstaendige Govee-Kataloge der eigenen Modelle (Rohdaten, JSON)
tools/        deploy_ha.py, make_icon.py, fetch_catalogs.py (Kataloge von Govee laden)
```

Dieselbe Trennung wie in `../Hydroponik` (dort nachsehen: Struktur, `hacs.json`, Tests, Werkzeuge).

## Verhalten

- **Einrichtung:** Leuchten im Netzwerk suchen und auswählen; IP von Hand als Ausweg.
- **Katalog:** je Modell einmal von Govee laden, in `.storage` ablegen; Knopf zum Aktualisieren. Danach lokal.
- **Entität:** je Leuchte `select` „Szene". Zustand = zuletzt gesendete Szene (die Leuchte meldet nichts zurück).
- **Szene starten:** über `select.select_option` (Auswahlliste im Automationseditor), keine eigene Aktion.
- **Einschalten:** offen, siehe unten.

## Schritte

1. **Kopfregeln klären.** H6022 mit erstem Byte `41` ist am 05.12. bestätigt („Fall"). Noch offen: H6022 mit
   erstem Byte `00` („Breathe"), die kurze Szene „Flash" und bei der H6841 eine Szene mit Zusatzdaten („Meteor Fall").
2. **Kern mit Tests:** `packets.py`, `rules.py`, `catalog.py`. Prüfwerte: die Pakete aus `temp/referenz/` und die
   Tabelle von AlgoClaw.
3. **Integration:** Einrichtung, `select`, Übersetzungen (de, en).
4. **Bei uns testen:** per SSH nach `/config/custom_components/`, an beiden Leuchten.
5. **Umstellen:** in `../automationen-und-dashboards` die Scripts auf `select.select_option`, Pyscript `govee_lan.py` und die
   Szenenlisten in den Packages entfernen.
6. **Veröffentlichen:** GitHub, in HACS zuerst als benutzerdefiniertes Repository.

## Offene Punkte

- **IP-Wechsel:** Die eingebaute Integration belegt Port 4002. Prüfen: Suche nur bei der Einrichtung, IP danach über
  die DHCP-Erkennung von Home Assistant aktuell halten? Dafür muss klar sein, wie die Geräte-ID der Suche zur
  MAC-Adresse steht.
- **Einschalten vor der Szene:** per LAN-Befehl `turn`, oder dem Nutzer überlassen? Bei uns schaltet bisher das Script
  per Matter ein.
- **Unbekannte Modelle:** Standardregel und im Gerät als „unbestätigt" kennzeichnen; Rückmeldeweg über GitHub.
- **Lizenz:** entschieden: MIT.
- **GitHub:** entschieden: `Coernel82/homeassistant-govee-lan-scenes`.
- **Kataloge im Repository:** entschieden (Nutzer, 07.12.): vollständige Kataloge der eigenen Modelle unter
  `tests/core/data/catalogs/`, Tests laufen über alle Szenen; aktualisieren mit `tools/fetch_catalogs.py`.

## Transparenz

Das Projekt ist mit KI gebaut und sagt das offen: Abschnitt und Plakette in der README, `Co-Authored-By` in den
Commits. Bei der Veröffentlichung zusätzlich GitHub-Themen setzen (`vibe-coded`, `ai-generated`). HACS hat dafür kein
eigenes Kennzeichen (Recherche 05.12.2026, nicht abschließend).
