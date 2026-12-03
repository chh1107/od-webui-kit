# Design Studio: student guide

You describe a digital product idea in the chat. The AI designer builds a
clickable HTML prototype in your own sandbox, and you improve it together
by giving feedback.

## Getting started

1. In Open WebUI, start a new chat with the **Design Studio** model.
2. Select the design terminal: cloud icon in the chat input → **Machines**.
3. Describe what you want. The more concrete, the better:

   > Landing page for **GreenCommute**, an app that rewards students for
   > cycling to campus. Audience: students aged 18–25. Goal: sign up for
   > the beta. Style like **Duolingo**. Sections: hero, how it works,
   > rewards, FAQ, sign-up.

4. Answer the AI's short questions, or say "just build it".
5. Open the result: terminal panel → **Browser** tab → **Ports** →
   **8080** → your project folder. Reload after every change.

## What you can build

| You want… | Say something like… |
|---|---|
| Website / landing page | "landing page", "pricing page", "waitlist page", "FAQ page" |
| App screen / flow | "mobile app screen", "onboarding flow", "login screens", "gamified app" |
| Quick sketch | "wireframe", "hand-drawn wireframe", "mobile flow wireframe" |
| Dashboard | "dashboard", "social media dashboard", "kanban board", "OKR page" |
| Presentation | "pitch deck", "product launch deck", "weekly update", "pitch book" |
| Business document | "PRD / product spec", "finance report", "DCF valuation", "meeting notes", "invoice", "onboarding plan" |
| Research & review | "decision room from my interview notes", "critique my page", "audit my design", "design contract from these references" |
| Ideas & copy | "help me sharpen my idea" (brainstorming), "write the landing page copy", "which psychology principles fit my pricing?" |

The full list is in `~/od/CATALOG.md` in your terminal. Ask "show me the
catalog".

## Styles (design systems)

Name a style and the AI uses its real colours, fonts and components.
Neutral: `default`, `minimal`, `clean`, `modern`, `corporate`,
`professional`, `editorial`. Brands: `airbnb`, `apple`, `stripe`,
`linear-app`, `notion`, `spotify`, `ibm`, `shopify`, `duolingo`, `vercel`,
`nike`. Or bring your own: give colours (hex codes), fonts, a logo or a
reference website.

## Giving good feedback

- Be specific: "make the pricing cards equal height and highlight the
  middle plan", not "make it nicer".
- Name the part: "in the hero section…", "on slide 3…".
- Ask for options: "show me two alternative hero layouts as index-v2.html
  and index-v3.html".
- Ask for a review: "critique this page" gives you a scored design
  review; "audit my design" gives a graded A–F audit
  (`design-audit.md`) and can fix the issues it finds.
- Not sure what to build yet? Say "help me sharpen my idea first". The AI
  asks questions, offers 2–3 directions and writes a short `brief.md`
  with you.
- Ask "why": "why did you choose this layout?" is part of learning.

## Your files

- Everything you make lives in `~/projects/<name>/`. Download it from the
  terminal's file browser (for submissions, download the whole folder).
- Decks: arrow keys to navigate; **print → save as PDF** gives one page
  per slide.
- Don't edit `~/od/` or `~/.agents/skills/`; those are the shared
  templates.

## Good to know

- Example numbers in prototypes are marked as examples. Replace them with
  your real data before presenting.
- The AI can be wrong. Check facts, legal texts (imprint, privacy) and
  numbers yourself.
- Brand styles are for learning and prototyping. Don't present your work
  as official material of those companies.
- Brand fonts are usually not free to use, so the AI swaps in a similar
  open font (for example Inter Tight instead of Stripe's Söhne) and tells
  you which. The fonts are inside your project's `fonts/` folder, so the
  page looks the same when you download or submit it.

---

# Design Studio: Kurzanleitung (Deutsch)

Du beschreibst im Chat eine digitale Produktidee. Die KI baut in deiner
eigenen Sandbox einen klickbaren HTML-Prototyp, den ihr gemeinsam durch
Feedback verbessert.

## Los geht's

1. Starte in Open WebUI einen neuen Chat mit dem Modell **Design Studio**.
2. Wähle das Design-Terminal aus: Wolken-Symbol im Eingabefeld → **Machines**.
3. Beschreibe möglichst konkret, was du brauchst:

   > Landingpage für **GreenCommute**, eine App, die Studierende fürs
   > Radfahren zum Campus belohnt. Zielgruppe: Studierende von 18 bis 25.
   > Ziel: Anmeldung zur Beta. Stil wie **Duolingo**. Abschnitte: Hero,
   > So funktioniert's, Prämien, FAQ, Anmeldung.

4. Beantworte die kurzen Rückfragen oder sag „Bau einfach los".
5. Ergebnis öffnen: Terminal-Bereich → Tab **Browser** → **Ports** →
   **8080** → dein Projektordner. Nach jeder Änderung neu laden.

## Was du bauen kannst

| Du willst … | Sag zum Beispiel … |
|---|---|
| Website / Landingpage | „Landingpage", „Preisseite", „Warteliste", „FAQ-Seite" |
| App-Screen / Ablauf | „App-Screen", „Onboarding", „Login-Screens", „Gamification-App" |
| Schnelle Skizze | „Wireframe", „handgezeichnetes Wireframe", „mobiler Ablauf als Wireframe" |
| Dashboard | „Dashboard", „Social-Media-Dashboard", „Kanban-Board", „OKR-Seite" |
| Präsentation | „Pitch-Deck", „Produktlaunch-Deck", „Weekly Update", „Pitchbook" |
| Geschäftsdokument | „PRD / Produktspezifikation", „Finanzbericht", „DCF-Bewertung", „Protokoll", „Rechnung", „Onboarding-Plan" |
| Recherche & Review | „Entscheidungsraum aus meinen Interviewnotizen", „Bewerte meine Seite", „Design-Audit meiner Seite", „Designvertrag aus diesen Referenzen" |
| Ideen & Texte | „Hilf mir, meine Idee zu schärfen" (Brainstorming), „Schreib die Texte für meine Landingpage", „Welche Psychologie-Prinzipien passen zu meiner Preisgestaltung?" |

Die vollständige Liste steht in `~/od/CATALOG.md`. Frag einfach „Zeig mir den Katalog".

## Stile (Designsysteme)

Nenne einen Stil, und die KI verwendet dessen Farben, Schriften und
Komponenten. Neutral: `default`, `minimal`, `clean`, `modern`, `corporate`,
`professional`, `editorial`. Marken: `airbnb`, `apple`, `stripe`,
`linear-app`, `notion`, `spotify`, `ibm`, `shopify`, `duolingo`, `vercel`,
`nike`. Oder deine eigene Marke: Farben (Hex-Codes), Schriften, Logo oder
eine Referenz-Website.

## Gutes Feedback geben

- Konkret sein: „Preiskarten gleich hoch und den mittleren Tarif
  hervorheben" statt „schöner machen".
- Den Bereich nennen: „im Hero-Bereich …", „auf Folie 3 …".
- Varianten anfordern: „Zeig mir zwei alternative Hero-Layouts als
  index-v2.html und index-v3.html".
- Review anfordern: „Bewerte diese Seite" liefert ein Design-Review mit
  Punkten; „Design-Audit meiner Seite" liefert ein Audit mit Noten A–F
  (`design-audit.md`) und behebt auf Wunsch die gefundenen Probleme.
- Noch unsicher, was es werden soll? Sag „Hilf mir erst, meine Idee zu
  schärfen". Die KI stellt Fragen, schlägt 2–3 Richtungen vor und schreibt
  mit dir eine kurze `brief.md`.
- Nach dem Warum fragen: „Warum hast du dieses Layout gewählt?" gehört
  zum Lernen dazu.

## Deine Dateien

- Alles liegt in `~/projects/<name>/`. Über den Dateibrowser des Terminals
  herunterladen (für Abgaben den ganzen Ordner).
- Präsentationen: mit den Pfeiltasten blättern; **Drucken → Als PDF
  speichern** ergibt eine Seite pro Folie.
- `~/od/` und `~/.agents/skills/` bitte nicht bearbeiten, das sind die
  gemeinsamen Vorlagen.

## Gut zu wissen

- Beispielzahlen im Prototyp sind als Beispiel gekennzeichnet. Ersetze sie
  vor der Präsentation durch echte Daten.
- Die KI kann sich irren. Fakten, Rechtstexte (Impressum, Datenschutz) und
  Zahlen selbst prüfen.
- Markenstile dienen dem Lernen und Prototyping. Gib deine Arbeit nicht als
  offizielles Material dieser Unternehmen aus.
- Markenschriften sind meist nicht frei nutzbar. Die KI verwendet deshalb
  eine ähnliche offene Schrift (zum Beispiel Inter Tight statt Söhne bei
  Stripe) und sagt dir, welche. Die Schriften liegen im Ordner `fonts/`
  deines Projekts, die Seite sieht also auch nach dem Herunterladen oder
  Abgeben gleich aus.
