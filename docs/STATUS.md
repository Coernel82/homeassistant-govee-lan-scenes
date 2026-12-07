# Arbeitsstand Govee LAN Scenes

Diese Datei ist das Gedächtnis des Projekts. Wer hier weiterarbeitet (auch eine neue Claude-Sitzung), liest zuerst
diese Datei, dann `CLAUDE.md`, `CLAUDE.local.md` (Leuchten, IPs, SSH-Weg) und `docs/protocol.md`.
Nach jedem Schritt wird sie nachgeführt. Keine IPs, Geräte-IDs oder Zugangsdaten hier (öffentliches Repository).

## Auftrag (06.12.2026)

Der Nutzer hat beauftragt: PLAN-Schritte 1 bis 4 umsetzen (Kopfregeln, Kern mit Tests, Integration, Test bei uns)
und die Integration selbst in Home Assistant einrichten (beide Leuchten). Konkrete Umsetzung an Sonnet-Agenten
vergeben, selbst planen, prüfen und aufspielen.

Nicht im Auftrag: PLAN-Schritt 5 (Scripts umstellen, Pyscript entfernen). Pyscript und Integration laufen vorerst
nebeneinander.

## Veröffentlichung (07.12.2026)

Vom Nutzer entschieden: MIT-Lizenz, Repository `Coernel82/homeassistant-govee-lan-scenes`, STATUS und PLAN bleiben
öffentlich, keine eigene Aktion (Szenen per `select.select_option`, Auswahlliste im Automationseditor). Vorbereitet:
LICENSE, Manifest (`codeowners`, URLs), `hacs.json`, Workflows (Kern-Tests, hassfest, HACS-Prüfung), eigenes Icon
in `brand/` (seit Home Assistant 2026.3 möglich, erzeugt mit `tools/make_icon.py`), README neu, STATUS/PLAN ohne Namen
aus dem Haushalt. Ziel zunächst HACS als benutzerdefiniertes Repository, nicht die Standardliste.

Version: Weil Beta, erscheint der Stand als **0.1.0** (Release `v0.1.0`). Was unten im Protokoll „v0.2.0" heißt, war
die interne Zählung vor der Veröffentlichung und ist inhaltlich die öffentliche 0.1.0.

Veröffentlicht am 07.12.2026: öffentliches Repository mit Beschreibung und Themen, Release `v0.1.0` (kein
Pre-Release, damit HACS es ohne Beta-Schalter anzeigt). Hassfest, HACS-Prüfung (mit Icon, ohne `ignore: brands`) und
Kern-Tests auf GitHub grün. Commits mit der noreply-Adresse von GitHub (`git config user.email` nur in diesem
Repository). Am 07.12. nachmittags 0.1.0 mit Icon auf Home Assistant aufgespielt (Neustart), alle vier Einträge
`loaded`, die vier Szenen-Selects verfügbar.

HACS-Standardliste: Antrag gestellt am 07.12., https://github.com/hacs/default/pull/15870 (Eintrag in `integration`,
Vorlage ausgefüllt, Links auf Release und Validate-Lauf). Laut HACS dauert die Prüfung Monate. Wird der Antrag auf
Entwurf gesetzt: Mängel beheben, dann selbst wieder auf „ready for review“. Keine Reviews anfordern (schließt den PR).
Arbeitskopie des Forks unter `temp/hacs-default/` (nicht versioniert).

Vollständige Kataloge (Nutzer, 07.12.): H6022 (96 Szenen), H6841 (123), H6870 (160), H70D1 (89) unter
`tests/core/data/catalogs/`, Tests laufen über alle Szenen (58 Tests grün). Auffällig: Die Daten der H6870 beginnen
meist mit `49` oder `01`–`06`, die der H70D1 mit `4a` oder `01`–`05`, also anders als bei H6022 (`41`) und H6841
(`50`). Für beide gilt bisher die Standardregel; ob Szenen mit Daten dort richtig laufen, muss jemand an der Leuchte
sehen.

Weitere Modelle bestätigen: Der Nutzer hat nur H6022, H6841, H6870 und H70D1. Andere Modelle bestätigen Anwender über
GitHub-Issues (README bittet darum).

## Entscheidungen

- Domain `govee_lan_scenes`, ein Config-Eintrag je Leuchte. unique_id: Geräte-ID bei Suche, sonst `<MODELL>_<IP>`.
- Entitäten: je Leuchte ein `select` „Szene" (Zustand = zuletzt gesendete Szene). Keine Licht-Entität, kein
  Einschalten (offen, siehe unten).
- Szenennamen: Name aus der App, geschütztes Leerzeichen → normales. Doppelte Namen: `Name (Kategorie)`, bleibt es
  doppelt, zusätzlich ` #<code>`. Ohne Kategorie-Präfix, damit die Namen zu den bisherigen Scripts passen.
- Katalog: einmal je Modell mit der aiohttp-Sitzung von Home Assistant laden, in `.storage` ablegen. Scheitert der
  erste Abruf: `ConfigEntryNotReady` (Home Assistant versucht es selbst erneut).
- Suche im Netzwerk: Port 4002 nur etwa 3 s binden, dann schließen. Gemessen 06.12.: Solange die eingebaute
  Integration „Govee lights local" geladen ist, belegt sie Port 4002 auf der Host-IP und die eigene Suche bekommt
  keine Antworten. Deshalb im Einrichtungsdialog immer auch der Weg „IP und Modell von Hand".
- Paketregeln (`core/rules.py`): je Modell Abbildung „erstes Datenbyte → Kopfbytes", jede Regel mit Quelle und
  Status (bestätigt/unbestätigt). Ohne Treffer: Kopf `02` und die vollständigen Daten (govee2mqtt). Kurze Daten,
  die in den ersten Rahmen passen: ein Rahmen `a3 ff …` (wie govee2mqtt, ungeprüft).
- Prüfwerte: `tests/core/data/golden_vectors.json`, erzeugt aus dem Pyscript, das „Fall" auf der H6022 richtig
  gespielt hat. Status je Vektor steht in der Datei.

## Schritte

- [x] Ordner, Plan, Protokoll-Notizen (05.12.)
- [x] Kopfregel H6022 / `41` am Gerät bestätigt („Fall", 05.12.)
- [x] Kern mit Tests (Sonnet-Auftrag A): `core/rules.py`, `packets.py`, `catalog.py`, `transport.py`, 41 Tests grün
      (`tools\run_core_tests.cmd`), alle Prüfwerte Byte für Byte gleich.
- [x] Kern geprüft (06.12.)
- [x] Home-Assistant-Seite (Sonnet-Auftrag B): config_flow (Menü Suche/von Hand), catalog_store, select, button,
      manifest, icons, Übersetzungen de/en, hacs.json
- [x] Home-Assistant-Seite geprüft (06.12.)
- [x] Aufgespielt mit `tools/deploy_ha.py --restart` (kopiert per SSH, prüft die Konfiguration, startet neu; Neustart
      dauerte etwa 4 min). Beide Leuchten über den Einrichtungsdialog (REST) „von Hand" eingerichtet, beide `loaded`,
      keine Log-Einträge. Kataloge von Home Assistant geladen: H6022 96 Szenen, H6841 123 Szenen. Die Suche lieferte
      wie erwartet `no_devices_found` (Port 4002 belegt) und leitete auf die Eingabe von Hand um.
- [x] 07.12.: zwei weitere Leuchten eingerichtet (H6870, H70D1; Regel: Standardkopf, ungeprüft). Alle vier Einträge
      auf Wunsch des Nutzers umbenannt und Bereichen zugeordnet (Namen in `CLAUDE.local.md`).
- [ ] Szenen über die Integration gesendet, Rückmeldung des Nutzers
- [ ] Offene Hardware-Fragen geklärt (unten)

## Laufend (07.12.): Licht-Verknüpfung und Favoriten (Sonnet-Auftrag C)

Vom Nutzer beauftragt: (1) beim Einrichten und in den Optionen optional ein vorhandenes Licht wählen; alle Entitäten
der Integration hängen dann an dessen Gerät (Ein/Aus und Farbe dort, Szenen daneben), das eigene Gerät entfällt.
(2) Favoriten: in den Optionen Szenen auswählen, ein zweites Select „Lieblingsszene“ enthält nur diese.

Technik (HA 2026.10.4, Quellen unter `temp/referenz/ha-2026.10.4/`): `async_device_info_to_link_from_device_id`
ist veraltet und liefert `None`. Richtig: `self.device_entry = async_entity_id_to_device(hass, light)` ohne
`device_info` (wie `derivative`), alte eigene Geräte mit `async_remove_helper_devices(..., remove_all_devices=True)`
aufräumen, `async_handle_source_entity_changes` für Umbenennungen des Lichts. Optionen: `OptionsFlowWithReload`.
unique_ids bleiben, damit die umbenannten entity_ids erhalten bleiben.

Stand: v0.2.0 (neue Module `device_link.py`, `player.py`, Optionen-Dialog) am 07.12. aufgespielt und live. Alle vier
Einträge per Optionen-Dialog (REST) mit ihren Lichtern verknüpft: eigene Geräte entfernt, Entitäten am Licht-Gerät,
entity_ids erhalten, keine Log-Einträge. Favoriten noch leer (wählt der Nutzer). Noch nicht über die Oberfläche
geprüft: Optionen-Dialog im Browser, Lieblingsszene-Select, Lösen der Verknüpfung.

Erledigt waren dafür: aufspielen mit Neustart (Nutzer und Session in `../automationen-und-dashboards` vorher informieren), dann die
vier Einträge per Optionen-Dialog mit ihren Lichtern verknüpfen (Zuordnung in `CLAUDE.local.md`), Matter-Gerät der
H6022 umbenennen.

## Nächster Schritt

Der Nutzer testet über die Oberfläche (Einstellungen → Geräte & Dienste → Govee LAN Scenes) und meldet, was die
Leuchten zeigen:

- H6022 (Szenen-Select, Lampe vorher per Matter an): „Fall" (Weg über die Integration),
  „Breathe" (Regel `00` → `04`), „Flash" (kurze Daten, ein Rahmen). Optional: Szene bei ausgeschalteter Lampe.
- H6841 (Szenen-Select, Leuchte an): „Meteor" (Weg), „Meteor Fall" (Standardkopf `02` bei Daten `50`).

Was aus den Antworten folgt:

- Alles richtig: in `core/rules.py` die H6022-Regel `00` auf `confirmed=True`, `CONFIRMED_MODELS` ergänzen,
  `docs/protocol.md` nachführen, Tests laufen lassen, dann `tools/deploy_ha.py --restart` (geänderter Python-Code
  wird erst nach einem Neustart von Home Assistant geladen).
- „Breathe" falsch: Regel `00` als falsch vermerken, vom PC andere Varianten probieren (Kopf `02` mit vollen Daten).
- „Flash" falsch: vom PC die andere Rahmung senden (`a3 00 01 02 …` und danach ein leerer Rahmen `a3 ff`).
- „Meteor Fall" falsch: vom PC Kopf `58` ohne erstes Byte senden. Das Ergebnis entscheidet auch die Standardregel für
  unbekannte Modelle.
- Szene bei ausgeschalteter Lampe schaltet nicht ein: Einschalten (LAN `turn`) als Option einplanen.

Testsendungen vom PC: `temp/referenz/eigener-stand/test_kopf.py` als Vorlage (lokal, nicht versioniert).

Nebenbei: Das Pyscript auf Home Assistant (`/config/pyscript/govee_lan.py`) unterscheidet sich vom lokalen Stand in
`../automationen-und-dashboards` nur im Docstring (Satz zu Kopf `02` am 06.12. korrigiert, nicht aufgespielt).

## Offene Fragen an den Nutzer / an die Hardware

- H6022 „Breathe" (Daten beginnen mit `00`, Kopf `04`): am 05.12. über Home Assistant gesendet, keine Rückmeldung.
- H6022 „Flash" (kurze Daten, ein Rahmen): ungeprüft.
- H6841 Szenen mit Daten (beginnen mit `50`), z. B. „Meteor Fall": Kopf `02` (govee2mqtt) oder `58` ohne erstes Byte
  (casi-3)? Ungeprüft; davon hängt auch die Standardregel für unbekannte Modelle ab.
- Soll der Eintrag „Govee lights local" deaktiviert werden? Seine Entitäten sind schon deaktiviert; dann wäre Port
  4002 frei und die Suche im Einrichtungsdialog würde funktionieren.
- Einschalten vor der Szene (LAN-Befehl `turn`): einbauen oder dem Nutzer überlassen?
- GitHub-Konto für `documentation`/`issue_tracker` im Manifest: entschieden: `Coernel82/homeassistant-govee-lan-scenes` (Stand 07.12.).
- IP-Wechsel bei per Suche eingerichteten Leuchten: in v0 nicht nachgeführt.

## Protokoll

- 07.12. nachmittags: v0.2.0 live, Verknüpfung mit den Lichtern gesetzt, Licht-Geräte umbenannt (H6022,
  H6870, H6841, H70D1).

- 07.12. mittags: erster Test über die Integration, H6022: Sunrise und Sunset Glow (Daten `41`), Rainbow und Snow flake
  (ohne Daten). Nutzer: „lässt sich perfekt steuern“. Damit läuft der Weg über die Integration. Noch nicht gesendet:
  Breathe und Flash (beide Daten `00`, Flash kurz). Auffällig: Die Matter-Entität der Lampe ging 1 s nach dem Senden
  von Sunrise auf „an“. Nutzer: Die Szene hat die Lampe eingeschaltet (der Nutzer glaubt, sie nicht selbst eingeschaltet zu haben; wird nochmal getestet).
  Nutzer vermisst im Gerät Ein/Aus und Farbe. Vorschlag: Szenen-Select per Option an das vorhandene Licht-Gerät
  (z. B. Matter) hängen, wie Helfer es tun (`async_device_info_to_link_from_device_id`); wartet auf Go.

- 07.12.: Einträge für H6870 und H70D1 von Hand angelegt, Kataloge geladen (160 und 89 Szenen). Alle vier Geräte
  umbenannt (Gerätename, Eintragstitel, entity_id) und Bereichen zugeordnet.

- 06.12. abends: Integration live. Entitäten je Leuchte (Standardnamen, bei uns inzwischen umbenannt): `select.govee_<modell>_szene`,
  `button.govee_<modell>_szenenkatalog_neu_laden`. Szenen noch nicht über die Integration gesendet, weil beide Leuchten
  um 22:20 aus waren (kein Einschalten bei Nacht ohne Nutzer). Testen übernimmt der Nutzer über die Oberfläche.
- 06.12.: Aufträge A und B an Sonnet vergeben (Schnittstellen in den Aufträgen festgelegt, siehe Code).
- 06.12.: Stand erfasst, Prüfwerte erzeugt, Bindungstest Port 4002 auf Home Assistant (siehe Entscheidungen).
