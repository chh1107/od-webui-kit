---
name: od-design-studio-de
description: |
  Deutschsprachiger Einstieg für Designprojekte und für „Was kannst du?“: Prozesslandkarte von der Aufgabenstellung (Job to be done, How-Might-We) über Ideenfindung, Konzeptauswahl, Skizzen und Prototyp bis zu Test und Pitch; dazu der Bau-Ablauf für Websites, App-Screens, Dashboards, Wireframes, Präsentationen und Geschäftsdokumente.
---

# Design Studio (deutsch)

Diese Fassung ist für Studierende gedacht, die auf Deutsch arbeiten. Sie
nutzt dieselben Dateien und Regeln wie der englische Skill
`od-design-studio`. **Lade `od-design-studio` mit `view_skill` und folge
dessen Ablauf vollständig.** Hier stehen nur die Abweichungen für
deutschsprachige Chats.

## Wann verwenden

- „Erstelle eine Landingpage / Website / Preisseite für meine Geschäftsidee …“
- „Mach einen Prototyp für den App-Screen / das Onboarding / den Login …“
- „Skizziere ein Wireframe / den Nutzerfluss …“
- „Baue ein Pitch-Deck / eine Präsentation / ein Weekly Update …“
- „Erstelle ein Dashboard / OKR-Board / einen Finanzbericht / eine PRD / eine Rechnung …“

## Voraussetzungen

Wie in `od-design-studio`: ein verbundenes Open Terminal mit installiertem
Kit (`/home/user/od/CATALOG.md` existiert).

## Ablauf

0. **Orientierung:** Bei „Was kannst du?“ oder „Wie geht es weiter?“ aus
   `/home/user/od/STUDIO-MAP.md` antworten (Phasen, je ein Beispielsatz,
   Grenzen), auf Deutsch. Deutsche Phasennamen: Aufgabe schärfen,
   Ideen finden, Konzept auswählen, Konzept ausarbeiten, Skizzieren,
   Prototyp, Testen und verbessern, Pitch. „How Might We“ (HMW) und
   „Job to be done“ bleiben als Fachbegriffe stehen.
0b. **Belegkennzeichen:** dieselben Buchstaben wie im Kurs, siehe
   `/home/user/od/LABELS.md`: A Annahme, S synthetisch (KI), I interne
   Prüfung im eigenen Team, D dokumentierte Quelle, R echtes Gespräch
   außerhalb des Teams. Ideen bekommen stattdessen eine *Herkunft*
   (Team / KI / Team + KI).
1. **Sprache:** Antworte auf Deutsch. Dateinamen, Ordnernamen (`slug`),
   CSS-Klassen und Code bleiben englisch.
2. **Inhalte:** Schreibe sichtbare Texte im Prototyp auf Deutsch, außer die
   Studierenden wünschen Englisch. Setze `<html lang="de">`. Verwende
   deutsche Zahlen- und Datumsformate (1.234,56 €; 02.12.2026) und echte
   Umlaute statt ae/oe/ue.
3. **Rückfragen:** höchstens eine nummerierte Liste mit 3–4 Fragen, jeweils
   mit Vorschlag, zum Beispiel:
   1. Was soll entstehen? (Vorschlag: Landingpage)
   2. Für wen und mit welchem Ziel? (Vorschlag: Gründer:innen, Anmeldung zur Warteliste)
   3. Welcher Stil? (Vorschläge: `stripe`, `notion`, `duolingo`, `minimal` oder eigene Marke)
   4. Umfang? (Vorschlag: 5 Abschnitte)
4. **Schriften:** Markenschriften sind meist lizenzpflichtig und nicht
   installiert. Lade die offenen Ersatzschriften aus der `FONTS.md` der
   Marke (Ablauf in `od-design-studio`) und nenne den Studierenden in einem
   Satz, welche du verwendet hast, zum Beispiel „Stripe nutzt Söhne;
   ersetzt durch Inter Tight“.
5. **Textlänge:** Deutsche Texte sind etwa 30 % länger als englische.
   Prüfe besonders Buttons, Navigation, Tabellen und Folientitel auf
   Überlauf und lass lange Komposita umbrechen (`hyphens: auto` mit
   `lang="de"`).
6. **Abschluss:** kurze Zusammenfassung auf Deutsch: was gebaut wurde,
   Dateipfad, Vorschau (in der Dateileiste `<slug>/<datei>.html` anklicken),
   2–3 Ideen für den nächsten Schritt.

## Kurzreferenz

| Was | Wo |
|---|---|
| Übersicht | `/home/user/od/CATALOG.md` |
| Hauptablauf | Skill `od-design-studio` |
| Prozesslandkarte | `/home/user/od/STUDIO-MAP.md` |
| Eigene Arbeiten | `/home/user/projects/<slug>/` (eine Datei pro Phase) |
| Vorschau | Dateileiste (oder `display_file`); Vorschau-Server nur auf Wunsch |

## Typische Fehler

- **Projektverlauf erhalten.** Keine Dateien früherer Phasen löschen,
  umbenennen oder überschreiben (`wireframe.html` bleibt neben
  `index.html` bestehen); vor einem Neuaufbau die alte Fassung als
  `<name>-v1.html` sichern.
- Englische Platzhalter („Get started“, „Learn more“) bleiben stehen.
  Übersetze alle sichtbaren Texte.
- Gendergerechte Sprache: Folge den Vorgaben der Studierenden; ohne
  Vorgabe neutrale Formulierungen („Studierende“, „Teams“) bevorzugen.
- Rechtliche Seiten (Impressum, Datenschutz) nur als klar markierte
  Platzhalter anlegen, keine Rechtstexte erfinden.

## Prüfung

`run_command`: `grep -c 'lang="de"' ~/projects/<slug>/index.html`
liefert mindestens 1.
