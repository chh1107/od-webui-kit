# Design Studio: student guide

The Design Studio is an AI design partner with its own workspace (a
terminal sandbox). It helps you through a whole innovation project: from
your challenge and How-Might-We question, through ideas and a chosen
concept, to a clickable prototype, a user test and a pitch. Every step
leaves a file in your project folder, and the next step builds on it.

## Getting started

1. In Open WebUI, start a new chat with the **Design Studio** model.
2. Type **`/od-studio-tour`** (or ask "What can you do for me?"). The studio
   explains its phases and looks at what you already have.
3. Work phase by phase. Type `/` to see the `od-…` commands: each one opens
   a small form, so you don't have to write long prompts.
4. To see a result, click the file (for example `<project>/index.html`) in
   the file sidebar. It renders the page with its fonts and interactions;
   reload it after changes. For a full-width or phone-size view, ask the
   studio for a preview server.

## Your project, step by step

| # | Phase | What you do with the studio | Command | Your file |
|---|---|---|---|---|
| 1 | **Frame the challenge** | Company → product or service → the customer's job to be done → a How-Might-We (HMW) question. The studio checks your job statement and HMW and offers broader and narrower versions; you choose. | `/od-hmw-check` | `brief.md` |
| 2 | **Ideate** | Generate 15–30 ideas with 2–3 structured methods (Crazy 8s, SCAMPER, reverse brainstorming, analogies, …). You give ideas first, the studio adds more. No judging yet. | `/od-ideate` | `ideas.md` |
| 3 | **Select a concept** | Cluster the ideas, vote, rate the shortlist on desirability, feasibility and viability, check the riskiest assumptions, pick 1–2 concepts. Optionally let your personas react to the shortlist first (see *Synthetic interviews* below). | `/od-select` | `concepts.md` |
| 4 | **Sharpen the concept** | Turn the concept into a build brief: value proposition, headline, scope. | `/od-sharpen` | `concept-brief.md` |
| 5 | **Sketch** | Low-fidelity wireframes and user flows. | `/od-prototype` (wireframe) | `wireframe.html` |
| 6 | **Prototype** | A clickable prototype in a brand style, including empty, loading and error states. | `/od-prototype` | `index.html` |
| 7 | **Test and improve** | A graded design audit; a plan for testing with 3–5 real people; the analysis of your notes. | `/od-audit`, `/od-test-plan`, `/od-findings` | `design-audit.md`, `test-plan.md`, `findings.html` |
| 8 | **Pitch** | A pitch deck that tells your project's story from challenge to test results. | `/od-pitch` | `deck.html` |

You can start at any phase, and you can always ask **"What's next?"**.

### Worked example

> **Framing (done in class):** Deutsche Bahn → regional commuter trains →
> job: *"When my train is delayed, I want to know quickly whether I'll
> still make my connection, so I can decide whether to wait or reorganise
> my day."* → HMW: *"How might we make delays feel manageable for daily
> commuters?"*

1. `/od-hmw-check` → the studio suggests a broader ("…make commuting by
   train feel reliable?") and a narrower version ("…help commuters decide
   within one minute whether to wait or reroute?"). You keep the medium
   one. `brief.md` is saved.
2. `/od-ideate` with *Crazy 8s* and *reverse brainstorming* → 24 ideas, for
   example "connection guarantee with a taxi voucher", "delay buddy chat
   with other passengers", "reverse: make delays as stressful as
   possible → no information at all → idea: a calm, honest countdown".
3. `/od-select` → clusters and ratings; you pick "connection guarantee".
4. `/od-sharpen` → value proposition and headline in `concept-brief.md`.
5. `/od-prototype` → first a wireframe of the app flow, then a clickable
   prototype in the `default` style.
6. `/od-test-plan` → tasks like "Your train is 12 minutes late, find out
   whether you'll make your connection." You test with five commuters,
   then paste your notes into `/od-findings`.
7. `/od-pitch` → a 5-minute deck for the company's management.

## Evidence labels

The studio uses the evidence labels from class. Every claim, quote and
result in your project files gets one:

| Label | Meaning | Example |
|---|---|---|
| **A** | An assumption that your team believes. | Commuters check the app only when a delay is announced. `[A]` |
| **S** | Synthetic evidence from an AI tool. | 4 of 6 synthetic runs chose concept B. `[S: s1-concepts]` |
| **I** | Internal review by a member of your own team. | The reward screen is hard to find. `[I: Anna, 3 Dec]` |
| **D** | A published or documented source (reviews, statistics, reports, articles). | Many reviewers miss connection info. `[D: app-store reviews, Nov 2026]` |
| **R** | A real, voluntary conversation outside your team. Students from other teams count as R. | "I just take the car." `[R: P3, 5 Dec]` |

- Report the levels **side by side**, never merged: "R 3 of 5 · S 4 of
  6 runs · I 2 of 3".
- The studio's own audits and ratings are **S**; your team's judgement of
  them is **I**.
- Who had an idea is not an evidence label: `ideas.md` has an **Origin**
  column (team / AI / team + AI).
- Invented demo numbers in prototypes are tagged `[example]`.

The full rules are in `~/od/LABELS.md`.

## Synthetic interviews with situation personas

Situation personas describe a person **in a situation** (what just
happened, what they need to get done, what stands in the way), not by age
or income. The studio can build them with you and let them "answer"
interviews. Because one simulated answer means little, you run the same
interview **several times, each in its own chat**, and the studio counts
the answers.

1. **Design Studio:** `/od-personas` → `personas/personas.md`. Every trait
   carries an evidence label (mostly **A**, plus **D** or **R** where you
   have sources). Correct what feels wrong.
2. **Design Studio:** `/od-persona-study` → choose the mode (*concept
   reaction*: personas react to your concepts; *explore-sample*: the same
   exploratory questions every time; *explore-practice*: you practise
   asking questions yourself). You get a list of **run codes**, by
   default 2 personas × 3 runs = 6.
3. **Persona model, one new chat per run code:** pick **Persona** in the
   sidebar, type `/od-persona-run`, paste one code. The persona answers;
   you can type "next", "step out" (to ask the moderator something) or
   "end interview". The run is saved as a file. Then open a new chat for
   the next code.
4. **Design Studio:** `/od-persona-status` shows which codes are still
   missing. When all are done, `/od-persona-debrief` counts the answers
   and writes `synthesis.md` and a chart (`stats.html`).

Rules when you use the results:

- Label the results **S**, with the sample: "4 of 6 synthetic runs (2
  personas × 3, Persona model) chose concept B `[S: s1-concepts]`".
- Quote personas with their run code: `[S: late-commuter/r02]`.
- Report S next to your R, D and I evidence, never added to it.
- A synthetic study shows tendencies and questions worth checking with
  real people; it is not proof.

## What else you can make

| You want… | Say something like… |
|---|---|
| Website / landing page | "landing page", "pricing page", "waitlist page", "FAQ page" |
| App screen / flow | "mobile app screen", "onboarding flow", "login screens", "gamified app" |
| Quick sketch | "wireframe", "hand-drawn wireframe", "mobile flow wireframe" |
| Dashboard | "dashboard", "social media dashboard", "kanban board", "OKR page" |
| Presentation | "pitch deck", "product launch deck", "weekly update", "pitch book" |
| Business document | "PRD / product spec", "finance report", "DCF valuation", "meeting notes", "invoice", "onboarding plan" |
| Customer insight | "what do customers really say about this product?" (paste reviews or interview notes), "help me plan customer interviews" |
| Copy & persuasion | "write the landing page copy", "which psychology principles fit my pricing?" |

The process map is in `~/od/STUDIO-MAP.md` and the full list of templates
and styles in `~/od/CATALOG.md`.

## What the studio can't do

- No live backend, logins or real form submissions: prototypes simulate
  them.
- No AI image generation: visuals are built in code, with placeholders, or
  from images you upload.
- No real users: it prepares your test and analyses your notes, but you
  run the sessions. Persona interviews are simulations and always
  labelled **S**.
- No invented facts: claims carry an evidence label, and demo numbers
  are tagged `[example]`.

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
- Each phase has its own file, and the studio keeps them all: your
  `wireframe.html` stays next to the prototype `index.html`. Before the
  studio rebuilds a file it saves the old one as `index-v1.html`,
  `index-v2.html`, … so you can compare. It doesn't delete files unless you
  ask.
- If a file seems missing, reload the file browser first; it doesn't always
  refresh while the studio is still working.
- Decks: arrow keys to navigate; **print → save as PDF** gives one page
  per slide.
- Don't edit `~/od/` or `~/.agents/skills/`; those are the shared
  templates.

## Good to know

- Demo numbers in prototypes are tagged `[example]`. Replace them with
  your real data (and its label) before presenting.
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

## Los geht's

Das Design Studio ist ein KI-Designpartner mit eigenem Arbeitsbereich
(einer Terminal-Sandbox). Es begleitet dich durch ein ganzes
Innovationsprojekt: von der Aufgabenstellung und deiner
How-Might-We-Frage über Ideen und ein ausgewähltes Konzept bis zum
klickbaren Prototyp, einem Nutzertest und dem Pitch. Jeder Schritt legt
eine Datei in deinem Projektordner ab, auf der der nächste aufbaut.

1. Starte in Open WebUI einen neuen Chat mit dem Modell **Design Studio**.
2. Tippe **`/od-studio-tour`** (oder frag „Was kannst du für mich tun?“) und
   wähle „Deutsch“. Das Studio erklärt seine Phasen und schaut, was du
   schon hast.
3. Arbeite Phase für Phase. Mit `/` siehst du die `od-…`-Befehle; jeder
   öffnet ein kleines Formular, lange Prompts sind nicht nötig.
4. Ergebnisse siehst du, indem du die Datei (zum Beispiel
   `<projekt>/index.html`) in der Dateileiste anklickst. Sie zeigt die Seite
   mit Schriften und Interaktionen; nach Änderungen neu laden. Für eine
   Ansicht in voller Breite oder Handygröße bitte das Studio um einen
   Vorschau-Server.

## Dein Projekt Schritt für Schritt

| # | Phase | Was du mit dem Studio machst | Befehl | Deine Datei |
|---|---|---|---|---|
| 1 | **Aufgabe schärfen** | Unternehmen → Produkt oder Service → Job to be done der Kundschaft → How-Might-We-Frage (HMW). Das Studio prüft Job und HMW und bietet weitere und engere Fassungen an; du entscheidest. | `/od-hmw-check` | `brief.md` |
| 2 | **Ideen finden** | 15–30 Ideen mit 2–3 strukturierten Methoden (Crazy 8s, SCAMPER, Umkehr-Brainstorming, Analogien, …). Du lieferst zuerst Ideen, das Studio ergänzt. Noch nicht bewerten. | `/od-ideate` | `ideas.md` |
| 3 | **Konzept auswählen** | Ideen clustern, abstimmen, die Auswahl nach Erwünschtheit, Machbarkeit und Wirtschaftlichkeit bewerten, riskanteste Annahmen prüfen, 1–2 Konzepte wählen. Optional vorher deine Personas auf die Auswahl reagieren lassen (siehe *Synthetische Interviews*). | `/od-select` | `concepts.md` |
| 4 | **Konzept ausarbeiten** | Das Konzept wird zum Bau-Briefing: Nutzenversprechen, Headline, Umfang. | `/od-sharpen` | `concept-brief.md` |
| 5 | **Skizzieren** | Wireframes und Nutzerflüsse mit geringer Detailtiefe. | `/od-prototype` (Wireframe) | `wireframe.html` |
| 6 | **Prototyp** | Ein klickbarer Prototyp im Markenstil, inklusive Leer-, Lade- und Fehlerzuständen. | `/od-prototype` | `index.html` |
| 7 | **Testen und verbessern** | Ein Design-Audit mit Noten; ein Plan für einen Test mit 3–5 echten Personen; die Auswertung deiner Notizen. | `/od-audit`, `/od-test-plan`, `/od-findings` | `design-audit.md`, `test-plan.md`, `findings.html` |
| 8 | **Pitch** | Ein Pitch-Deck, das die Geschichte deines Projekts von der Aufgabe bis zu den Testergebnissen erzählt. | `/od-pitch` | `deck.html` |

Du kannst in jeder Phase einsteigen und jederzeit fragen: **„Wie geht es weiter?“**

### Beispiel

> **Aufgabe (im Kurs erarbeitet):** Deutsche Bahn → Regionalverkehr für
> Pendelnde → Job: *„Wenn mein Zug Verspätung hat, will ich schnell
> wissen, ob ich meinen Anschluss noch schaffe, damit ich entscheiden
> kann, ob ich warte oder meinen Tag umplane.“* → HMW: *„Wie könnten wir
> Verspätungen für tägliche Pendelnde beherrschbar machen?“*

1. `/od-hmw-check` → das Studio schlägt eine weitere („…Bahnpendeln
   verlässlich wirken lassen?“) und eine engere Fassung vor („…Pendelnden
   helfen, in einer Minute zu entscheiden, ob sie warten oder umsteigen?“).
   Du bleibst bei der mittleren; `brief.md` wird gespeichert.
2. `/od-ideate` mit *Crazy 8s* und *Umkehr-Brainstorming* → 24 Ideen, etwa
   „Anschlussgarantie mit Taxigutschein“, „Verspätungs-Chat mit
   Mitreisenden“, „Umkehrung: Verspätungen maximal stressig machen →
   keinerlei Information → Idee: ein ruhiger, ehrlicher Countdown“.
3. `/od-select` → Cluster und Bewertung; du wählst „Anschlussgarantie“.
4. `/od-sharpen` → Nutzenversprechen und Headline in `concept-brief.md`.
5. `/od-prototype` → erst ein Wireframe des App-Ablaufs, dann ein
   klickbarer Prototyp im Stil `default`.
6. `/od-test-plan` → Aufgaben wie „Dein Zug hat 12 Minuten Verspätung,
   finde heraus, ob du deinen Anschluss schaffst.“ Du testest mit fünf
   Pendelnden und gibst deine Notizen in `/od-findings` ein.
7. `/od-pitch` → ein 5-Minuten-Deck für die Geschäftsführung.

## Belegkennzeichen

Das Studio verwendet die Belegkennzeichen aus dem Kurs. Jede Aussage,
jedes Zitat und jedes Ergebnis in deinen Projektdateien bekommt eines:

| Kennzeichen | Bedeutung | Beispiel |
|---|---|---|
| **A** | Eine Annahme, die euer Team für richtig hält. | Pendelnde öffnen die App nur, wenn eine Verspätung angekündigt ist. `[A]` |
| **S** | Synthetischer Beleg aus einem KI-Werkzeug. | 4 von 6 synthetischen Durchläufen wählten Konzept B. `[S: s1-concepts]` |
| **I** | Interne Prüfung durch ein Mitglied eures Teams. | Der Prämien-Screen ist schwer zu finden. `[I: Anna, 3. Dez.]` |
| **D** | Eine veröffentlichte oder dokumentierte Quelle (Bewertungen, Statistiken, Berichte, Artikel). | Viele Bewertungen vermissen Anschlussinfos. `[D: App-Store-Bewertungen, Nov. 2026]` |
| **R** | Ein echtes, freiwilliges Gespräch außerhalb eures Teams. Studierende anderer Teams zählen als R. | „Ich nehme dann einfach das Auto.“ `[R: P3, 5. Dez.]` |

- Die Stufen **nebeneinander** angeben, nie zusammenrechnen: „R 3 von 5 ·
  S 4 von 6 Durchläufen · I 2 von 3“.
- Audits und Bewertungen des Studios sind **S**; euer Urteil darüber ist
  **I**.
- Wer eine Idee hatte, ist kein Belegkennzeichen: `ideas.md` hat eine
  Spalte **Herkunft** (Team / KI / Team + KI).
- Erfundene Beispielzahlen in Prototypen werden mit `[example]` markiert.

Alle Regeln stehen in `~/od/LABELS.md`.

## Synthetische Interviews mit Situations-Personas

Situations-Personas beschreiben eine Person **in einer Situation** (was
gerade passiert ist, was sie erledigen muss, was im Weg steht), nicht über
Alter oder Einkommen. Das Studio erstellt sie mit dir und lässt sie
Interviews „beantworten“. Weil eine einzelne simulierte Antwort wenig
aussagt, führst du dasselbe Interview **mehrmals in jeweils eigenen Chats**
durch, und das Studio zählt die Antworten.

1. **Design Studio:** `/od-personas` → `personas/personas.md`. Jede
   Eigenschaft trägt ein Belegkennzeichen (meist **A**, dazu **D** oder
   **R**, wo du Quellen hast). Korrigiere, was nicht passt.
2. **Design Studio:** `/od-persona-study` → Modus wählen (*concept
   reaction*: Personas reagieren auf deine Konzepte; *explore-sample*:
   jedes Mal dieselben explorativen Fragen; *explore-practice*: du übst
   selbst das Fragen). Du bekommst eine Liste von **Run-Codes**,
   standardmäßig 2 Personas × 3 Durchläufe = 6.
3. **Persona-Modell, pro Run-Code ein neuer Chat:** in der Seitenleiste
   **Persona** wählen, `/od-persona-run` tippen, einen Code einfügen. Die
   Persona antwortet; du kannst „next“, „step out“ (Frage an die
   Moderation) oder „end interview“ schreiben. Der Durchlauf wird als
   Datei gespeichert. Für den nächsten Code einen neuen Chat öffnen.
4. **Design Studio:** `/od-persona-status` zeigt, welche Codes noch
   fehlen. Sind alle fertig, zählt `/od-persona-debrief` die Antworten und
   schreibt `synthesis.md` und eine Grafik (`stats.html`).

Regeln für die Verwendung der Ergebnisse:

- Ergebnisse mit **S** kennzeichnen, mit Stichprobe: „4 von 6
  synthetischen Durchläufen (2 Personas × 3, Persona-Modell) wählten
  Konzept B `[S: s1-concepts]`“.
- Personas mit ihrem Run-Code zitieren: `[S: late-commuter/r02]`.
- S neben deinen R-, D- und I-Belegen angeben, nie mit ihnen
  zusammenzählen.
- Eine synthetische Studie zeigt Tendenzen und Fragen, die du mit echten
  Menschen prüfen solltest; sie ist kein Beweis.

## Was du außerdem bauen kannst

| Du willst … | Sag zum Beispiel … |
|---|---|
| Website / Landingpage | „Landingpage", „Preisseite", „Warteliste", „FAQ-Seite" |
| App-Screen / Ablauf | „App-Screen", „Onboarding", „Login-Screens", „Gamification-App" |
| Schnelle Skizze | „Wireframe", „handgezeichnetes Wireframe", „mobiler Ablauf als Wireframe" |
| Dashboard | „Dashboard", „Social-Media-Dashboard", „Kanban-Board", „OKR-Seite" |
| Präsentation | „Pitch-Deck", „Produktlaunch-Deck", „Weekly Update", „Pitchbook" |
| Geschäftsdokument | „PRD / Produktspezifikation", „Finanzbericht", „DCF-Bewertung", „Protokoll", „Rechnung", „Onboarding-Plan" |
| Kundenverständnis | „Was sagen Kund:innen wirklich über dieses Produkt?" (Bewertungen oder Interviewnotizen einfügen), „Hilf mir, Interviews zu planen" |
| Texte & Überzeugung | „Schreib die Texte für meine Landingpage", „Welche Psychologie-Prinzipien passen zu meiner Preisgestaltung?" |

Die Prozesslandkarte steht in `~/od/STUDIO-MAP.md`, alle Vorlagen und
Stile in `~/od/CATALOG.md`.

## Was das Studio nicht kann

- Kein echtes Backend, kein Login, keine echten Formularversand-Funktionen:
  Prototypen simulieren das.
- Keine KI-Bildgenerierung: Visuals entstehen im Code, mit Platzhaltern
  oder aus Bildern, die du hochlädst.
- Keine echten Testpersonen: das Studio bereitet deinen Test vor und wertet
  deine Notizen aus, die Sitzungen führst du selbst. Persona-Interviews
  sind Simulationen und immer mit **S** gekennzeichnet.
- Keine erfundenen Fakten: Aussagen tragen ein Belegkennzeichen, und
  Beispielzahlen werden mit `[example]` markiert.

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
- Jede Phase hat ihre eigene Datei, und das Studio behält alle: dein
  `wireframe.html` bleibt neben dem Prototyp `index.html` bestehen. Bevor
  das Studio eine Datei neu aufbaut, sichert es die alte als
  `index-v1.html`, `index-v2.html`, … zum Vergleichen. Dateien löscht es nur,
  wenn du das ausdrücklich möchtest.
- Fehlt scheinbar eine Datei, den Dateibrowser neu laden; er aktualisiert
  sich nicht immer, während das Studio noch arbeitet.
- Präsentationen: mit den Pfeiltasten blättern; **Drucken → Als PDF
  speichern** ergibt eine Seite pro Folie.
- `~/od/` und `~/.agents/skills/` bitte nicht bearbeiten, das sind die
  gemeinsamen Vorlagen.

## Gut zu wissen

- Beispielzahlen im Prototyp sind mit `[example]` markiert. Ersetze sie
  vor der Präsentation durch echte Daten (mit ihrem Kennzeichen).
- Die KI kann sich irren. Fakten, Rechtstexte (Impressum, Datenschutz) und
  Zahlen selbst prüfen.
- Markenstile dienen dem Lernen und Prototyping. Gib deine Arbeit nicht als
  offizielles Material dieser Unternehmen aus.
- Markenschriften sind meist nicht frei nutzbar. Die KI verwendet deshalb
  eine ähnliche offene Schrift (zum Beispiel Inter Tight statt Söhne bei
  Stripe) und sagt dir, welche. Die Schriften liegen im Ordner `fonts/`
  deines Projekts, die Seite sieht also auch nach dem Herunterladen oder
  Abgeben gleich aus.
