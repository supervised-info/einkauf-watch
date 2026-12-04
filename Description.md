# Regenerationsspec: native Einkauf (iPhone + Watch)

Stand der nativen App: 2026-12-03 (Build 93, `CURRENT_PROJECT_VERSION`). Nur **diese eine** Spec-Datei im Repo-Root (`Description.md`, kein zweites `Description_index.md`). Swift-Quellen sind die Wahrheit: bei Widerspruch den Code prüfen, nichts erfinden, die Website nicht scrapen.

Begleit-App zur HTML-PWA [einkauf](https://supervised-info.github.io/einkauf/) und zur To-Do-PWA [todo](https://supervised-info.github.io/todo/). HTML-Spec Einkauf: Pages `einkauf/Description_index.md`. Brücke Einkauf: Backup-JSON (`kind: "einkauf-backup"`); To-Do: `format: "todo-v3-json"`. Kein Live-localStorage-Sync, kein Netz für Wörterbuch oder Liste.

## Zweck

Zwei Domains in **einer** App **Einkauf**. iPhone-`TabView` **Einkauf | To-Do | Einstellungen** (SF-Symbols `basket` / `checklist` / `gearshape`); Watch-`TabView` nur **Einkauf | To-Do** (`basket` / `checklist`, kein dritter Tab):

- **Einkauf:** Liste nach Ladenweg auf **iPhone** (Geh-Modus mit Langdruck-Ziehen + Edit inkl. abteilungsübergreifendem Ziehen) und **Watch** (nur Geh-Modus, dieselbe Sortierung, kein Ziehen). Dieselbe Liste, Abhaken über WatchConnectivity. Seeds plus eigene Läden, Stamm, gespeicherte Anlass-Listen, lokales Keyword-Wörterbuch, Backup-JSON (`kind: "einkauf-backup"`), Listen-PDF mit **leeren quadratischen** Kästchen. Je Artikel optionale Felder `imported` (nur Anzeige), `urgency` (Chip, auf dem iPhone tippbar, Watch nur Anzeige) und `langfr` (Chip, iPhone und Watch tippbar, orthogonal zu `urgency`) — siehe **Artikel-Modell**.
- **To-Do:** Aufgaben (Text, Person, Prio A/B, Datum) auf **iPhone** (Liste + Edit) und **Watch** (nur Geh-Modus). Eigener Store und eigene Dateien — siehe **To-Do**.

Sprache nur über **Siri App Intents** für **beide** Domains (kein Watch-Mikro, kein `Speech.framework`): Einkauf **besorgen** + Nachfrage **„o“**; To-Do ein Phrase-Token **Todo**, iPhone **„o“**, Watch ohne `requestValueDialog`. Ein `AppShortcutsProvider` `EinkaufShortcuts`. Siehe **Sprach-Eingabe (Siri)**. Zweit-iPhone (andere Apple-ID, **nur Einkauf**): Artikel per Kurzbefehl in eine geteilte iCloud-Drive-Datei; das Haupt-iPhone holt sie per Tipp — siehe **iCloud-Inbox (Zweitgerät)**.

TestFlight ist nicht Voraussetzung. v1 ist nicht für den App-Store-Submit gedacht. To-Do (Phasen 1–10), iCloud-Inbox (Phasen 1–3), kompakter iPhone-Nav, optionale Artikel-Felder `imported`/`urgency` (Build 63, Chip-UX Build 64–65, `normal` = ↔ U+2194 Build 66, nur Einkauf), das kombinierte iPhone-Homescreen-Widget Einkauf + To-Do (Build 67), die vereinheitlichte Small-Widget-Typografie (Build 68), die gestapelten Small-Blöcke (Build 69), der Widget-Reload-Debounce / Hang-Fix (Build 70), die Watch-Complication-Titel **Einkauf** / aktueller To-Do-Listenname (Build 71), das Archiv gelöschter erledigter Einträge (Build 72, `einkauf-archiv.json` / `todo-archiv.json`), der Inbox-Abruf mit iCloud-Download vor dem Lesen (Build 73), der iPhone-Tab **Einstellungen** (Build 74), das Einzel-Löschen von Archiv-Einträgen in Einstellungen (Build 75), **Zurückspielen** aus dem Archiv (Build 76), die manuelle Stamm-Reihenfolge in Einstellungen (Build 77), Abhaken nur am Kreis (iPhone-Geh-Modus und To-Do, Build 78), das Bearbeiten gespeicherter Einkaufs-Listen in Einstellungen (Build 79), **eigene Abteilungen** (anlegen / umbenennen / löschen, Build 80), das App-Icon (Build 81), die **zweizeilige iPhone-Edit-Zeile** (Name volle Breite, darunter Abteilungs-Picker, Build 82) **Liste hinzufügen** im Einkauf-Overflow (`.txt`/`.md`, Build 83) und das Artikel-Flag `langfr` mit Drei-Zustands-Filter auf iPhone und Watch sowie Complication- und Small-Widget-Zähler `k (l)` (Build 84) und **Liste teilen** mit demselben Stundenglas-Filter wie die sichtbare Einkaufsliste (Build 85) sowie die Filter-Icons Alle (`hourglass` um 90°), langfristig (`infinity`) und kurzfristig (`hourglass.bottomhalf.filled`) auf iPhone und Watch (Build 86) und die Zeilen-Reihenfolge Flagge dann Dringlichkeit, Import ganz rechts (Build 87) und der PDF-Titel von **Liste teilen** (`Einkaufsliste (langfristig)` bzw. `(kurzfristig)` vor dem Laden, ohne Klammern bei Alle, Build 88) und das iPhone-Ladenfeld `Name (offen/erledigt/gesamt)` (Build 89) und der iPhone-Laden-Zähler nach Stundenglas (kurzfristig / langfristig / alle; das Auge ändert die Zahl nicht, Build 90) und Ziehen per Langdruck im iPhone-Geh-Modus (auch bei ausgeblendeten Erledigten) sowie erledigte Artikel unter den offenen in derselben Rubrik (iPhone, Watch, Liste teilen, Build 91) und **Umsortieren in jeder Stundenglas-Ansicht** (Alle, kurzfristig, langfristig) mit einer gemeinsamen Reihenfolge über einen Bruchindex in `ord` (`OrdIndex`, Build 92) und der Korrektur, dass ein Zug **ans Ende einer Abteilung** (auch nach unten, vor die nächste Überschrift) in dieser Abteilung bleibt, nicht in der folgenden (Build 93), sind **geliefert**. **Optional offen:** Inbox Phase 4 (concurrent Append); HTML-UI für eigene Abteilungen. To-Do-Architektur: [`Docs/TodoIntegration.md`](Docs/TodoIntegration.md). Diese Datei beschreibt den gelieferten Stand (Build 93). Inbox-Arbeit nur unter **iCloud-Inbox (Zweitgerät)** — kein `Docs/InboxIntegration.md`. HTML-Site für die neuen Felder ist ein späteres PR.

## To-Do

Geliefert (Build 62). Begleit-Slice zur HTML-PWA [todo](https://supervised-info.github.io/todo/) (Pages `todo/Description_index.md`). Native scrapt die Website nicht. Brücke: JSON `format: "todo-v3-json"` (`todo-liste.json`) plus MD/CSV (`TodoMarkdown` / `TodoCSV`, Dateien `todo-liste.md` / `todo-liste.csv`, **volle Liste** unabhängig vom Auge und vom Listenfilter). Kein Live-localStorage, kein Netz. iPhone-Homescreen-Widget kombiniert Einkauf + To-Do der aktuellen Liste (kein separates To-Do-only-Widget, kein per-Liste-Raster). Benannte Listen sind nativ gelandet; **kein** HTML-Parity für Site-Mast — HTML-Listen sind ein separates Follow-up auf derselben JSON-Schema-Erweiterung. Reopen, Sort, Suche, MD/CSV, Listen, **Einstellungen → To-Do Backup** (JSON) und `#uid` Badge + reopen-Pills wie HTML sind gelandet. iPhone-Listen ohne großen Nav-Titel, Toolbar kompakt (`einkaufToolbarChrome`).

### Isolation (nicht mit Einkauf mischen)

`TabView` **Einkauf | To-Do | Einstellungen** auf dem iPhone (`EinkaufRoot`, dritter Tab `gearshape`); Watch (`WatchRoot`) bleibt **Einkauf | To-Do**. Einkaufs-Tab bleibt `ContentView` / `WatchListView` ohne `TodoStore` in der Listen-UI. `SettingsSheet` ist der iPhone-Tab **Einstellungen** (kein Sheet aus den Listen-**…**): injiziert `TodoStore` für **To-Do** (JSON-Backup inkl. **Archiv…** / **Archiv teilen**) und `ShoppingStore` für **Einkauf** (Backup, **Archiv…** / **Archiv teilen**, Inbox, Laden/Stamm/Wörterbuch).

| | Einkauf | To-Do |
|---|---|---|
| Store | `ShoppingStore` | `TodoStore` |
| Datei | `einkauf-local.json` | `todo-local.json` |
| Archiv | `einkauf-archiv.json` | `todo-archiv.json` |
| Ordner | App Group `Einkauf/` | **derselbe** Ordner |
| Local | `kind: "einkauf-local"` | `kind: "todo-local"` |
| Backup | `kind: "einkauf-backup"` | `format: "todo-v3-json"` |
| Disk-Notify | `.einkaufStateDidChangeOnDisk` | `.todoStateDidChangeOnDisk` |
| Siri-Queue | `einkauf.siriPendingAdds` | `todo.siriPendingAdds` |

App Group bleibt `group.net.tschelle.einkauf`. Isolation ist **Dateiname + Envelope-`kind`/`format`**, nicht ein zweites Bundle. Decoder lehnen fremdes `kind` ab. `BackupCodec.looksLikeBackup` darf `todo-v3-json` nicht schlucken; Import-Router (`IncomingJSON` auf `EinkaufRoot`) prüft zuerst `format`/`kind`: To-Do → `TodoStore` + To-Do-Tab; Einkauf → `ShoppingStore` + Einkaufs-Tab; sonst Fehler, nie still ins falsche Store. Widget-URL `einkauf://list` = Einkauf, `einkauf://todo` = To-Do.

To-Do **darf nicht** in `ShoppingStore` / `AppState` / `Item` / `einkauf-local.json` / `einkauf-archiv.json` / `kind: einkauf-backup` / Einkauf-WC-Kinds liegen.

**Archiv (nur iPhone, App Group):** Beim **endgültigen Löschen** erledigter Einträge (Swipe im Edit **und** Overflow **Erledigte löschen** / `clearDone` / `clearCompleted`) wird ein Snapshot an `einkauf-archiv.json` bzw. `todo-archiv.json` **angehängt** — nie die History überschreiben. Envelope `{ v: 1, entries: [ { archivedAt: ISO8601, item: /* lokaler Item- bzw. Task-Snapshot */ } ] }`. Jedes gelöschte erledigte Item = eigener `entries[]`-Eintrag mit eigenem `archivedAt` (Bulk: gleicher Burst-Zeitpunkt ok). Offene Deletes ohne Archiv; bloßes Abhaken schreibt nichts. Fehlende/leere Datei → `{v:1, entries:[]}`. Kein Watch-Sync, kein Complication-/Widget-Reload wegen Archiv, keine Archiv-Ansicht in den Listen (Einkauf/To-Do), kein Archiv-Import, **kein** „Archiv leeren“ / Clear-All. In **Einstellungen** je Sektion **Einkauf** und **To-Do**: Navigation **Archiv…** (`ArchiveListView`, `entries` neueste zuerst, Titel = Item-Name / Task-Text, darunter lesbares `archivedAt`; **Zurückspielen** legt eine **offene Kopie** auf die Live-Liste — neue `id` / neue `uid`, Einkauf `done = false` mit Dept/`urgency` aus dem Snapshot, To-Do `completed = false` mit Text/Person/Prio/`listId` soweit vorhanden; **Archiv-Zeile bleibt**; Wischen oder Papierkorb = **Dauerhaft löschen** eines Eintrags am Datei-Index, atomar; leer: „Noch keine Archiv-Einträge.“) plus **Archiv teilen** (Share Sheet analog Backup). Gelöschte History-Zeilen kommen nicht zurück, außer dasselbe Item wird später erneut erledigt und gelöscht.

### iPhone (`TodoListView`)

`NavigationStack`, **kein** Navigationstitel (leer, `.inline`) — der Tab **To-Do** reicht. Toolbar kompakt wie Einkauf (`einkaufToolbarChrome`). Theme wie Einkauf (`AppearanceSettings`). Eigenes Overflow **…** — Einkaufs-Toolbar bleibt im Einkaufs-Tab.

Felder je Aufgabe: `text`, `person`, `prioA` (A–Z oder leer), `prioB` (1–9 oder leer), `dueDate` (`YYYY-MM-DD`), `completedDate` (`YYYY-MM-DD`, intern), optionales `listId`. Zeile zeigt `#uid` Badge + reopen-Pills wie HTML: gemutetes Kapsel-Badge `#N` (`theme.paper3` / `theme.muted`) vor dem Text; danach inline `von #N` wenn `reopenedFromUid` gesetzt und `reopen #N` wenn `reopenedToUid` gesetzt (englisch wie HTML, nicht `→ #N`, `theme.slate`). Tipp auf die Pills scrollt/revealt wie bisher. Person / Prio / Datum als Nebeninfo, wenn gesetzt; bei erledigt und gesetztem `completedDate` zusätzlich **Abgeschlossen-Datum** (`geschlossen TT.MM.JJJJ`, nach dem Enddatum, `theme.muted`). Overdue (`dueDate < heute`, lokal, nicht `9999*`) in `theme.oxide`. Add-Leiste: Person, Prio-Picker („– Prio“ / „–“), Datum, Text „Neue Aufgabe …“, **Hinzufügen**. Neue Aufgaben aus der Add-Leiste und Siri **Todo** landen in der **aktuellen** Liste; bei **Alle** bleibt `listId` leer. VoiceOver nennt `uid` und die Kette.

**Aktuelle Liste:** `AppStorage` / UserDefaults `todo.iphone.currentListId` (leerer String = **Alle**, ungefiltert — inkl. Aufgaben ohne `listId`). Nicht im Backup-Envelope, nicht in `todo-local.json`. Toolbar-Menü (leading, nach der Lupe, Creme/native, deutsche Labels): **Alle**, benannte Listen, **Neue Liste…**, **Listen…** (anlegen / umbenennen / löschen mit Confirm). Löschen einer Liste leert `listId` ihrer Aufgaben — die Aufgaben selbst bleiben. Sichtbare Aufgaben = zuerst Listenfilter, dann Auge (`todo.iphone.showCompleted`), Suche, Sort, Personen-Gruppierung. Zähler `oo/xx/yy` der **gefilterten** Sicht (Liste, dann Auge). Edit-Sheet kann die Liste einer Aufgabe ändern.

Toolbar (trailing nach leading-Lupe und Listenmenü):

- Auge `eye` / `eye.slash` (`todo.iphone.showCompleted`, Default an; Accessibility „Abgeschlossene ausblenden“ / „einblenden“). Aus = erledigte in der Liste und in **Liste teilen** (PDF) verstecken; bleiben in `todo-local.json`. **Nicht** im Backup, **nicht** Watch, **nicht** `einkauf.iphone.hideCompleted`. Alles ausgeblendet: „Abgeschlossene ausgeblendet.“
- **Edit** / **Fertig** (`@State`, Default Listen-Modus). Toolbar-Label genau **Edit**, nicht „Bearbeiten“.
- Sort-Menü (`arrow.up.arrow.down`, `todo.iphone.sortKey`, Default Person; nicht Backup, nicht Watch): Person, Prio, Text, Enddatum, Abgeschlossen, Geschlossen.
- Overflow **…** (`ellipsis.circle`, „Mehr“): Backup importieren / exportieren / teilen, **MD exportieren…** / **MD teilen** / **CSV exportieren…** / **CSV teilen**, **Liste teilen**, Erledigte löschen. `fileImporter` `.json,.md,.markdown,.csv`. MD/CSV dump die **volle Liste** aller Aufgaben (`TodoMarkdown` / `TodoCSV`), nicht Auge und nicht Listenfilter; Listenmitgliedschaft optional (MD-Comment `Liste Name | list:id`, CSV-Spalten `Liste` / `List-ID` nur wenn Listen existieren). Import ohne Listeninfo bleibt gültig. PDF **Liste teilen** folgt der **aktuellen Liste und** `todo.iphone.showCompleted`. Kein Geh-Modus. Dasselbe JSON-Backup (**Backup importieren…** / **exportieren…** / **teilen**) liegt zusätzlich unter **Einstellungen → To-Do Backup** (`fileImporter` nur `.json`); **Archiv…** / **Archiv teilen** (`todo-archiv.json`) nur in den Einstellungen, nicht im To-Do-**…**. MD/CSV bleiben nur im To-Do-**…**.

**Listen-Modus vs Edit (Swipe-Löschen nur im Edit-Modus):**

- Listen-Modus: Checkbox toggelt `completed` (**nur** der Kreis, nicht Name/ganze Zeile); **kein** Swipe-Löschen (`.deleteDisabled` + trailing `EmptyView()`, List-`.id` `todo-browse`). Text-Tipp und Leading-Swipe **Edit** öffnen `TodoEditSheet`.
- Edit-Modus: Swipe-Löschen nur via `.onDelete` (List-`.id` `todo-edit`); Name/Zeile (nicht der Kreis) öffnet dasselbe Sheet (Text, Person, Prio A/B, Datum) über `todos.update`; Chevron-Affordance. Abhaken bleibt **nur** am Kreis. Umschalten tauscht die List-Identität, damit SwiftUI keine löschbaren Zeilen wiederverwendet. Leading-Swipe **Edit** bleibt in beiden Modi.

`TodoEditSheet`: z. B. nach Siri (Person/Prio leer). `TodoTask` ist `Identifiable`/`Hashable` über `uid` für `.sheet(item:)`. Bei erledigt und gesetztem `completedDate`: **Abgeschlossen am** nur lesen (Enddatum bleibt editierbar).

**Wieder öffnen:** nur erledigt und ohne `reopenedToUid` (`TodoOrdering.canReopen`). Confirm wie HTML: Original bleibt `completed` + `reopenedToUid`; offene Kopie mit neuem `uid`, gleichem Text/Person/Prio/Datum, `reopenedFromUid`, `reopenedAt` = heute ISO (`TodoStore.reopen`). Swipe / Context-Menü / Sheet **Wieder öffnen** unverändert (Confirm-Text bleibt). Ketten-Pills `von #` / `reopen #` inline nach dem Titel (Tipp scrollt; erledigte Kette blendet das Auge ein).

**Suche:** Lupe leading; Drawer, Placeholder **Person oder Text …**; filtert Person oder Text (case-insensitive) über Auge + Sort. Escape/Clear schließt. Keine Treffer: „Keine Treffer.“

Backup: Export `format: "todo-v3-json"` (`TodoCodec.encodeBackup`), Defaultname `todo-liste` / `yyyyMMdd_HHmm-todo-liste.json`. Envelope: `{format, exportedAt, nextUid, tasks, lists}`. `lists` ist optional (fehlt → `[]`): `[{id, name}]` mit stabilen String-IDs. Je Task optionales `listId` (fehlt / null / leer = keiner Liste zugeordnet, sichtbar unter **Alle**). Unbekannte Felder ignorieren. Alte Backups ohne `lists`/`listId` laden unverändert. Import Array oder `{format, nextUid, tasks, lists?}`; leer → direkt setzen; sonst **Anhängen** / **Ersetzen**. Anhängen merget `lists` per `id` (lokaler Name gewinnt). Kollidierende UIDs über `normalizeTasks`. Import (Ersetzen und Anhängen) setzt `revision = max(lokal, import, nach Normalize) + 1` und ruft `persistAndSync` — analog Einkauf-`listRevision`. Die HTML-Brücke hat keine `revision` (Decode → 0); ohne Floor gewinnt `TodoMerge` eine leere/ältere Watch-Liste mit höherer `revision`. Einkauf-JSON abgelehnt.

**MD/CSV:** Export/Import `TodoMarkdown` / `TodoCSV`; Dateiname `todo-liste.md` / `todo-liste.csv` (gestempelt wie JSON). **Volle Liste**, unabhängig vom Auge und vom Listenfilter. Listenmitgliedschaft rückwärtskompatibel (optional). Dateien ohne Listeninfo importieren wie bisher. Roundtrip der Fixtures `todo-liste.md` / `todo-liste.csv` bleibt. Import über denselben `fileImporter` (`.json,.md,.markdown,.csv`) und dieselben Anhängen/Ersetzen-Alerts. Einkauf-Dateien (JSON `einkauf-*`, MD `# Einkauf`, CSV-Kopf `Abteilung`) abgelehnt.

**Liste teilen** (PDF): A4-`TodoListPDF` (Einkauf-PDF unangetastet), Light-`ThemeRGB`, leere Quadrat-Kästchen, Durchstreichen für sichtbare Erledigte. Folgt der aktuellen Liste **und** `todo.iphone.showCompleted`. Gruppierung nach Person (leer → „Keine Person“), Sortierung wie die Liste (Person). Meta `oo/xx/yy` der **gedruckten** (gefilterten) Aufgaben; Dateiname `yyyyMMdd_HHmm-todo-liste.pdf`. Leere gefilterte Liste: deutscher Hinweis („Die Liste ist leer.“ / „Keine Aufgaben in dieser Liste.“ / „Keine offenen Aufgaben. Abgeschlossene sind ausgeblendet.“), kein leeres PDF.

### Watch-To-Do (nur Geh-Modus)

`WatchTodoListView`: kompaktes `#uid` Badge + Text (+ kompakte Person/Prio/Datum; bei erledigt **Abgeschlossen-Datum** `geschlossen TT.MM.JJJJ`); Tippen **nur** auf die Checkbox toggelt `completed` (Name ist Anzeige, kein Toggle). Auge `todo.watch.hideCompleted` (nicht `einkauf.watch.hideCompleted`, nicht Backup, nicht iPhone). Geh-Modus filtert auf dieselbe aktuelle Liste wie das iPhone. Titel: Listenname (oder **Alle**) plus `oo/xx/yy` der gefilterten Sicht. **Kein** Edit, kein Prio-Picker, keine reopen-Pills, kein Import/Export, keine Suche, kein Sort, kein PDF/MD/CSV, keine Listen-Verwaltung.

### Complication

Eigene WidgetKit-Complication `TodoProgress`: Label = **Name der aktuellen Liste** (`TodoListFilter.title`); Fallback **Alle** bei leerer oder unbekannter ID (wie Listenmenü, Watch-Titel und iPhone-Widget `To Do (Alle)` — nicht das feste „To Do“). Offene Anzahl der **aktuellen Liste** bzw. bei 0 **erledigt**. Daten `todo-local.json` plus App-Group-Key `todo.currentListId`. Tap `einkauf://todo`. Details unter **Watch-To-Do-Complication**.

### WC-Context

Ein `applicationContext`-Dictionary, gemergt (`WatchSyncEnvelope`):

```
{ einkauf: { kind: "einkauf-sync", v, blob }, todo: { kind: "todo-sync", v, blob, currentListId } }
```

Beim Senden einer Domain: Context lesen, nur den eigenen Key setzen, zurückschreiben. Legacy top-level `kind == "einkauf-sync"` bleibt Einkauf-only. Messages: `todo-sync` / `todo-toggle` (`uid` `Int64`/`NSNumber`) / `todo-pull`. Ein `WatchSessionActor`. To-Do-Blob = `kind: "todo-local"` (trägt `lists` + je Task `listId`; Revision steigt bei Listen-CRUD und `listId`-Wechsel). Die aktuelle Listenwahl liegt **nicht** im Blob, sondern als Geschwisterfeld `currentListId` im `todo-sync`-Payload (leer = Alle). Die Watch schreibt das nach App-Group `todo.currentListId` (Complication + Geh-Modus). iPhone bleibt Quelle; Einkauf-Keys unangetastet. Siehe **WatchConnectivity**.

### Sprache

Siri `TodoAddItemsIntent` in **einem** `EinkaufShortcuts` (kein zweiter Provider, Phrase nicht „besorgen“). Ein Phrase-Token **Todo** (`shortTitle` **Todo**); iPhone-Nachfrage **„o“**; Watch **kein** `requestValueDialog`. Gesprochen **„Hey Siri, Einkauf Todo“**. Neue Aufgaben landen in der **aktuellen** Liste (`todo.iphone.currentListId` auf dem iPhone, gesynctes `todo.currentListId` auf der Watch). Zwei-Wort-Cap und Watch-Diktat: Phrase-Tokens + Watch-`shortTitle`/Dialog — siehe **Sprach-Eingabe (Siri)** (Verlaufspunkte 8–9).

## Datei-Ort, Targets, Bundle

| | |
|---|---|
| iPhone | Target `Einkauf`, Bundle `net.tschelle.einkauf`, Display-Name Einkauf, Portrait, nur iPhone (`TARGETED_DEVICE_FAMILY` 1), kein Mac Catalyst, App Group `group.net.tschelle.einkauf` |
| Watch | Target `EinkaufWatch`, Bundle `net.tschelle.einkauf.watchkitapp`, eingebettet (`embed: true`), Companion `net.tschelle.einkauf`, `WKRunsIndependentlyOfCompanionApp` YES |
| Watch-Complication | Target `EinkaufWatchWidgets`, Bundle `net.tschelle.einkauf.watchkitapp.widgets`, WidgetKit (watchOS 10, **kein ClockKit**), eingebettet in die Watch-App (`Embed Foundation Extensions`). Nicht auf dem iPhone. |
| iPhone-Widget | Target `EinkaufWidgets`, Bundle `net.tschelle.einkauf.widgets`, WidgetKit (iOS 17), Homescreen `systemSmall`/`systemMedium`/`systemLarge`, eingebettet in die iPhone-App. Nicht auf der Watch, nicht Sperrbildschirm. |
| Geteilter Code | `Sources/Shared` in beiden App-Targets (`ConnectivitySync.swift` nur Apple-Targets, nicht im SPM-Paket). **Siri:** `SpeechItemSplitter.swift` + `SiriPendingAdds.swift` / `TodoSiriPendingAdds.swift` + `EinkaufAddItemsIntent.swift` / `TodoAddItemsIntent.swift` (`AppIntent` + **ein** `AppShortcutsProvider` `EinkaufShortcuts` mit beiden Shortcuts) in iPhone- und Watch-App, nicht in den Widgets, Intents nicht im SPM-Paket. Widgets laden `einkauf-local.json` über `Persistence` und `todo-local.json` über `TodoPersistence` (ohne `ShoppingStore` / `TodoStore` / WatchConnectivity im Widget-Prozess). |
| iOS-UI | `Sources/iOS` — `EinkaufApp`, `ContentView`, `TodoListView`, `SettingsSheet`, `SavedListEditView`, `KeywordDictionaryView`, `ListPDF`, `TodoListPDF`, `ShareSheet`, `AppearanceSettings`, `HomeWidgetReload` |
| Watch-UI | `Sources/Watch` — `EinkaufWatchApp`, `WatchListView`, `WatchTodoListView`, `WatchComplicationReload` |
| Watch-Complication | `Sources/WatchWidgets` — `EinkaufWatchWidgets` + `TodoWatchWidgets` (WidgetKit `StaticConfiguration`, kinds `EinkaufProgress` / `TodoProgress`) |
| iPhone-Widget | `Sources/iOSWidgets` — `EinkaufWidgets` (WidgetKit `StaticConfiguration`) |
| Persistenz | `einkauf-local.json` (`kind: "einkauf-local"`) und `todo-local.json` (`kind: "todo-local"`) im App Group `group.net.tschelle.einkauf`, Ordner `Einkauf/` (iPhone-App + Widgets bzw. Watch-App + Complications; Geräte-Container getrennt). Daneben native-only Archive `einkauf-archiv.json` / `todo-archiv.json` (Append gelöschter erledigter Einträge; kein WC). Fallback Application Support beim ersten Umzug. Decoder lehnen fremdes `kind` ab. Kein gemeinsames JSON, kein iCloud für die Stores. Inbox ist eine fremde Drive-Datei — siehe **iCloud-Inbox (Zweitgerät)**. |
| Backup-Dokumenttyp | JSON, UTType `net.tschelle.einkauf.backup` |
| Xcode | 15+, iOS 17, watchOS 10, Sprache de, Marketing 1.0 |
| Projekt | `Einkauf.xcodeproj` / `project.yml`; optional `Scripts/generate-xcodeproj.sh` |
| Fixtures | `Fixtures/einkauf-backup.json`, `Fixtures/einkauf-backup-ohne-staples.json`, `Fixtures/todo-v3-json.json`, `Fixtures/todo-liste.md`, `Fixtures/todo-liste.csv` (To-Do, nicht Einkauf-BackupCodec) |
| Linux-Check | `python3 Scripts/verify_core.py`; Swift-Tests `swift test` (Mac) |

Watch-UI-Änderung: Build-Nummer hochzählen, sonst bleibt die alte Companion-App. Zeigt die Watch weiter die alte UI: Einkauf auf der Watch löschen und unter Verfügbare Apps neu installieren. Complication folgt derselben Build-Nummer; nach Install die Komplikation auf dem Zifferblatt neu wählen, falls sie fehlt.

## Chrome / iPhone-Hauptansicht

`NavigationStack`, **kein** Navigationstitel (leer, `.inline`) — der Tab **Einkauf** reicht, kein zentriertes „Einkaufsliste“. Toolbar kompakt (`einkaufToolbarChrome`, `.subheadline`): Laden-Pille, Auge, Stundenglas-Filter, **Edit** / **Geh-Modus**, **…**. Listenartikel und Abteilungsüberschriften unverändert. Hintergrund Theme-Papier. Leere Liste: `ContentUnavailableView` „Noch nichts auf der Liste.“ + „Artikel hinzufügen oder ein Backup importieren.“

Toolbar:

- Links: **Ladenwahl**-Menü (`accessibilityLabel` „Laden“) — alle `stores`, aktueller mit Checkmark. Sichtbarer Text `iphoneStoreLabel(langfr:)`: `Name (offen/erledigt/gesamt)` der **Stundenglas-Teilmenge** (`LangfrFilter`, `einkauf.iphone.langfrFilter`). Alle: ganze Liste, gleiche Zahlen wie `progressLabel` (z. B. `Edeka (6/0/6)`). Kurzfristig: nur `!item.langfr`. Langfristig: nur `item.langfr`. Leere Teilmenge: Ladenname bleibt, `Edeka (0/0/0)`. Das Auge (`einkauf.iphone.hideCompleted`) ändert die Klammerzahlen **nicht** — erledigte Artikel der Filterwahl zählen weiter mit (z. B. `2/2/4`, auch wenn das Auge Erledigte ausblendet). Nicht `watchTitle`, nicht der Complication-Zähler `k (l)`. Eine Zeile mit `lineLimit(1)` und `minimumScaleFactor`, damit lange Namen die rechte Symbolgruppe nicht zerdrücken. VoiceOver-Wert (`iphoneStoreAccessibilityValue`) spricht dieselben gefilterten Zahlen als offen, erledigt, gesamt. Dieselbe Toolbar in Geh-Modus und Edit. Nur iPhone. Das Auge ersetzt dieses Menü **nicht**.
- Rechts: Auge `eye` / `eye.slash` (Accessibility „Erledigte ausblenden“ / „Erledigte einblenden“) neben dem Stundenglas-Filter und dem Umschalter **Edit** / **Geh-Modus**. Tippen blendet abgehakte Artikel **im iPhone-Geh-Modus** und in **Liste teilen** (PDF) aus; Edit zeigt weiter alle. Artikel bleiben auf der Liste und im Backup. Abteilungen ohne sichtbare Artikel verschwinden (Geh-Modus und PDF). Alles erledigt und ausgeblendet: kurze Zeile „Erledigte ausgeblendet.“ Flag nur iPhone (`UserDefaults` / `AppStorage` `einkauf.iphone.hideCompleted`), **nicht** im einkauf-backup, **nicht** zur Watch.
- Rechts, zwischen Auge und **Edit** / **Geh-Modus**: Stundenglas-Filter, Zyklus **Alle** → **langfristig** → **kurzfristig** → **Alle**. SF Symbols: Alle `hourglass` um 90° gedreht, langfristig `infinity`, kurzfristig `hourglass.bottomhalf.filled`. Accessibility benennt den **aktuellen** Modus (`Alle` / `langfristig` / `kurzfristig`). Filtert die sichtbare Liste in **Geh-Modus und Edit** (nur Anzeige, löscht nichts): Alle / nur `langfr == true` / nur `langfr == false`. Zusammen mit dem Auge im Geh-Modus. Edit blendet Erledigte **nicht** aus. Ziehen im Edit und im iPhone-Geh-Modus nur bei **Alle** (sonst `moveDisabled`). Im Geh-Modus auch, wenn das Auge Erledigte ausblendet. Leer: „Keine langfristigen Artikel.“ / „Keine kurzfristigen Artikel.“ Flag nur iPhone (`AppStorage` `einkauf.iphone.langfrFilter`), **nicht** im Backup, **nicht** zur Watch. Der Zähler im Ladenfeld folgt diesem Filter, nicht dem Auge. **Liste teilen** (PDF) folgt demselben Filter und dem Auge.
- Rechts: Umschalter **Edit** / **Geh-Modus** (zeigt den jeweils anderen Modus; Toolbar-Label **Edit**, nicht „Bearbeiten“). `walkMode` persistiert und liegt im Backup.
- Rechts: Overflow **…** (`ellipsis.circle`, Label „Mehr“).

Unten Add-Leiste: Placeholder „Milch, Äpfel, Klopapier…“, Submit **Hinzufügen**. Trim + Whitespace-Normalisierung; leer = no-op. Abteilung per `DepartmentGuesser.guess`.

Thema und Palette **nicht** in der Toolbar — nur in Einstellungen.

### Geh-Modus (iPhone + Watch)

Große Checkbox + Name, Durchstreichen wenn `done`. **iPhone:** Tippen **nur** auf die Checkbox toggelt erledigt (wie `editRow`); der Name ist nur Anzeige, kein Toggle. **Watch:** Checkbox/Name tippen bleibt Abhaken. Links nur Checkbox + Text — **kein** führender Import-Streifen. Rechts L→R: Langfristig-Chip (`ItemLangfrChip`, tippbar, `flag.fill` wenn `langfr`, sonst leere Kapsel derselben Größe), danach der Dringlichkeits-Chip (`ItemUrgencyChip`, ⚡ / ↔ / ↓ für eilig / normal / später; `normal` ist **↔** (U+2194), nicht leerer Rahmen, nicht `<->`, nicht ○ und nicht –; **dieselbe kompakte Kapsel** wie ⚡/↓, `fixedSize`, kein Strecken; auf dem **iPhone** tippbar), dann ganz außen der optionale **teal** Import-Streifen (`theme.slate` / `ItemImportedMark`, **nicht** `theme.good` — Grün ist erledigt), nur wenn `imported`, read-only, kein Toggle, **rechtester** Trailing-Slot. Tippen auf den Chip **nur iPhone** (Geh+Edit): `urgent` → `normal` → `later` → `urgent` (`cycleItemUrgency`, `listRevision`+1). **Watch:** dieselben drei Chip-Zustände inkl. ↔ für `normal` (**nicht** ausblenden) plus Import-Streifen — nur Anzeige, kein Tap, kein `cycleItemUrgency`. Beide Marker kombinierbar. Kein Dept-Select, kein Löschen, Name nicht editierbar. **iPhone:** Ziehen per Langdruck (`.onMove` ohne `editMode` active, kein permanentes Grip-Chrome, iOS 17). Abteilungsüberschriften nicht verschiebbar (`moveDisabled`). In **jeder** Stundenglas-Ansicht (Alle, kurzfristig, langfristig); Auge und Stundenglas dürfen Artikel ausblenden — die Indizes gelten für die sichtbaren Zeilen (`moveWalkRows(…, hidingCompleted:, langfr:)` → `ItemEditing.moveRows` mit `displayedRows`). Ausgeblendete Artikel behalten ihren `ord` und damit ihre Stelle in der gemeinsamen Reihenfolge. Abteilungswechsel wie im Edit. **Watch:** kein Ziehen, keine Sortier-UI. **Kein Swipe-Löschen** (jede Zeile `.deleteDisabled(true)`, kein `.onDelete`, trailing `swipeActions` nur `EmptyView()` gegen das System-Delete). Flache `ForEach`-Zeilen (`WalkListRow` / `WalkLine`): Überschrift dann Artikel. **Keine** SwiftUI-`Section` — die verschluckt die Abteilungsreihenfolge beim Ladenwechsel. Zeilen-IDs enthalten Laden und Position (`storeId|index|…`). List-`.id` `walk|` bzw. `edit|` plus `currentStoreId` + Layout-Join, plus Gruppen-`.id` `einkauf-walk` / `einkauf-edit`, damit Geh-Modus die Edit-Liste (inkl. Swipe-Löschen) nicht wiederverwendet.

iPhone-Geh-Modus kann Erledigte ausblenden (Auge, `einkauf.iphone.hideCompleted`). Dasselbe Flag gilt für **Liste teilen**. Watch-Geh-Modus hat denselben Toggle mit **eigenem** Flag (`einkauf.watch.hideCompleted`). Die Flags synct nichts, Backup enthält sie nicht. Edit auf dem iPhone filtert Erledigte nicht — erledigte Artikel bleiben editierbar. Der Stundenglas-Filter (`langfr`) gilt in Geh-Modus, Edit und **Liste teilen**.

Innerhalb einer Abteilung: **offen vor erledigt**, dann `ord` (`sortOrd`), dann `added`, dann Name de (`ListGrouping.sortItems`). Gilt für iPhone (Geh-Modus und Edit), Watch und **Liste teilen**. Abhaken (`toggle`) ändert `ord` nicht; Zurücksetzen auf offen stellt die Stelle nach `ord` wieder her. Ein Drop, der einen offenen Artikel zwischen oder unter Erledigte setzt, landet am Ende der offenen; ein erledigter Artikel über den offenen landet oben bei den Erledigten. Ändert sich die Abteilungsstruktur dabei nicht, bleibt `ord` unangetastet. Neue Artikel weiter über `nextOrd` (globales Maximum + 1) und damit, solange sie offen sind, hinter den anderen offenen der Abteilung und vor den Erledigten. **Gemeinsame Reihenfolge (Build 92):** `ord` ist ein `Double` und der **Bruchindex** der einen gemeinsamen Reihenfolge jeder Abteilung — kurz- und langfristige Artikel stehen darin gemischt, die Stundenglas-Ansichten zeigen nur Ausschnitte davon. Ein Ziehen (in jeder Ansicht) vergibt **nur dem gezogenen Artikel** einen neuen Wert: den Mittelwert zwischen den Nachbarn (`OrdIndex.between`), und zwar direkt **hinter seinem neuen sichtbaren Vorgänger** (`dropSlot` → `afterId`), ganz oben direkt **vor dem sichtbaren Nachfolger** (`beforeId`). Ausgeblendete Artikel (Stundenglas, Auge) behalten ihren `ord`. Offen und erledigt bleiben getrennte Blöcke; ein Ziel im anderen Block klemmt an die Blockgrenze (offen ans Ende der offenen, erledigt an den Anfang der erledigten). Ist der Abstand zu klein (`OrdIndex.minGap`) oder sind die Nachbarn gleich, wird nur diese Abteilung einmalig auf 1, 2, 3 … neu normalisiert (`OrdIndex.renumbered`, Reihenfolge bleibt). Ändert ein Zug die **sichtbare** Reihenfolge nicht (Drop auf die eigene Stelle, einziger sichtbarer Artikel), ist er ein No-Op: kein `ord`-Wechsel, keine Revision. Keine Migration: `ord` war schon `Double`; alte Backups mit ganzzahligem `ord` bleiben gültig, Backup-Export und Watch-Sync tragen die Bruchwerte unverändert (PWA liest jede endliche Zahl).

### Edit (nur iPhone)

Flache Liste mit Überschriften (nicht verschiebbar, nicht löschbar) und Artikeln. `editMode` active.

Je Artikel: Checkbox, dann **zwei Zeilen** — oben Name (Tipp → Rename; leer/Abbrechen = keine Änderung; volle verfügbare Textbreite, nicht neben dem Picker), unten Dept-`Picker` (`DepartmentCatalog.knownIds`: Builtins plus `customDepartments`; volle Breite, **kein** `.fixedSize`, damit lange Titel wie „Drogerie & Haushalt“ den Namen nicht in 2–3 Zeichen pro Zeile quetschen). Daneben bleiben Langfristig-Chip (tippbar, an/aus), Dringlichkeits-Chip (tippbar, Zyklus wie Geh-Modus) und ganz rechts Import-Streifen (nur Anzeige, äußerster Trailing-Slot), plus List-Löschen und Ziehen. **Geh-Modus** bleibt eine Zeile (Checkbox + Name + beide Chips + Import, kein Picker).

**Cross-Dept-Drag** (`ItemEditing.moveRows`): Drop in jede sichtbare Abteilung inkl. `vor`/`nach`. SwiftUI-`.onMove` liefert `destination` wie `Array.move` — Index **vor** dem Entfernen der Quelle (Einfügen vor dieser Zeile, ans Ende = `count`). `moveRows` rechnet das auf die Restliste um (`postRemovalDestination`); ohne diese Umrechnung landet ein Zug nach unten auf die letzte Stelle von Abteilung A auf dem ersten Artikel von B. Abteilungswechsel setzt `item.dept` und `mappings[mappingKey(name)]`. Gruppenreihenfolge kommt weiter vom Laden-Layout, nicht von der Drop-Reihenfolge der Überschriften. Überschrift als Quelle = no-op. Dieselbe Sortierung wie im Geh-Modus: offen vor erledigt. Ziehen in jeder Stundenglas-Ansicht (`moveEditRows(…, langfr:)` übergibt die gefilterten Zeilen als `displayedRows`). Der Geh-Modus ruft dieselbe Funktion auf (`moveWalkRows`), mit der sichtbaren Zeilenliste, wenn Auge oder Stundenglas Artikel ausblenden.

## Overflow-Menü (Reihenfolge)

1. **Liste hinzufügen** — `fileImporter` nur `.txt` und `.md` (andere Endung → „Nur .txt- und .md-Dateien.“). Eine Zeile = ein Artikel; Mehrwortnamen bleiben, z. B. „Milch 1,5 %“; **kein** `SpeechItemSplitter`. Leer- und Whitespace-Zeilen weg. Anhängen an die aktuelle Liste, nicht ersetzen. Duplikat = derselbe Name nach Trim und Whitespace-Normalisierung wie `addItem`, Vergleich ohne Groß/Kleinschreibung (auch doppelt in der Datei; erledigte zählen, kein Wiederöffnen). Abteilung wie getipptes Hinzufügen (`DepartmentGuesser.guess` inkl. `mappings` / eigener Abteilungen). `imported = true`. Danach Alert „Hinweis“: „N Artikel hinzugefügt.“ und bei Duplikaten „M bereits vorhanden.“; nichts Neues → „Nichts hinzugefügt.“
2. Backup importieren…
3. Backup exportieren…
4. Backup teilen
5. Liste teilen
6. Einkaufsliste speichern
7. Untermenü **Gespeicherte Listen** (leer: disabled „Keine gespeicherten Listen“; sonst Tippen = `applySavedList`, auffüllen nicht ersetzen)
8. Untermenü **Stamm** — erstes Item immer **Gesamtliste** (`applyAllStaples`); danach ein Eintrag pro Stamm-Artikel (`applyStaple`) in der Nutzer-Reihenfolge aus `staples`
9. Erledigte löschen
10. Inbox verbinden…
11. Inbox abrufen (kein Bookmark → „Zuerst Inbox verbinden…“; iCloud-Download vor dem Lesen; leer → „Nichts abzuholen.“, kein Sheet; sonst Auswahl-Sheet, alle markiert; **Übernehmen** → „N Artikel übernommen.“; Abgewählte bleiben in der Datei; **Löschen** pro Zeile entfernt sie sofort aus `inbox.txt` ohne Import; letztes Item → Sheet zu, Datei leer; nichts gewählt → „Nichts ausgewählt.“; Abbrechen/Dismiss verwirft nur unbestätigte Auswahl, bereits geschriebene Löschungen bleiben). Optional gemuteter Dateiname, wenn verbunden.

Kein Sheet-Einstieg **Einstellungen** im Overflow — der dritte iPhone-Tab `gearshape` öffnet `SettingsSheet`. Listennahe Aktionen (Backup, Liste teilen, Speichern, Stamm, Inbox) bleiben im **…**.

Import: `fileImporter` JSON, ersetzt den Stand (kein Confirm). `imported` / `urgency` / `langfr` bleiben wie im JSON (fehlend = false / `normal` / false); Backup-Restore stempelt nicht nach. `onOpenURL` sitzt auf `EinkaufRoot` (nicht `ContentView`): Peek JSON — `todo-v3-json` / To-Do-Shape → `TodoStore` und To-Do-Tab; `kind: "einkauf-backup"` / `looksLikeBackup` → Einkauf wie bisher; sonst Fehler, nie still ins falsche Store. Widget-URL `einkauf://list` bleibt Einkaufs-Tab; `einkauf://todo` öffnet den To-Do-Tab. Unbekannte Felder ignorieren. Fehlende `staples` / `savedLists` → `[]`.

Export: `fileExporter`, Defaultname `einkauf-backup`.

Backup teilen: Temp-Datei `yyyyMMdd_HHmm-einkauf-backup.json` (`BackupShare.stampedFilename`), System-Share-Sheet (`.sheet(item:)`, immer existierende URL).

Liste teilen: A4-PDF (`ListPDF`), Dateiname `yyyyMMdd_HHmm-einkauf-{storeSlug}.pdf`. Light-Tokens der gewählten Palette (`dark: false`). Folgt dem Auge (`einkauf.iphone.hideCompleted`) und dem aktuellen Stundenglas (`einkauf.iphone.langfrFilter`, `LangfrFilter` Alle / langfristig / kurzfristig) — dieselben Artikel wie die sichtbare Liste unter diesem Filter. Erledigte ausgeblendet → nur offene Artikel; langfristig bzw. kurzfristig lässt nur passende `langfr`-Artikel. Gleiche Abteilungsreihenfolge wie `store.groups`, leere Abteilungen weg (`ListGrouping.visibleGroups`); bei Alle und sichtbaren Erledigten alle Artikel. Backup-Export bleibt die volle Liste. Titel (Dokument `kCGPDFContextTitle` und Seitenüberschrift): Alle ohne Klammern, bisheriges Format (`Einkaufsliste {Laden}`; die Seitenüberschrift behält zwei Leerzeichen vor dem Laden). langfristig: `Einkaufsliste (langfristig) {Laden}`. kurzfristig: `Einkaufsliste (kurzfristig) {Laden}`. Ein Wort in den Klammern, nie beide. Meta-Zeile `progressLabel` als `oo/xx/yy` neu aus den **gedruckten** Zeilen (`openCount`/`doneCount` der PDF-Gruppen — nur offen: `n/0/n`). Checkboxen: **leeres Quadrat** (Stroke ~1.75pt, `roundedRect` radius 2.5, kein Fill, kein Häkchen) — `done` gilt nur für Durchstreichen/Farbe; gedruckte Zeilen behalten das leere Quadrat. Leere Liste: „Noch nichts auf der Liste.“

Einkaufsliste speichern: Alert „Einkaufsliste speichern“, Feld „Name, z. B. Grillen“, max 60. Leere aktuelle Liste → „Die Liste ist leer.“ Ungültiger Name → „Bitte einen Namen eingeben.“ Snapshot inkl. erledigter Artikel, `name`+`dept`+`langfr`, ohne Häkchen.

## Einstellungen (nur iPhone, Tab)

Titel **Einstellungen**. Dritter iPhone-Tab (`gearshape`), kein Sheet, kein Fertig. Watch ohne diesen Tab. Native-Sektionen **Allgemein**, **Einkauf**, **To-Do**. Gemeinsames Gerüst mit HTML bleibt in **Einkauf** nach Backup/Inbox: Aktueller Laden → Neuer Laden → Ladenweg → **Eigene Abteilungen** (nur native) → Abteilungen hinzufügen → Stamm → Gespeicherte Listen → Wörterbuch. HTML schiebt **Alle Läden** JSON zwischen Neuer Laden und Ladenweg; Native hat dort nichts. HTML hat in v1 keine UI für `customDepartments`.

1. **Allgemein** — segmented Hell / Dunkel / System; segmented Creme / Blau. Footer: „Creme ist das Vintage-Papier, Blau die Navy-Palette. System folgt der iPhone-Einstellung für Hell und Dunkel.“ UserDefaults `einkauf.theme` / `einkauf.palette` (nicht im Backup).
2. **Einkauf** — **Backup importieren…** / **Backup exportieren…** / **Backup teilen** (`einkauf-backup`); **Archiv…** (Liste, neueste zuerst, **Zurückspielen** + Dauerhaft löschen) / **Archiv teilen** (`einkauf-archiv.json`); **Inbox verbinden…** / **Inbox abrufen** (dieselben Pfade wie Einkauf-**…**). Listen-**…** behält Backup/Inbox. **Kein** „Archiv leeren“.
3. **Aktueller Laden** — `ForEach(store.stores)`, Tippen wählt (`setStore`), Checkmark am aktuellen. **Swipe-Delete nur für `builtin == false`**. Builtin: `deleteDisabled`. Bestätigung: „Laden „{Name}“ wirklich löschen?“ Builtin-Seeds werden nie gelöscht (`StoreCatalog.delete` gibt `nil`). Löschen des aktuellen eigenen Ladens fällt auf `edeka` zurück; Seeds mergen.
4. **Neuer Laden** — Feld „Name des Ladens“ max 60, Anlegen. Footer: „Übernimmt das Layout des ausgewählten Ladens.“ (`StoreCatalog.create` kopiert `currentStore.layout`, `builtin: false`, id `s`+time36+random). Kein separater Knopf „Laden löschen“ zwischen Neuer Laden und Ladenweg.
5. **Ladenweg · {Name}** — `StoreLayout.sanitized`; `vor`/`nach` locked (`moveDisabled`, keine Pfeile/Entfernen). `sonstiges` ist **verschiebbar** (nicht locked) und folgt dem Layout-Slot — **geteilt mit HTML** (`groupItems` / `walkLayout`). `onMove` plus Nach oben / Nach unten / Entfernen für nicht-locked. Footer-Text aktuell: „Vor dem Einkauf immer vorn, Nach dem Einkauf immer hinten, Sonstiges direkt davor.“ — das lockt `sonstiges` **nicht**. HTML-Hinweis: „Sonstiges folgt der Position im Ladenweg.“ Regeneratoren dürfen `sonstiges` nicht an `nach` festkleben.
6. **Eigene Abteilungen** — Liste `state.customDepartments` (`{ id, title }`). Leer: „Noch keine eigenen Abteilungen.“ Zeile = Navigation **Abteilung bearbeiten** (Name max 60, Speichern = Rename, ID bleibt). Unten Feld „Name der Abteilung“ + **Anlegen**. Swipe-Delete und Löschen im Editor mit Confirm „Abteilung „{Titel}“ wirklich löschen?“. Löschen: alle Items, Stamm-Artikel, Saved-List-Einträge und `mappings` mit dieser `dept` → `sonstiges`; Abteilung aus **allen** Store-Layouts entfernen; Catalog-Eintrag weg. Builtins sind nicht löschbar. Neu angelegte IDs erscheinen unter **Abteilungen hinzufügen**, nicht automatisch im Ladenweg. Kein Keyword-Wörterbuch für eigene IDs (später).
7. **Abteilungen hinzufügen** — unused laut `StoreLayout.unused` inkl. eigener IDs; leer: „Alle Abteilungen sind im Layout.“ Sonst Button je Titel (`DepartmentCatalog.title`), Insert vor `nach`.
8. **Layout zurücksetzen** — builtin: Seed-Layout; eigener Laden: `["vor", "sonstiges", "nach"]`. Auch für Custom, nicht nur builtin. Eigene Abteilungen bleiben im Catalog, fallen nur aus dem Layout.
9. **Stamm-Artikel** — Name, Dept-Picker (`DepartmentCatalog.knownIds`), Löschen; Anlegen „Milch, Butter…“. Footer zu Gesamtliste. `onMove` plus Nach oben / Nach unten — Nutzer-Reihenfolge im `staples`-Array, kein Auto-ABC. Dieselbe Reihenfolge im Menü **Stamm** und bei **Gesamtliste**.
10. **Gespeicherte Listen** — leer: „Noch keine gespeicherten Listen.“ Sonst NavigationLink **Liste bearbeiten** (`SavedListEditView`: Name-Feld max 60, Artikel Name+Dept inkl. `DepartmentCatalog.knownIds`, Einträge löschen, neue Einträge anlegen). Separater Button **Übernehmen** = `applySavedList` (auffüllen, nicht ersetzen) — Tippen auf den Namen öffnet die Vorlage, nicht Apply. Swipe-Delete mit Confirm „Gespeicherte Liste „{Name}“ wirklich löschen?“ Footer: Anlass-Listen, Bearbeiten öffnet die Vorlage, Übernehmen füllt auf ohne zu ersetzen, Wischen löscht.
11. **Wörterbuch** — NavigationLink, lokal `KeywordDictionary.source`, Suche „Wort suchen“ filtert **Meine Zuordnungen** und die mitgelieferten Wörter. Oben Sektion **Meine Zuordnungen**: Zeilen aus `state.mappings` (Key = `mappingKey`/Canon ohne Menge + Dept-Picker `DepartmentCatalog.knownIds`, damit eigene Depts nicht nach `sonstiges` umgeschrieben werden). Swipe-Delete ruft `removeMapping`. Leer: „Noch keine eigenen Zuordnungen. Abteilung im Bearbeiten-Modus ändern — dann erscheint der Name hier.“ Optional **Hinzufügen** (Name + Dept → `setMapping` / `mappingKey(name)`). Darunter die mitgelieferten Gruppen nur lesen (Builtins, kein Keyword-Dictionary für eigene Abteilungen). Footer: mitgelieferte Wortliste ist fest; eigene Zuordnungen stehen im Backup als `mappings` und gewinnen beim nächsten Eintragen; Sonderregeln (TK, Eistee, Schorle, Chips, Eis) stehen nicht in dieser Liste; Korrekturen unter dem Artikelnamen (ohne Menge); das Wörterbuch selbst ändert sich nicht. Kein Netz. `setMapping` / `removeMapping` persistieren und WatchConnectivity wie andere State-Änderungen (inkl. Home-Widget-Reload).
12. **To-Do** — native-only (**To-Do Backup**). **Backup importieren…** / **Backup exportieren…** / **Backup teilen** für JSON `format: "todo-v3-json"` (`todo-liste.json`). **Archiv…** (Liste, neueste zuerst, **Zurückspielen** + Dauerhaft löschen) / **Archiv teilen** analog für `todo-archiv.json` (`yyyyMMdd_HHmm-todo-archiv.json`). `fileImporter` nur `.json`. Derselbe `TodoImport.offer` / `TodoStore.importAny`-Pfad wie To-Do-**…** und `onOpenURL`: leer → direkt setzen, sonst **Anhängen** / **Ersetzen**. Import hebt `revision` über den Peer (`max(lokal, import) + 1`) und synct. Einkauf-JSON (`kind: "einkauf-backup"`) wird mit deutschem Fehler abgelehnt, nie in `ShoppingStore` geschrieben. MD/CSV bleiben im To-Do-Overflow. To-Do-**…** Backup importieren bleibt. Archiv-JSON wird in dieser Version nicht importiert. **Kein** „Archiv leeren“.

Kein Theme in der Watch-App. Watch-Root: Palette Vintage + System-`colorScheme` (iPhone-Darstellung synct nicht).

## Watch

`TabView` **Einkauf | To-Do** (`basket` / `checklist`). Kein dritter Tab **Einstellungen**. Einkaufs-Tab: nur Geh-Modus, wie bisher. To-Do-Tab: nur Geh-Modus — kompaktes `#uid` Badge + Text (+ kompakte Person/Prio/Datum; bei erledigt **Abgeschlossen-Datum**); Tippen **nur** auf die Checkbox toggelt `completed`; Auge `todo.watch.hideCompleted` (nicht `einkauf.watch.hideCompleted`, nicht Backup, nicht iPhone); Filter auf die vom iPhone gesyncte aktuelle Liste (`todo.currentListId`, leer = Alle). Kein Edit, kein Prio-Picker, keine reopen-Pills, kein Import/Export, keine Suche, kein Sort, keine Listen-Verwaltung auf der Watch. iPhone-To-Do: siehe **To-Do**.

Navigationsleiste **ausgeblendet** (`.toolbar(.hidden, for: .navigationBar)`): `.navigationTitle("")` reserviert die Bar weiter und lässt eine Lücke unter der Uhr. Die **Systemuhr** bleibt Status und sichtbar. Inhalt direkt darunter (`VStack(spacing: 0)`): zuerst die Augen-Leiste, darunter die Titelzeile **eine Zeile** (`Text(store.state.watchTitle)`): gekürzter Ladenname + zwei Leerzeichen + `Einkauf oo/xx/yy` (`AppState.watchTitle`). Limit 6 Zeichen vor „Einkauf oo/xx/yy“; länger: 5 Zeichen + `…`. Edeka/Aldi/Rewe/Lidl/dm ungekürzt; „Eigenes Layout“ → `Eigen…`. Zähler inkl. `vor`/`nach` (`openCount/doneCount/items.count`). **Nicht** `.navigationTitle(watchTitle)`.

Geh-Zeile: links nur Checkbox + Name. Rechts L→R: Langfristig-Chip (`ItemLangfrChip`, **tippbar** wie der iPhone-Chip: `flag.fill` wenn `langfr`, sonst leere Kapsel; `toggleItemLangfr`), danach der Dringlichkeits-Chip **immer alle drei Zustände wie iPhone** — ⚡ / ↔ / ↓ (auch `normal` sichtbar als ↔, **nicht** ausblenden; nur Anzeige, nicht tippbar, kein `cycleItemUrgency`; nicht leerer Rahmen, nicht `<->`, keine ○/–; **dieselbe kompakte Kapsel**), dann ganz außen der optionale teal Import-Streifen (`theme.slate`, nur Anzeige, nie editierbar, rechtester Slot). Checkbox/Name tippen bleibt Abhaken. Abteilungsüberschriften über `DepartmentCatalog.title` / `ShoppingStore.departmentTitle` (eigene Titel synct mit `customDepartments` im `AppState`). Gruppierung darf eigene IDs nicht nach `sonstiges` falten. Kein Store-Picker, kein Edit, kein Share, kein Backup, kein Speichern, kein Wörterbuch, kein Löschen von Läden, **kein** Anlegen eigener Abteilungen auf der Watch. Digital Crown scrollt die `List`. Reihenfolge in der Abteilung wie auf dem iPhone (offen vor erledigt). Kein Ziehen, keine Sortier-UI. Leer: „Noch nichts auf der Liste.“ **Kein** In-App-Mikrofon, **kein** Diktat-Panel, **kein** `Speech.framework` / AVFoundation-Speech, **kein** `TextFieldLink` / `presentTextInputController`. Sprache nur über **Siri App Intents** — siehe **Sprach-Eingabe (Siri)**.

Auge **zuerst über der Titelzeile**, links, direkt daneben derselbe Stundenglas-Filter wie auf dem iPhone (Alle `hourglass` um 90°, langfristig `infinity`, kurzfristig `hourglass.bottomhalf.filled`, Zyklus Alle → langfristig → kurzfristig → Alle, Accessibility benennt den aktuellen Modus). `HStack { Auge; Filter; Spacer() }` — Chrome über `watchTitle` und der `List` — **nicht** in `.topBarLeading`; **nicht** `.topBarTrailing`, die Uhr überdeckt das; **nicht** in der Toolbar, Navigationsleiste ausgeblendet. Auge: kleines SF-Symbol `eye` wenn Erledigte sichtbar, `eye.slash` wenn ausgeblendet — **plain Icon**, kein gefüllter runder watchOS-Button. Schrift `.font(.caption)` / ca. 14–16pt, `.imageScale(.small)`, `.buttonStyle(.plain)`. Glyph **grün** (`theme.good`, wie die erledigten Häkchen) wenn Erledigte sichtbar (`eye`); **grau** (`theme.muted`, wie Abteilungsüberschriften) wenn ausgeblendet (`eye.slash`). **Kompakte Zeile ~18–20pt**: **kein** `.frame(minHeight: 44)` / 44pt-Tapziel auf dem Image — das erzeugt leere Bänder zwischen Auge, Titel und erstem Listenartikel. Tap-Fläche eher horizontal über `contentShape`/Padding, ohne vertikale Totfläche. Darunter die Titelzeile kompakt, eine Zeile, lesbar (`theme.ink`). List: Top-`contentMargins` 0, erster Artikel direkt unter der Titelzeile; Leerzustände ohne allseitiges `.padding()`. Accessibility „Erledigte ausblenden“ / „Erledigte einblenden“. Tippen blendet abgehakte Artikel **nur in der Watch-Gehliste** aus; die Artikel bleiben auf der Liste und im Backup. Abteilungen ohne sichtbare Artikel verschwinden. Alles erledigt und ausgeblendet: kurze Zeile „Erledigte ausgeblendet.“ (Auge bleibt oben, Titel darunter). Flag nur auf der Watch (`UserDefaults` / `AppStorage` `einkauf.watch.hideCompleted`), **nicht** im einkauf-backup, **nicht** zum iPhone (das iPhone hat `einkauf.iphone.hideCompleted`). Der Stundenglas-Filter filtert dieselbe Gehliste (Alle / nur `langfr` / nur nicht `langfr`), eigener Key `einkauf.watch.langfrFilter`, **nicht** im Backup, **nicht** zum iPhone. Leer je Modus: „Keine langfristigen Artikel.“ / „Keine kurzfristigen Artikel.“ `watchTitle` zeigt weiter `oo/xx/yy` der vollen Liste. Die Complication zeigt offene Kurzfristig (Langfristig) als `k (l)` (leer `0 (0)`, kein Schrägstrich). `watchTitle` bleibt `oo/xx/yy`.

### Watch-Complication (WidgetKit, watchOS 10)

Nur auf der **Apple Watch**, nicht auf dem iPhone-Sperrbildschirm. Kein ClockKit (`CLKComplicationDataSource` nicht vorhanden). Tippen öffnet die Watch-App (Geh-Modus-Liste, `widgetURL` `einkauf://list`).

Zähler (`ComplicationSnapshot.compactCountText`): `<kurzfristig> (<langfristig>)` = Anzahl **offener** Artikel mit `langfr == false`, in Klammern die Anzahl **offener** Artikel mit `langfr == true`. Beispiel: 3 offen kurzfristig und 2 offen langfristig → `3 (2)`. Kein Schrägstrich — der bleibt `oo/xx/yy`. Abgehakte Artikel zählen auf keiner Seite. Leere Liste und alles abgehakt: `0 (0)`, nicht `oo/xx/yy`. `progressLabel` (`oo/xx/yy` / `0/0/0`) bleibt für Watch-Titel, PDF, HTML und die iPhone-Widget-Tabelle (Offen/Erledigt/Gesamt). Titel fest **Einkauf** (`ComplicationSnapshot.titleLabel`, nicht Ladenname, nicht „Einkaufsliste“) in Rechteck, Ecken-`widgetLabel` und Inline. Circular nur Zähler. Weiter antippbar. VoiceOver: „Einkauf, 3 kurzfristig, 2 langfristig“ (auch bei `0 (0)`). Der gekürzte Ladenname (`clippedWatchStoreName`) bleibt nur im Watch-App-Titel `watchTitle`.

`accessoryCircular` darf **kein** großes System-`Text` (`.title2` / `.title3` / `.title`) für den Zähler nutzen: auf der physischen Watch passt das in Infograph/Modular compact nicht, `minimumScaleFactor` rettet accessory-Families oft nicht, und watchOS zeichnet dann ein alleinstehendes **!** statt zu kürzen. Stattdessen Gauge 0…1 (`done/total`, leer = 0) mit kleinem Zentrum (`caption`/`caption2`/ca. 11–13pt, **eine** Zeile `kurz (lang)` — kein dreizeiliges `oo`/`xx`/`yy`). `accessoryCorner`: `compactCountText` **größer** als der Titel **Einkauf** (~19pt semibold rounded vs. Caption/~11pt im `widgetLabel`), damit `kurz (lang)` unter dem gebogenen Titel lesbar bleibt; `minimumScaleFactor` für längere Zähler. Rectangular schon großer Zähler (`.title2`). Alle Families: `.containerBackground` (watchOS 10).

Familien, die auf gängigen watchOS-10-Zifferblättern und im Smart Stack vorkommen:

| Family | Inhalt |
|---|---|
| `accessoryCircular` | Gauge 0…1 (`done/total`), kleines Zentrum `kurz (lang)` (kein großes Text → sonst „!“) |
| `accessoryRectangular` | Titel **Einkauf** + `kurz (lang)` |
| `accessoryInline` | **Einkauf** + `kurz (lang)`, sonst nur der Zähler (`ViewThatFits`; leer `0 (0)`) |
| `accessoryCorner` | großer Zähler `kurz (lang)` (~19pt, leer `0 (0)`), kleiner Titel **Einkauf** im `widgetLabel` (~11pt) |

Datenquelle: dieselbe lokale Datei `einkauf-local.json` (`Persistence`, Envelope `kind: "einkauf-local"`). Watch-App und Complication teilen sie über App Group `group.net.tschelle.einkauf` (kein iCloud). Die Watch-App schreibt bei jeder `AppState`-Änderung (Artikel, Häkchen, Laden) und ruft `WidgetCenter.reloadTimelines` auf. iPhone-Änderungen kommen wie bisher per WatchConnectivity in die Watch-App und von dort in Datei + Complication. Fallback-Timeline alle 30 Minuten, falls ein Reload ausbleibt.

Kein Store-Picker, kein Edit, kein Share, kein Wörterbuch in der Complication.

### Watch-To-Do-Complication (WidgetKit, watchOS 10)

Eigene Complication `TodoComplication` / kind `TodoProgress` im selben WatchWidgets-Bundle, **neben** `EinkaufComplication` — kein Mix mit `einkauf-local.json`. Tippen: `widgetURL` `einkauf://todo` (Watch-Tab To-Do).

Label = **aktueller Listenname** (`TodoListFilter.title` aus `TodoState.lists` + `currentListId`). Fallback **Alle** bei leerer oder unbekannter ID — dieselbe Semantik wie das iPhone-Listenmenü, der Watch-Titel und das Homescreen-Widget `To Do (Alle)`. Langer Name: `lineLimit(1)` + `minimumScaleFactor`, plus Kürzung analog `clippedWatchStoreName`. Zähler nur offene Aufgaben der **aktuellen Liste** (`TodoComplicationSnapshot.make(from:currentListId:)`, `TodoCurrentList.syncedId`); bei 0 **erledigt** (auch wenn andere Listen noch offen sind). Corner: offene Anzahl ~19pt, Listenname ~11pt im `widgetLabel` (wie Einkauf-Ecke). Circular: Gauge, kleines Zentrum, kein `.title2` — nur die Zahl, kein Listenname. `configurationDisplayName` bleibt **To Do** (Widget-Galerie). Datenquelle `todo-local.json` (`TodoPersistence` / `TodoCodec`, `kind: "todo-local"`) plus App-Group `todo.currentListId`. Reload: `WatchComplicationReload.todoTimelines()` nach `TodoStore`-Persist und nach WC-`currentListId`. iPhone-Homescreen-Widget kombiniert Einkauf + To-Do (aktuelle Liste); Labels dort unverändert (`Einkaufsliste` / `To Do (<Liste>)`); keine eigene To-Do-only Complication auf dem iPhone.

### iPhone-Widget (WidgetKit, iOS 17)

Nur auf dem **iPhone-Homescreen**, nicht auf der Watch und nicht auf dem Sperrbildschirm. Zwei Domains in **einem** Widget: Einkauf und To-Do der **aktuellen Liste** (`todo.currentListId` / AppStorage `todo.iphone.currentListId`, in die App Group gespiegelt). **Keine** Aufschlüsselung nach mehreren To-Do-Listen (auch nicht in Large). **Small-Einkauf** zeigt denselben kompakten Zähler wie die Watch-Complication: `kurzfristig (langfristig)` (`HomeWidgetSnapshot.einkaufLangfrLabel`, nur offene Artikel, leer `0 (0)`, kein Schrägstrich). **Small-To-Do** und die Tabelle mittel/groß bleiben `oo/xx/yy` = offen / erledigt / gesamt (To-Do wie `TodoListFilter.progressLabel`; Einkauf-Spalten wie `AppState.progressLabel`, inkl. `vor`/`nach`). Leere Tabellen-Domain: `0/0/0`, weiter antippbar.

| Family | Inhalt |
|---|---|
| `systemSmall` | Zwei **gestapelte Blöcke** (Abstand dazwischen, Leerzeilen-Gefühl). Pro Domain: Label in **eigener Zeile**, darunter der Zähler volle Breite — nicht Label und Zähler nebeneinander. Einkauf: `Einkaufsliste` (passt nicht → **Einkauf**, `ViewThatFits`), Zähler `kurz (lang)`. To-Do: `To Do (<Listenname>)`, Zähler `oo/xx/yy`. Labels Caption, `lineLimit(1)`. Zähler Headline rounded semibold, monospaced, unter dem Label. Leere oder unbekannte Listen-ID → `To Do (Alle)`. Ein Tap (`widgetURL` `einkauf://list`). |
| `systemMedium` / `systemLarge` | Mini-Tabelle: Zeilen **Einkauf** und **To Do (<Listenname>)**, Spaltenköpfe **Offen** / **Erledigt** / **Gesamt**. Tippen auf die Einkaufs-Zeile → `einkauf://list`; To-Do-Zeile → `einkauf://todo`. |

Datenquellen über App Group `group.net.tschelle.einkauf` (kein iCloud, kein Netz): `einkauf-local.json` (`Persistence`) und `todo-local.json` (`TodoPersistence`) plus die aktuelle Listen-ID. Timeline-Provider liest beide Dateien (kaputtes/leeres JSON → Seed bzw. empty, kein Crash). Die iPhone-App spiegelt die Listenwahl (`TodoCurrentList.syncIphoneToAppGroup`) und fordert nach Einkauf-**und** To-Do-Persist sowie bei Listenwechsel einen Widget-Reload an. `HomeWidgetReload` zieht Requests zusammen (trailing Debounce ~250 ms, **ein** `reloadTimelines` pro Burst, nicht auf dem Main-Thread) — `persistQuietly` schreibt weiter sofort und noch einmal debounced (~80 ms); nur der Widget-Reload ist coalesced (Build 70, Hang-Fix). Fallback-Timeline alle 30 Minuten.

Kein Store-Picker, keine offenen Artikelzeilen, kein per-Liste-Raster.

## Sprach-Eingabe (Siri)

Sprache ist **kein** In-App-Mikrofon. Es gibt keinen Hold-to-Talk-Button, kein `Speech.framework`, kein `TextFieldLink`, kein `presentTextInputController` und kein In-App-`TextField` zum Diktat — diese Pfade sind bewusst tot. Stimme läuft nur über **Siri App Intents** auf iPhone (`Einkauf`) und Watch (`EinkaufWatch`) für **beide** Domains: `EinkaufAddItemsIntent` (**besorgen**) und `TodoAddItemsIntent` (**Todo**) in **einem** `EinkaufShortcuts` (`AppShortcutsProvider`; Apple erlaubt nur eine Conformance). Die Phrasen bleiben getrennte Ein-Token-Trigger. Shared: `SpeechItemSplitter.swift`, `SiriPendingAdds.swift`, `TodoSiriPendingAdds.swift`, `EinkaufAddItemsIntent.swift`, `TodoAddItemsIntent.swift` — in beiden App-Targets, nicht in den Widgets, Intents nicht im SPM-Paket.

Zwei-Wort-Kappen (Siri begrenzt Capture nach zwei Phrase-Tokens auf zwei Wörter) sind für Einkauf und To-Do gleich gelöst: **ein** Content-Token in der Phrase; To-Do zusätzlich Watch-`shortTitle` **Todo** und Watch ohne `requestValueDialog` — Verlauf unten.

### Was funktioniert

Phrase mit **App-Namen** (`\(.applicationName)`) plus Trigger **besorgen**. Apple erlaubt in Shortcut-Utterances nur `AppEntity` und `AppEnum` — **kein** freies `String` (`items`) in der Phrase; die Utterance muss **genau einmal** den App-Namen enthalten. Entdeckungs-Phrasen ausschließlich **besorgen** (nicht Bring-typisch „Artikel hinzufügen“, nicht „Einkauf“ allein als Cue):

- „{App} besorgen“
- „Besorgen mit {App}“
- „{App} zum Besorgen“

`shortTitle` „Besorgen“, Icon `cart.badge.plus`. Beispiel: „Hey Siri, Einkauf besorgen“ → Siri fragt „o“ (`requestValueDialog` „o“) → Nutzer spricht oder tippt Artikel, z. B. „Milch, Butter und Eier“. Parameter-Titel **Artikel**. iOS reserviert „besorgen“ **nicht** OS-weit; die Phrase ist Best Effort gegenüber Bring/Notizen.

Split wie `SpeechItemSplitter`: Komma, Semikolon, Zeilenumbruch, ` und `, ` sowie `; trimmen; Mengenwörter bleiben am Namen („zwei Eier“). Führendes `Einkauf:` / `Einkauf` / `Besorgen:` / `Besorgen` wird in `perform()` abgestreift (`SpeechItemSplitter.strippingTriggerPrefix`). Getippt darf die Antwort weiter mit `Einkauf:` beginnen. Jeder Teil derselbe Pfad wie getipptes Hinzufügen (`DepartmentGuesser` + `mappings`). `parameterSummary` darf `$items` zeigen (Intent-UI, nicht Utterance). `openAppWhenRun = false` auf beiden Plattformen.

**iPhone:** Intent legt `ShoppingStore(enableSync: true)` an und ruft `addItems(fromSpeech:)` — Persist + WatchConnectivity. Die laufende App zieht den neueren Disk-Stand bei `scenePhase == .active` nach (`reloadFromPersistenceIfNewer`). Siri-Dialog: „1 Artikel hinzugefügt.“ / „3 Artikel hinzugefügt.“ / leer → „Keine Artikel erkannt.“ `perform()` wirft nicht; Fehler → Dialog „Speichern fehlgeschlagen.“

**Watch:** Intent konstruiert **keinen** `ShoppingStore` und schreibt **keinen** vollen `AppState` (`Persistence.write`). `perform()` gibt ein schlichtes `IntentResult` **ohne** `ProvidesDialog` / `throws` zurück: zuerst `SiriPendingAdds.enqueue`, dann `return .result()`. Pending-Queue **primär** in `UserDefaults(suiteName: Persistence.appGroupId)` — Suite genau `group.net.tschelle.einkauf`, Key `einkauf.siriPendingAdds` (zuverlässiger zwischen Siri- und App-Prozess als eine Seitendatei). Datei `einkauf-siri-pending.json` nur als Spiegel unter der **expliziten App-Group-Container-URL** (`Persistence.appGroupContainerURL` / `Einkauf/`), nie Application Support eines anderen Prozesses. Suite `nil` → Fallback nur auf diese Container-Datei. Die Watch-App drain't `consumeSiriPendingAdds()` beim Aktivwerden (`scenePhase == .active`) **und** bei `WatchListView.onAppear` / Root-`.task`: `addItems(fromSpeech:)` auf dem **live** Store, Persist+Sync, Complication-Reload. Nach Siri die Watch-App einmal öffnen, falls die Phase verpasst wurde.

### To-Do Siri (`TodoAddItemsIntent`)

Trigger **Todo** (ein Wort, nicht **To Do** mit Leerzeichen, nicht **besorgen**). Siri-App-Shortcut-Phrasen mit zwei Inhaltstokens (`To Do`) begrenzen die danach gesprochene Aufgabe hart auf zwei Wörter — deshalb dasselbe Muster wie Besorgen: **ein** Content-Token. Phrasen mit genau einem App-Namen:

- „{App} Todo“
- „Todo mit {App}“
- „{App} zum Todo“
- „{App} Aufgaben“ (alternativer Ein-Token-Trigger)

`shortTitle` **„Todo“** (ein Token wie die Phrase — Watch-Siri keyed oft auf `shortTitle`; zwei Tokens `To Do` cappt Diktat auf zwei Wörter). Icon `checklist`. Shortcut in `EinkaufShortcuts` (kein zweiter Provider). iPhone-Nachfrage **„o“** (`requestValueDialog` „o“, wie Einkauf). watchOS: **kein** `requestValueDialog` — Siri nutzt die generische Freitext-Nachfrage (Custom-Dialog filtert/kürzt Free-Form auf der Watch). Parameter-Titel **Aufgaben**. Beispiel: **„Hey Siri, Einkauf Todo“** → iPhone fragt „o“, Watch den generischen Prompt → Aufgabe sprechen. Nach dem Update: Shortcut in Kurzbefehle löschen und neu anlegen, dann **„Auf Apple Watch anzeigen“** erneut aktivieren (sonst bleibt der gecachte Watch-Shortcut). `parameterSummary` ist **ein Token** `Todo \(.$items)` — analog Einkauf `Besorgen \(.$items)`. `openAppWhenRun = false`. Führendes `To Do` / `To-Do` / `todo` / `Todo` / `Aufgaben:` / `Aufgaben` wird abgestreift (`SpeechItemSplitter.strippingTodoTriggerPrefix`). Split wie Einkauf (`und` / Komma), **nicht** an Leerzeichen — „Rechnung bezahlen“ bleibt eine Aufgabe, „Katze füttern und Müll rausbringen“ zwei. iPhone: `TodoStore(enableSync: true)` + `addItems(fromSpeech:)`, Dialog „1 Aufgabe hinzugefügt.“ / „Keine Aufgaben erkannt.“ Person/Prio bleiben leer — auf dem iPhone danach **Edit** / `TodoEditSheet`. Watch: **kein** `TodoStore` im Intent; Queue `todo.siriPendingAdds` / Datei `todo-siri-pending.json` (nicht die Einkauf-Queue); Drain auf dem live Store beim Aktivwerden und `WatchTodoListView.onAppear`. Neue Aufgaben bekommen dasselbe `listId` wie die aktuelle Listenwahl (iPhone `todo.iphone.currentListId`, Watch gesynctes `todo.currentListId`; Alle → kein `listId`).

`makeID` (Item / SavedList / StoreCatalog) kodiert Epoch-Millis als **`Int64`**. watchOS `arm64_32` hat 32-bit `Int`; `Int(Date().timeIntervalSince1970 * 1000)` crasht sonst fatal in `Item.makeID` beim Drain (`consumeSiriPendingAdds`) und bei jedem neuen Item.

### Warum / Verlauf (wie wir es gelöst haben)

1. **Hold-to-Talk + Speech.framework** — Modul / `Speech.h` fehlt in dieser watchOS-Toolchain (Linken, ObjC-Bridge, Swift-`import Speech`: alles gescheitert). Deshalb kein Speech, kein In-App-Mikro.
2. **System-Diktat** (`presentTextInputController`, `TextFieldLink`, In-App-`TextField`) — Watch-Prozess beendet sich nach Fertig / Übernehmen.
3. Deshalb **Siri App Intents** statt In-App-Sprache.
4. Shortcut-Phrasen können kein freies `String` einbetten (Apple: nur `AppEntity` / `AppEnum`). Utterance braucht `applicationName`. Trigger **besorgen**, damit Siri nicht Bring oder Notizen nimmt. Die Nachfrage ist absichtlich **„o“** (`requestValueDialog` „o“) — nicht „ok“ und nicht ein langer Fragesatz; Siri soll nach der Phrase sofort den Artikel entgegennehmen.
5. Der Watch-Intent darf **keinen** `ShoppingStore` / vollen `AppState` bauen, **kein** `openAppWhenRun = true`, keine schweren Dialoge (`ProvidesDialog`) — sonst stiller Abbruch oder Crash, sobald der Artikel erkannt ist.
6. Deshalb Pending-Queue in der App Group; der live Store konsumiert später (`consumeSiriPendingAdds` beim Aktivwerden / `onAppear` / `.task`).
7. `makeID` **muss** Epoch-Millis als **`Int64`** nehmen. Auf der Watch ist `Int` 32-bit (`arm64_32`); ein Cast der Epoch-Millis nach `Int` overflowed und macht `consumeSiriPendingAdds` in `Item.makeID` fatal.
8. **To-Do-Phrase zwei Tokens** — Entdeckungs-Phrasen mit `To Do` (Leerzeichen) cappt Siri die gebundene Aufgabe auf genau zwei Wörter (3/4/5-Wort-Sätze wurden auf 2 gekürzt; `parameterSummary` `Todo \(.$items)` allein hat das nicht gelöst). Fix wie Besorgen: **ein** Phrase-Token `Todo`. Gesprochen **„Hey Siri, Einkauf Todo“**.
9. **Watch-Siri weiter zwei Wörter** — iPhone akzeptierte nach dem Phrase-Fix 3+ Wörter; Watch blieb bei 2. Ursachen: `shortTitle` „To Do“ (zwei Tokens; Watch keyed oft darauf) und watchOS-`requestValueDialog` „o“ (Custom-Dialog filtert Free-Form). Fix: `shortTitle` **Todo**; watchOS lässt `requestValueDialog` weg (generischer Prompt); iPhone behält **„o“**. Nach Install Shortcut löschen/neu und **„Auf Apple Watch anzeigen“** erneut.

## iCloud-Inbox (Zweitgerät)

**Geliefert (Phasen 1–3).** Haupt-iPhone: **Inbox verbinden…** (Dateien-Picker → Security-scoped Bookmark auf `inbox.txt`). **Inbox abrufen:** iCloud-Download anstoßen (`InboxCloudDownload` / `startDownloadingUbiquitousItem`, nur ubiquitäre URL; Fehler „läuft schon“ ignorieren), kurz pollen (`Task.sleep`, Timeout wenige Sekunden), dann Lesen (`Data(contentsOf:)`) → Auswahl-Sheet (`InboxRetrieveSheet`, alle markiert) → ausgewählte Zeilen `ShoppingStore.addItems(fromSpeech:imported: true)` → Datei nur noch Abgewählte (leer, wenn alle übernommen). Timeout liest den lokalen Stand; Fehler nur wenn die Datei wirklich unlesbar ist. Kein persistenter `NSMetadataQuery`. **Löschen** pro Zeile: Swipe `.onDelete` und Papierkorb, schreibt `inbox.txt` sofort ohne Import; letztes Item schließt das Sheet. Zwei Kurzbefehle auf dem **Zweit-iPhone** — **Einkauf-Inbox eintragen** und **Einkauf-Inbox vorlesen**, Schritt-für-Schritt unter **Kurzbefehl (Phase 3)**. Keine `.shortcut`-Binärdatei im Repo. **Nur Einkauf** — nie To-Do. Transport: eine geteilte **iCloud-Drive**-Datei. Kein Server, kein CloudKit Shared DB, kein Dropbox/kDrive, kein iCloud-Entitlement (Files-Picker + Bookmark). **Optional offen:** Phase 4 (concurrent Append) — kein v1-Ziel.

Zweit-iPhone spricht Artikel per Kurzbefehl in die Datei. Haupt-iPhone holt sie per Tipp **Inbox abrufen** in `ShoppingStore` — Splitter und Guesser wie Siri **besorgen** (`SpeechItemSplitter` + `DepartmentGuesser.guess` / `mappings`), aber **`imported: true`** (`addItems(fromSpeech:imported: true)`). Siri **besorgen** bleibt `imported: false`. Die Datei enthält **nur noch nicht abgeholte** Zeilen. Nach **Übernehmen** schreibt die App die Datei ohne die übernommenen Zeilen (Abgewählte bleiben; alle übernommen → leer wie `Data()`). **Löschen** im Sheet schreibt die restlichen Zeilen sofort (kein Import, nicht in `ShoppingStore`). Abbrechen / Dismiss verwirft nur unbestätigte Auswahl; bereits geschriebene Löschungen bleiben. Keine Statusfelder `picked` / `pending` in der Datei. Alles in der Datei = noch nicht abgeholt.

App-Group-Stores bleiben lokal (`einkauf-local.json` / `todo-local.json`, **kein** iCloud für den Store). Inbox ist eine **fremde** Drive-Datei, per Dateien-Picker gebunden.

### Produkt / Format

| | |
|---|---|
| Ordner | `Einkauf-Inbox` in iCloud Drive |
| Datei | `inbox.txt`, UTF-8 |
| Inhalt | eine Artikelzeile pro Zeile; trimmen; leere Zeilen überspringen |
| Header | **kein** Pflicht-Header — nur Zeilen, einfacher für Kurzbefehle. Parser darf eine erste Zeile `# einkauf-inbox v1` ignorieren, falls jemand sie setzt; v1 und Shortcut schreiben sie nicht |
| Schreibrecht | Zweit-Apple-ID darf anhängen |
| Status | **keine** Felder in der Datei |

**Ablauf (Phasen 1–3 geliefert; optional offen: Phase 4 concurrent Append):**

1. Kurzbefehl **Einkauf-Inbox eintragen** auf dem Zweit-iPhone: **Text diktieren** + **An Textdatei anhängen** (Modus **Anfügen**, **Neue Zeile** an) hängt die Phrase an dieselbe geteilte `inbox.txt` — Rezept **Kurzbefehl (Phase 3)**. **Einkauf-Inbox vorlesen** spricht denselben Dateiinhalt (noch nicht Abgeholte) und ändert die Datei nicht. Split erst in der App (`InboxParser` + `SpeechItemSplitter`).
2. Auf dem Haupt-iPhone **Inbox abrufen** (Einkauf-Overflow **…**): kein Bookmark → Alert „Zuerst Inbox verbinden…“. Sonst Bookmark auflösen, Security-Scope **vor dem Lesen** starten und über die Sheet-Lebensdauer halten (`beginRetrieve` / `withResolvedURL`). Ist die URL ubiquitäre iCloud-Drive-Datei: `startDownloadingUbiquitousItem(at:)` (Fehler „läuft schon“ ignorieren), Download-Status wenige Sekunden pollen (`Task.sleep`, nicht `Thread.sleep`), danach `Data(contentsOf:)` wie bisher. Timeout → lokalen Stand lesen; Fehler nur wenn wirklich unlesbar. `InboxParser` überspringt Leerzeilen und `# …`-Kommentarzeilen (inkl. optionalem `# einkauf-inbox v1`), trimmt, streift UTF-8-BOM. Leer → „Nichts abzuholen.“, kein Sheet. Sonst Sheet `InboxRetrieveSheet`: alle Zeilen markiert, umschalten per Tipp. **Übernehmen:** ausgewählte Zeilen mit Newline joinen und durch `ShoppingStore.addItems(fromSpeech:imported: true)` — Split wie Siri (Komma, Semikolon, ` und `, Zeilenumbruch), Abteilung über `DepartmentGuesser` + `mappings`, neu angelegte Artikel `imported`. Persist + WatchConnectivity wie getipptes Hinzufügen / Siri-iPhone. Nichts markiert → „Nichts ausgewählt.“, Datei unverändert, Sheet bleibt. **Löschen** (Swipe `.onDelete` und Papierkorb): Zeile sofort aus `inbox.txt` entfernen, **ohne** Import / `ShoppingStore`; Sheet-Liste und Auswahl nachrücken; letztes Item → Datei leer, Sheet zu. Abbrechen / Dismiss → nur unbestätigte Auswahl verwerfen; bereits geschriebene Löschungen bleiben; Scope endet.
3. App schreibt die Datei **ohne die gerade übernommenen Zeilen** zurück (nur Abgewählte, eine Zeile pro Artikel, UTF-8, atomic). Alle übernommen → Datei **leer** (`Data()`). Concurrent Append während des Abrufs ist kein v1-Ziel — neue Zeilen in diesem Fenster können verloren gehen (Phase 4). Optionalen `#`-Header behält v1 nicht. Feedback „N Artikel übernommen.“ Scope nach Schreiben beenden.

### Nicht-Ziele (v1)

- Android
- andere Clouds (Dropbox, kDrive, WebDAV, eigener Server)
- To-Do-Inbox
- Hintergrund-Pull ohne Tipp (kein stiller Import beim App-Start)
- Live-Sync der ganzen Einkaufsliste über iCloud / CloudKit Shared DB
- Watch-Inbox, Widget-Inbox

### Was du tun musst

Wann / wo / wie — nur die Schritte, die **du** machst. **Inbox verbinden…** und **Inbox abrufen** (Auswahl + **Löschen** ohne Import) sind in der App. Die zwei Kurzbefehle baust **du** einmal auf dem Zweit-iPhone nach dem Rezept **Kurzbefehl (Phase 3)**.

#### Einmalig (Setup)

1. **Ordner und Datei anlegen.** **Wann:** einmal, bevor irgendetwas synct. **Wo:** Haupt-iPhone, App **Dateien**. **Wie:** iCloud Drive → Ordner `Einkauf-Inbox` anlegen → darin leere Datei `inbox.txt` anlegen (UTF-8, leer).
2. **Mit der Zweit-Apple-ID teilen.** **Wann:** danach. **Wo:** dieselbe Dateien-App auf dem Haupt-iPhone. **Wie:** Ordner (oder die Datei) teilen, **Schreibrecht** für die Zweit-Apple-ID.
3. **Einladung annehmen.** **Wann:** sobald die Freigabe da ist. **Wo:** Zweit-iPhone, Dateien / Mail / Nachrichten. **Wie:** Einladung annehmen; Ordner muss unter iCloud Drive sichtbar und beschreibbar sein. kDrive/Dropbox sind irrelevant (v1 nur iCloud Drive).
4. **Inbox verbinden…** **Wann:** jetzt. **Wo:** Einkauf-App auf dem **Haupt-iPhone**, Overflow **…** (nicht To-Do). **Wie:** einmal **Inbox verbinden…** → Dateien-Picker auf genau diese `inbox.txt` (`.plainText` / `public.text` / `.txt`, Security-scoped Bookmark). Nicht To-Do-Dateien, nicht ein Backup-JSON. Danach **Inbox abrufen** (Auswahl; **Löschen** ohne Import).
5. **Kurzbefehle bauen.** **Wann:** jetzt (Rezept unten). **Wo:** Zweit-iPhone, App **Kurzbefehle**. **Wie:** einmal die zwei Kurzbefehle **Einkauf-Inbox eintragen** und **Einkauf-Inbox vorlesen** nach **Kurzbefehl (Phase 3)** anlegen; beide auf **dieselbe geteilte** `inbox.txt` (Anhängen per **An Textdatei anhängen**, nicht „Dateien auswählen + Datei sichern“). Keine Binärdatei zum Import — Aktion für Aktion nachbauen.

Ohne Schritt 1–3 funktioniert nichts. Schritt 4 und 5 sind in Build 62 enthalten; Schritt 5 ist das Rezept in dieser Datei.

#### Alltag Zweit-iPhone

- **Einkauf-Inbox eintragen** → Artikel diktieren → die Phrase wird als eine Zeile an `inbox.txt` **angehängt**. Optional „Artikel vorgemerkt.“
- **Einkauf-Inbox vorlesen:** alles, was in der Datei steht, ist **noch nicht abgeholt**. Datei bleibt unverändert. Kein „erledigt“ in der Datei. Leer → „Nichts abzuholen.“

#### Alltag Haupt-iPhone

- In der Einkauf-App **Inbox abrufen** tippen.
- Sheet mit den Zeilen: alle markiert. Einzelne abwählen, dann **Übernehmen** (oder **Abbrechen** / wegwischen — unbestätigte Auswahl verwerfen).
- **Löschen** (Swipe oder Papierkorb) entfernt die Zeile sofort aus `inbox.txt`, ohne sie zu importieren. Letztes Item schließt das Sheet.
- Übernommene Artikel landen auf der aktuellen Einkaufsliste (Splitter + Guesser + Wörterbuch wie Siri **besorgen**, aber `imported: true`).
- Datei enthält danach nur die Abgewählten — leer, wenn alle übernommen oder gelöscht. Bereits gelöschte Zeilen bleiben weg, auch nach **Abbrechen**.

#### Nicht deine Aufgabe / Agent baut

- Phasen 1–3: App-UI (**Inbox verbinden…**, Bookmark, **Inbox abrufen** mit Auswahl, **Löschen** pro Zeile ohne Import) und zwei Kurzbefehle — Rezept unter **Kurzbefehl (Phase 3)** (kein `Docs/Einkauf-Inbox-Kurzbefehl.md`, keine `.shortcut`-Binärdatei). Parser-Grundtests (leer, Kommentare, Items, BOM) plus Partition ausgewählt/Rest plus Entfernen/Selection-Shift.
- **Optional offen — Phase 4:** concurrent Append während des Abrufs, Bookmark ungültig. Kein v1-Ziel.

### Kurzbefehl (Phase 3)

Einmal auf dem **Zweit-iPhone** in der App **Kurzbefehle** nachbauen. **Zwei** getrennte Kurzbefehle — bestätigt auf **iOS 26** (Gerät):

1. **Einkauf-Inbox eintragen** — diktieren und an dieselbe `inbox.txt` **anhängen**
2. **Einkauf-Inbox vorlesen** — dieselbe Datei vorlesen, ohne sie zu ändern

Kein `.shortcut` im Repo. Aktionsnamen wie in iOS 26 auf Deutsch (englische Bezeichnung in Klammern, wo die Suche hilft). Suche jede Aktion über das **+** / Suchfeld.

**Nicht im Kurzbefehl teilen.** Eine diktierte Phrase wird **eine Zeile** (so wie **An Textdatei anhängen** sie schreibt). Die Haupt-App **Inbox abrufen** führt `InboxParser` + `addItems(fromSpeech:)` / `SpeechItemSplitter` aus (Komma, Semikolon, ` und `, ` sowie `, Zeilenumbruch). Der Kurzbefehl schreibt **keinen** `#`-Header. Die Datei bleibt **nur noch nicht Abgeholte**.

Altes Rezept (ein Menü-Kurzbefehl **Einsprechen** / **Vorlesen**, **Datei holen**, **Text ersetzen** / **Text teilen**, Read-Modify-Write per **Datei sichern**) nicht nachbauen — auf iOS 26 gilt nur der Ablauf unten.

#### A. Einkauf-Inbox eintragen

**Wann:** einmal anlegen, danach im Alltag zum Vormerken. **Wo:** Zweit-iPhone, App **Kurzbefehle**. **Wie:**

1. **+** → Name oben **Einkauf-Inbox eintragen** (nicht „besorgen“, nicht „Todo“).
2. Aktion **Text diktieren** suchen und einfügen. Anhalten, wenn die Phrase fertig ist. Beispiel: „Milch, Butter und zwei Eier“ — bleibt **eine** Zeile.
3. Aktion **An Textdatei anhängen** (iOS EN: **Append to Text File**). Suche `anhängen` / `anfügen` / `Append`. **Nicht** „Dateien auswählen + Datei sichern“ zum Anhängen.
4. Modus **Anfügen** (Append) an. **Neue Zeile** an.
5. Speicherort: oft Default **Kurzbefehle**. Darauf tippen → **Ersetzen** (Replace) → geteilten Ordner **Einkauf-Inbox** in iCloud Drive (**Geteilt**) wählen → **Öffnen**. Das ist derselbe Ordner wie auf dem Haupt-iPhone, nicht eine Kopie unter **Kurzbefehle**.
6. Dateipfad / Dateiname genau **`inbox.txt`** (mit `.txt`).
7. Optional **Text sprechen** „Artikel vorgemerkt.“
8. Erster Lauf kann Mikrofon- und Dateizugriff verlangen — erlauben.

Ohne **Ersetzen** auf den geteilten Ordner schreibt der Kurzbefehl ins eigene iCloud Drive / **Kurzbefehle**. Das Haupt-iPhone sieht dann nichts.

**Append:** **An Textdatei anhängen** mit **Anfügen** + **Neue Zeile** ist der bestätigte Weg. Existiert `inbox.txt` im gewählten Ordner, wird die Phrase angehängt. Existiert sie nicht, legt die Aktion eine **neue** Datei an — dann muss der Ort der geteilte `Einkauf-Inbox`-Ordner sein, sonst entsteht eine Parallel-`inbox.txt` unter **Kurzbefehle**.

Gleichzeitiges **Inbox abrufen** auf dem Haupt-iPhone während des Anhängens kann Zeilen verlieren (Phase 4). Im Alltag: erst eintragen und warten, dann auf dem Hauptgerät abrufen.

#### B. Einkauf-Inbox vorlesen

**Wann:** nach dem Eintragen, bevor das Haupt-iPhone abruft. **Wo:** Zweit-iPhone, App **Kurzbefehle**. **Wie:** dieselbe Datei wie eintragen — derselbe Ordner `Einkauf-Inbox`, dieselbe `inbox.txt`. Vorlesen ändert die Datei nicht.

1. **+** → Name **Einkauf-Inbox vorlesen**.
2. Aktion **Dateien auswählen**. Einmal auf die geteilte `inbox.txt` zeigen (iCloud Drive → **Geteilt** → `Einkauf-Inbox` → `inbox.txt`). **Jedes Mal fragen** aus. Datei-Chip sichtbar.
3. Text holen (Datei-Inhalt; Suche „Text holen“ / „Text aus Eingabe holen“).
4. **Wenn** leer / kein Wert: **Text sprechen** „Nichts abzuholen.“ **Sonst:** **Text sprechen** den Dateiinhalt.

Gleichwertig ist jede Kette, die **dieselbe** Datei liest (gleicher Ordner, gleiche `inbox.txt`) und spricht — ohne die Datei zu schreiben.

Alles Vorgelesene ist weiterhin **noch nicht abgeholt**, bis das Haupt-iPhone **Inbox abrufen** tippt.

#### C. Siri und Homescreen (optional)

- Je Kurzbefehl-Details (**ⓘ**): **Mit Siri verwenden** — z. B. „Einkauf Inbox eintragen“ / „Einkauf Inbox vorlesen“. Nicht **besorgen**, nicht **Todo**.
- Optional **Zum Home-Bildschirm**.

#### D. Schnelltest (ohne Raten)

1. Zweit-iPhone: **Einkauf-Inbox eintragen** → „Milch, Butter und zwei Eier“. Optional Sprache: „Artikel vorgemerkt.“
2. App **Dateien** auf dem Zweit-iPhone: geteilte `Einkauf-Inbox/inbox.txt` hat **eine** Zeile `Milch, Butter und zwei Eier` — angehängt, nichts überschrieben, kein `#`-Header. Nicht die Kopie unter **Kurzbefehle**.
3. **Einkauf-Inbox vorlesen** spricht diese Zeile (nicht „Nichts abzuholen.“). Datei unverändert.
4. Haupt-iPhone, Einkauf-**…** → **Inbox abrufen** → Auswahl-Sheet, die Zeile markiert → **Übernehmen** → „3 Artikel übernommen.“ Liste hat die drei Artikel (Abteilung wie Siri **besorgen**; Split in der App). Datei danach leer. Eine Zeile abwählen → die bleibt in `inbox.txt`. **Löschen** einer Zeile entfernt sie aus der Datei, ohne sie zu importieren.
5. Zweit-iPhone **Einkauf-Inbox vorlesen** → „Nichts abzuholen.“
6. Noch einmal **eintragen** „Brot sowie Milch“, danach erneut **eintragen** „Eier“. Datei hat zwei Zeilen — das zweite Anhängen hat die erste **nicht** gelöscht.

#### E. Wenn etwas schiefgeht

| Symptom | Ursache | Fix |
|---|---|---|
| Haupt-iPhone „Nichts abzuholen.“, Dateien / Zweit-iPhone zeigen Zeilen | iCloud-Datei noch nicht lokal; Abruf las den Placeholder | Build 73: `startDownloadingUbiquitousItem` + kurzes Poll vor `Data(contentsOf:)`; Timeout liest den lokalen Stand |
| Haupt-iPhone „Nichts abzuholen“, Dateien-App auf dem Zweitgerät zeigt die Zeilen | Kurzbefehl hat in den Default-Ordner **Kurzbefehle** geschrieben, nicht in die geteilte Datei | Speicherort **Ersetzen** → **Geteilt** / `Einkauf-Inbox`; Dateiname genau `inbox.txt` |
| `inbox.txt` fehlt unter Geteilt, taucht aber unter **Kurzbefehle** auf | **An Textdatei anhängen** hat eine neue Datei im eigenen Ordner angelegt | Ordner auf geteiltes `Einkauf-Inbox` **ersetzen**; Dateiname mit `.txt` |
| Dateiname ohne Endung / `inbox` statt `inbox.txt` | Aktion legt `inbox` ohne `.txt` an — App verbindet `inbox.txt` | Dateipfad genau **`inbox.txt`** |
| Alte vorgemerkte Zeilen weg nach dem zweiten Eintragen | nicht **Anfügen**, oder doch **Datei sichern** mit Überschreiben | Aktion **An Textdatei anhängen**, Modus **Anfügen**, **Neue Zeile** an |
| Nach Abruf nur ein Artikel „Milch, Butter und zwei Eier“ | Split fehlt in der App (nicht im Kurzbefehl) | Haupt-App **Inbox abrufen** muss `addItems(fromSpeech:)` / `SpeechItemSplitter` nutzen |
| Siri nimmt Bring / die App **besorgen** | Phrase kollidiert | Siri-Name **Einkauf Inbox eintragen** / **vorlesen**, nicht **besorgen** |

### Phasen

- [x] **Phase 1** — Spec nur hier in `Description.md` (kein `Docs/InboxIntegration.md`, kein Build-Bump).
- [x] **Phase 2** — App-UI auf dem Haupt-iPhone (Build 59): **Inbox verbinden…** (Dateien-Picker → `inbox.txt`). **Inbox abrufen** (Build 60): Auswahl-Sheet, ausgewählte → `addItems(fromSpeech:)`, Abgewählte bleiben in der Datei. **Löschen** pro Zeile ohne Import (Build 61). iCloud-Download vor dem Lesen (Build 73). Nur Einkauf-Tab. Parser-Grundtests.
- [x] **Phase 3** — zwei Kurzbefehle **Einkauf-Inbox eintragen** / **Einkauf-Inbox vorlesen** (Rezept überarbeitet für iOS 26 / echtes Gerät); Anhängen per **An Textdatei anhängen**; Split in der App (`SpeechItemSplitter`). Rezept in dieser Datei unter **Kurzbefehl (Phase 3)**. Kein Build-Bump, keine `.shortcut`-Binärdatei.
- [ ] **Phase 4** (optional, nicht v1) — concurrent Append während **Inbox abrufen**, Bookmark ungültig. Parser-Grundtests (leer, Kommentare, Items, BOM) liegen in Phase 2.

## Abteilungen `Department` + `DepartmentCatalog`

Builtin-IDs nicht ändern: `vor` Vor dem Einkauf; `obst` Obst & Gemüse; `brot` Brot & Backwaren; `bedienung` Fleisch, Wurst, Käse; `kuehlung` Kühlregal; `tiefkuehl` Tiefkühl; `trocken` Trockenwaren; `suess` Süßwaren & Snacks; `getraenke` Getränke; `drogerie` Drogerie & Haushalt; `sonstiges` Sonstiges; `nach` Nach dem Einkauf.

`Department.resolved` ohne Customs: Unbekannt → `sonstiges`. **`DepartmentCatalog.resolved(_:customs:)`** lässt eigene IDs aus `customDepartments` stehen; nur IDs, die weder Builtin noch Custom sind, werden `sonstiges`. `Item.init(from:)` schreibt die Roh-ID (leer → `sonstiges`) und remappt nicht — `BackupCodec.normalized` / `decode` löst mit Customs auf. **`item.dept` beim Gruppieren nicht nach `sonstiges` umschreiben**, wenn die Abteilung bekannt (Builtin oder Custom), aber nicht im Layout ist.

`customDepartments`: `{ id, title }[]`. id `d`+time36+random, nicht Builtin, unique. Titel max 60, sichtbar; Rename ändert nur den Titel. Alte Backups ohne Feld → `[]`.

`DepartmentCatalog.knownIds` = Builtin-`allCases` plus Custom-IDs in Array-Reihenfolge. `title(for:customs:)` Builtin-Titel, sonst Custom-Titel, sonst die Roh-ID. Store-`layout` bleibt `[String]` und darf Custom-IDs halten (`StoreLayout.sanitized` droppt sie nicht).

### `ListGrouping.groups`

1. Layout = `StoreLayout.sanitized` (`vor` zuerst, `nach` zuletzt, Duplikate/Unbekannt raus; Custom-IDs bleiben; **`sonstiges` bleibt an der Layout-Position**).
2. Nur Gruppen mit Artikeln.
3. Layout-Gänge außer `nach` in Layout-Reihenfolge (inkl. `sonstiges` und eigener IDs, wo sie stehen).
4. Extra-Abteilungen **mit Items**, die nicht im Layout stehen, danach — vor `nach` (`DepartmentCatalog.knownIds`-Reihenfolge: Builtins, dann Customs).
5. `nach` zuletzt.
6. Innerhalb: offen vor erledigt (`done`), dann `ord` (`sortOrd`), dann `added`, dann `localeCompare` de. Abhaken ändert `ord` nicht.
7. `DeptGroup.title` kommt vom Catalog (Watch und iPhone dieselbe Quelle).

**Geteilt mit HTML** (`groupItems` / `walkLayout`, Spec 2026-09-02/03, Cache `einkauf-offline-v17`): Sonstiges bleibt, wo der Laden es platziert hat. Nicht aus dem Layout ziehen und vor `nach` kleben. Extra-Gänge bleiben Extra-Gänge; `item.dept` nicht nach `sonstiges` umschreiben.

Ladenwechsel: `setStore` erhöht `listRevision`, published `groups` neu, List-`.id` wechselt mit. SwiftUI darf Abschnitte nicht an der nackten Dept-ID wiederverwenden (`DeptGroup.id` = `storeId|dept`).

## Seed-Läden `Store.seeds` (builtin, immer mergen)

- edeka: vor, obst, bedienung, brot, kuehlung, tiefkuehl, trocken, suess, getraenke, drogerie, sonstiges, nach
- aldi: vor, obst, brot, kuehlung, tiefkuehl, trocken, suess, getraenke, drogerie, sonstiges, nach
- rewe: vor, obst, brot, bedienung, trocken, suess, kuehlung, tiefkuehl, getraenke, drogerie, sonstiges, nach
- lidl: vor, obst, brot, kuehlung, tiefkuehl, trocken, suess, getraenke, drogerie, sonstiges, nach
- dm: vor, drogerie, trocken, getraenke, sonstiges, nach
- eigenes: vor, sonstiges, nach — Name „Eigenes Layout“

Default `currentStoreId`: `edeka`. `BackupCodec.mergeBuiltinSeeds`: Seeds fehlen nie, `builtin` an Seed-IDs bleibt true, Custom hinten. Leeres `stores` im Backup → Seeds.

## Artikel-Modell

```
{ id, name, dept, done:boolean, added:number, ord:number, imported?:boolean, urgency?: "urgent"|"normal"|"later", langfr?: boolean }
```

`id` = `i` + time36 + random. Intern zusätzlich `doneChangedAt` (Sync); **PWA-/Backup-Export lässt es weg**. Sort in Dept: offen vor erledigt, dann `sortOrd` (`ord` oder `added`), dann `added`, dann de. Abhaken ändert `ord` nicht. Neue Artikel weiter `nextOrd` (Maximum + 1, global über alle Läden).

Zwei unabhängige optionale Felder **nur Einkauf** (`Item`, nicht To-Do):

- **`imported`** (`Bool`): fehlender Key = `false`. **Setzen** (`true`) nur beim Inbox-Abruf (`addItems(fromSpeech:imported: true)` / `addImportedItems`) und beim Overflow **Liste hinzufügen** (`appendItems(fromListFile:)`, `.txt`/`.md`) — expliziter Fremd-Datei-Anhang. **Nie** Siri **besorgen**, getipptes Hinzufügen, Stamm/`applyStaple` / `applyAllStaples`, gespeicherte Listen/`applySavedList`. Backup-**Restore** (`importBackup`) stempelt nicht nach — Werte bleiben wie im JSON. PDF der eigenen Liste (kein Import in v1) darf `imported` **nicht** setzen, außer die Quelle ist klar fremd (Inbox). In der UI nur Anzeige (teal Streifen `theme.slate` / `ItemImportedMark`, **kein** Grün/`theme.good`, kein Toggle) — **ganz rechts** nach Langfristig- und Urgency-Chip (äußerster Trailing-Slot); links nur Checkbox + Name.
- **`urgency`**: `"urgent"` | `"normal"` | `"later"`; fehlender oder unbekannter Key = `"normal"`. Nutzer wechselt per Chip **nur iPhone** (Geh+Edit): `urgent` → `normal` → `later` → `urgent`. Watch zeigt **denselben Chip in allen drei Zuständen** (⚡ / ↔ / ↓; `normal` **nicht** ausblenden), nur Anzeige (kein Tap, kein `cycleItemUrgency`). Icons: eilig ⚡, normal **↔** (U+2194; nicht leerer Rahmen, nicht `<->`, nicht ○ und nicht –; **dieselbe kompakte Kapsel** wie ⚡/↓ auf iPhone und Watch; auf dem iPhone tippbar), später ↓ (U+2193). Encode schreibt das Feld immer.
- **`langfr`** (`Bool`): fehlender Key = `false`. Orthogonal zu `urgency` (eilig/normal/später bleiben). Neue Artikel (Tippen, Liste hinzufügen, Inbox, Siri, Stamm-Neuanlage) starten mit `false`. Chip `ItemLangfrChip` in Geh-Modus und Edit (iPhone) und auf der Watch: tippbar, `toggleItemLangfr`, `listRevision`+1. Sichtbar `flag.fill` wenn gesetzt, sonst leere Kapsel. Encode schreibt das Feld immer (wie `imported`).

Alte Backups ohne die Keys laden weiter. Decode-Defaults wie oben; Encode schreibt die Felder; unbekannte Keys ignorieren wie bisher. Roundtrip-Backup behält `imported`, `urgency` und `langfr`.

`AppState`: `currentStoreId`, `stores`, `items`, `mappings`, `walkMode`, `staples`, `savedLists`, `customDepartments`, intern `listRevision`.

## DepartmentGuesser + KeywordDictionary

Lokal, **kein Netz**. `KeywordDictionary.source` ist die mitgelieferte Kopie von PWA `DICT_SRC` (nicht zur Laufzeit von der Website holen).

`guess(name, mappings)` in dieser Reihenfolge:

1. **`mappings[mappingKey(name)]`**, falls bekannte Dept (Builtin oder Custom) — Nutzerkorrektur gewinnt für genau diesen Mapping-Key
2. Sonderregeln: TK / `tiefkuhl` → `tiefkuehl`; Eistee / ice tea → `getraenke`; Schorle / Saft-Ende → `getraenke`; chips → `suess`; eis (nicht eisberg) → `tiefkuehl`
3. Keywords aus `KeywordDictionary.source` (längstes Trefferwort)
4. sonst `sonstiges`

`mappingKey`: canon (ä→a, ö→o, ü→u, ß→ss, ae/oe/ue falten) + Mengen strippen. Select, Cross-Dept-Drop, Stamm-Dept, Wörterbuch-Picker und Rename (wenn der Key wechselt) schreiben denselben Key. `KeywordDictionary.source` bleibt zur Laufzeit unverändert.

Wörterbuch-UI: zuerst **Meine Zuordnungen** aus `mappings` (edit/delete, optional Hinzufügen), Suche filtert diese und die mitgelieferten Wörter. Darunter Gruppen nach `Department.title`, Wörter je Abteilung alphabetisch de, Duplikate/Leer raus — nur lesen. `vor`/`nach`/`sonstiges` haben keine `source`-Keys. Footer: mitgelieferte Liste fest; eigene Zuordnungen im Backup als `mappings` und gewinnen beim nächsten Eintragen; Korrekturen unter dem Artikelnamen (ohne Menge); das Wörterbuch selbst ändert sich nicht. Kein zweites Backup-Feld.

## Stamm

`staples`: `{ name, dept }[]`. `sanitizeStaples` akzeptiert alte Strings und Objekte; Duplikate via `mappingKey`; ungültiges `dept` → `guess`. Array-Reihenfolge ist Nutzer-Order (Einstellungen Drag/`onMove` und Pfeile, `persistAndSync`); Menü **Stamm** und `applyAllStaples` folgen derselben Reihenfolge. Kein erzwungenes ABC. `applyStaple` / `applyAllStaples` wie HTML: fehlend anlegen, erledigt wieder öffnen, schon offene zählen/`already`. Anlegen: gleicher `mappingKey` = no-op, neuer Eintrag ans Ende.

## Gespeicherte Listen

Geteilt mit HTML. `SavedList`: `{ id, name, items: [{ name, dept, langfr }] }`. id `l`+time36+random. Name max 60, Duplikat-Namen erlaubt (verschiedene ids). Snapshot der **aktuellen** Artikel inkl. erledigter — Name, Abteilung und `langfr`, ohne `done`/`id`. Leere Liste nicht speichern. Fehlendes `langfr` im Snapshot = `false`.

Apply = `StapleApply.applyAll` (`applyLangfr: true`) auf die Snapshot-Items: **füllen, nicht ersetzen**. Offene bleiben, Matching per `mappingKey` öffnet erledigte wieder, fehlende kommen dazu. `langfr` wird auf neue, wieder geöffnete und schon offene Treffer geschrieben. Stamm (`applyStaple` / `applyAllStaples`) überschreibt `langfr` offener Artikel nicht. Overflow-Menü **Gespeicherte Listen** bleibt Tippen = Apply. In **Einstellungen** ist Apply der Button **Übernehmen**, damit Edit und Apply nicht kollidieren.

**Bearbeiten (nur iPhone-Einstellungen, `SavedListEditView`, Titel Liste bearbeiten):** `renameSavedList` (Name max 60, leer/ungültig = no-op), `renameSavedListItem` (leer = keine Änderung), `setSavedListItemDept` (schreibt `mappings` wie Stamm), `removeSavedListItem` (auch letzter Artikel; leere Vorlage bleibt bis Sanitize), `addSavedListItem` (Abteilung per Guesser, `langfr` false). Snapshot-Shape `{ name, dept, langfr }` — kein `done`/`id`/`imported`/`urgency` in der Vorlage. To-Do-Listenmenü unverändert.

Backup-Feld `savedLists`. Alte Backups ohne Feld → `[]`. Sanitize: `done` auf Snapshot-Items ignorieren; leere/namenslose Listen verwerfen.

Watch hat keine UI dafür; der Stand liegt in `AppState` und synct mit.

## Backup JSON `kind: "einkauf-backup"`

Gleiche Datei wie die PWA, inkl. geteiltem `savedLists`. Export (`BackupCodec.encodeExport`):

```
{
  kind: "einkauf-backup",
  v: 1,
  currentStoreId,
  stores: [{ id, name, layout[], builtin }],
  mappings,
  items: [{ id, name, dept, done, added, ord, imported, urgency, langfr }],
  walkMode,
  layoutTrip: 1,
  staples: [{ name, dept, langfr }],
  savedLists: [{ id, name, items: [{ name, dept, langfr }] }],
  customDepartments: [{ id, title }]
}
```

Kein `listRevision`, kein `doneChangedAt` im Export. `imported`, `urgency` und `langfr` werden mitgeschrieben (fehlend beim Lesen = false / `normal` / false). Pretty + sortedKeys. `kind: "einkauf-laeden"` ist **kein** Backup (`BackupError.notABackup`). `v == 1` plus `items`+`stores` Arrays gelten auch ohne `kind`.

Lokal: `kind: "einkauf-local"` mit internem State (Revision, `doneChangedAt`, `savedLists`, `customDepartments`). Alte Dateien ohne `customDepartments` → `[]`.

Import ersetzt den Stand und setzt `listRevision = max(lokal, import) + 1`.

## WatchConnectivity

`WCSession.applicationContext` ist **ein** Dictionary — letzter Schreiber gewinnt. Deshalb gemergtes Envelope (`WatchSyncEnvelope`):

```
{
  einkauf: { kind: "einkauf-sync", v: 1, blob },
  todo:    { kind: "todo-sync",    v: 1, blob, currentListId }
}
```

Beim Senden einer Domain: aktuellen `session.applicationContext` lesen, nur den eigenen Key setzen, zurückschreiben. Legacy top-level `kind == "einkauf-sync"` weiter als Einkauf-only lesen. Messages bleiben domain-spezifisch: `einkauf-sync` / `einkauf-toggle` / `einkauf-pull` und `todo-sync` / `todo-toggle` (`uid` als `Int64`/`NSNumber`) / `todo-pull`. Ein `WatchSessionActor` (kein zweites `WCSession.delegate`). To-Do-Blob = `kind: "todo-local"` (`TodoCodec`); Einkauf-Blob nie als To-Do dekodieren und umgekehrt.

Einkauf-Merge (`StateMerge`): Listenstruktur folgt höherer `listRevision`; `done` je Artikel über `doneChangedAt`. To-Do-Merge (`TodoMerge`): Struktur über `revision`; `completed` über `updatedAt`. Ohne Stempel: erledigt gewinnt. To-Do-Import setzt `revision = max(lokal, import) + 1`, damit der importierte Snapshot den Peer gewinnt. iPhone und Watch müssen sich einmal sehen (Bluetooth, Apps kurz aktiv).

## Theme-Tokens

Creme = vintage, Blau = navy. RGB wie HTML `:root` / `data-theme` / `data-palette` (`ThemeRGB.tokens`). Oxide = Akzent. Slate = To-Do-Link-Pills (`von #` / `reopen #`). Nur Einstellungen stellen um.

## Delta vs HTML (bewusst, nicht schließen)

HTML-Spec: Pages `einkauf/Description_index.md` (Stand 2026-09-02/03, SW `einkauf-offline-v17`). Regeneratoren der nativen App dürfen HTML-only nicht nachbauen; Regeneratoren der PWA dürfen Native-only nicht ins HTML ziehen.

**Gemeinsame Slice** (HTML und Native, Stand 2026-09-02/03):

- `savedLists` — Name+Dept-Snapshot, Apply **füllt** statt zu ersetzen; Backup-Feld; alte Backups `[]`
- Sonstiges-Slot im Ladenweg — `sonstiges` bleibt an der Layout-Position; Extra-Depts mit Items nach dem letzten Nicht-`nach`-Gang; `item.dept` nicht nach `sonstiges` umschreiben
- Wörterbuch — mitgelieferte Liste nur lesen, lokal aus `KeywordDictionary.source` / `DICT_SRC`, kein Netz; eigene Zuordnungen im gemeinsamen Backup-Feld `mappings` (kein zweites Feld)
- Settings-Reihenfolge (gemeinsames Gerüst): **Aktueller Laden → Neuer Laden → Ladenweg → Stamm → Gespeicherte Listen → Wörterbuch**

Native stellt **Allgemein** (Hell/Dunkel/System, Creme/Blau) davor. HTML hat **kein** Darstellung-Block im Sheet; Theme/Palette bleiben am Site-Mast. HTML schiebt **Alle Läden** JSON (`kind: "einkauf-laeden"`) zwischen Neuer Laden und Ladenweg — nur HTML. Native hängt **Einkauf** (Backup, Archiv-Liste + Teilen, Inbox) und **To-Do** (To-Do Backup) an den Tab **Einstellungen**. **Eigene Abteilungen** (`customDepartments`) sind native-only inkl. Watch-Titel/Gruppierung; das Backup-Feld ist für späteres HTML da, die PWA-UI kommt nicht in diesem PR.

**Nur HTML / in der PWA behalten:** Markdown kopieren / Datei / teilen; Import `.md`/`.txt`; nach Bring; nach Erinnerungen; extra Läden-JSON `kind: "einkauf-laeden"` (zwischen Neuer Laden und Ladenweg); Site-Mast Theme + Palette (`theme-btn`, `#paletteBtn`) und Shared Keys `supervised-info.theme` / `supervised-info.palette`; PWA Service Worker (`sw.js`, Cache-Bump, aktuell v17).

**Nur native / nicht ins HTML:** Watch (Geh-Modus, Titel gekürzter Laden + Einkauf oo/xx/yy, Erledigte ausblendbar, WidgetKit-Complication nur offene Anzahl bzw. „erledigt“, kein Picker/Edit/Share, **kein** In-App-Mikro); iPhone-Geh-Modus mit eigenem Auge (Edit ungefiltert); **iPhone-Homescreen-Widget** (`systemSmall`/`systemMedium`/`systemLarge`, Einkauf + To-Do der aktuellen Liste, `oo/xx/yy`); **Siri / App Intents** für Einkauf (**besorgen** + „o“) und To-Do (**Todo**, iPhone „o“, Watch ohne `requestValueDialog`); **PDF Liste teilen** folgt dem iPhone-Auge (`einkauf.iphone.hideCompleted` bzw. To-Do `todo.iphone.showCompleted`), leere quadratische Kästchen; Erscheinungsbild **System** (folgt iPhone-Appearance) plus Hell/Dunkel und Creme/Blau **nur in Einstellungen**, nicht in der Toolbar; **To-Do**-Tab, Watch-Geh-To-Do, Complication **To Do**; **iCloud-Inbox** (Einkauf-**…**: **Inbox verbinden…** / **Inbox abrufen**, Bookmark auf `Einkauf-Inbox/inbox.txt`; Abruf-Sheet **Übernehmen** plus **Löschen** pro Zeile ohne Import; Zweit-iPhone-Kurzbefehle **Einkauf-Inbox eintragen** / **Einkauf-Inbox vorlesen** nach **Kurzbefehl (Phase 3)**); **Archiv** gelöschter erledigter Einträge (`einkauf-archiv.json` / `todo-archiv.json`, Liste + **Zurückspielen** + Einzel-Löschen und Teilen in Einstellungen, kein Clear-All). TestFlight nicht erforderlich. Native-`guess` wertet Nutzer-Mappings vor Sonderregeln/Keywords aus (HTML-Reihenfolge kann abweichen).

Native To-Do liefert MD/CSV wie HTML (**volle Liste**) und benannte Listen (`lists`/`listId`). To-Do-JSON-Backup zusätzlich unter **Einstellungen → To-Do Backup** plus **Archiv…** / **Archiv teilen**. Import-`revision`-Floor analog Einkauf. iPhone-Zeile `#uid` Badge + reopen-Pills wie HTML. iPhone-Listen ohne großen Nav-Titel, Toolbar kompakt. **Kein** HTML-Parity für Site-Mast; HTML-Listen folgen dem hier definierten `todo-v3-json`-Schema in einem separaten Pages-PR.

**Brücke:** Einkauf nur Backup-JSON (`kind: "einkauf-backup"`, inkl. `savedLists`); To-Do JSON `format: "todo-v3-json"` plus MD/CSV-Dateien (`todo-liste.md` / `todo-liste.csv`). Kein Live-localStorage-Sync. Unbekannte Felder jeweils ignorieren. App scrapt die Website nicht.

## Nicht ändern

- Bundle-IDs `net.tschelle.einkauf` / `.watchkitapp` / `.watchkitapp.widgets` / `.widgets`
- Builtin-Laden-IDs und DEPT-IDs
- Backup-`kind` `einkauf-backup` und Export-Shape (ohne interne Keys, inkl. `savedLists`; Items schreiben optionales `imported`/`urgency`, nicht `doneChangedAt`)
- `ListGrouping`: `sonstiges` folgt dem Layout; Extra-Depts behalten `item.dept` (geteilt mit HTML, nicht vor `nach` kleben)
- Guesser: Nutzer-Mapping vor Sonderregeln und Keywords; `KeywordDictionary.source` unverändert; lokal
- Watch bleibt Geh-Modus ohne Picker/Edit/Share (Auge blendet Erledigte nur an, löscht sie nicht); iPhone-Auge nur Geh-Modus, Edit ungefiltert; Flags geräte-lokal, nicht im Backup
- Kein Watch-in-App-Mikrofon, kein `Speech.framework`; Siri-Utterance mit App-Namen + **besorgen**, danach Nachfrage **„o“** (`requestValueDialog` „o“; Parameter-Titel bleibt **Artikel**; getippt optional `Einkauf:` / `Besorgen:`). To-Do: Phrase-Token **Todo** (nicht `To Do`), `shortTitle` **Todo**, ein `AppShortcutsProvider`; iPhone-Nachfrage **„o“**, Watch **kein** `requestValueDialog`
- Complication nur Watch/WidgetKit, nicht iPhone, kein ClockKit, kein iCloud. Einkauf-Complication-Titel fest **Einkauf** (nicht Laden, nicht „Einkaufsliste“). To-Do-Complication-Label = aktueller Listenname, Fallback **Alle**; Zähler offene Anzahl / **erledigt**, Datei `todo-local.json`
- iPhone-Widget nur Homescreen (`systemSmall`/`systemMedium`/`systemLarge`), nicht Watch, nicht Sperrbildschirm, kein iCloud; To-Do nur aktuelle Liste, kein per-Liste-Raster, kein separates To-Do-only-Widget
- Theme nur in Einstellungen; To-Do-Tab teilt `einkauf.theme` / `einkauf.palette`
- PDF-Kästchen leer (kein Fill, kein Häkchen)
- To-Do Isolation: eigener `TodoStore`, `todo-local.json` / `kind: "todo-local"`, Backup `todo-v3-json`; nie in `ShoppingStore` / `einkauf-local.json` / `einkauf-archiv.json` / `kind: einkauf-backup`. WC merget `{einkauf, todo}`
- Archiv nur native iPhone: Append in `einkauf-archiv.json` / `todo-archiv.json` beim Löschen erledigter Einträge; in **Einstellungen → Archiv…** Dauerhaft löschen (einzelner Eintrag) und **Zurückspielen** (offene Kopie, Archiv bleibt); kein Clear-All / „Archiv leeren“, kein HTML, kein WC, keine Listen-UI (Einkauf/To-Do), kein Import in dieser Version
- iCloud-Inbox nur Einkauf, nur geteilte iCloud-Drive-Datei `Einkauf-Inbox/inbox.txt` (kein Server, kein Dropbox/kDrive, kein CloudKit Shared DB, keine To-Do-Inbox); Datei = nur noch nicht Abgeholte, keine Statusfelder. Siehe **iCloud-Inbox (Zweitgerät)**
- Swipe-Löschen To-Do **nur** im Edit-Modus (Toolbar **Edit** / **Fertig**); Einkauf Toolbar **Edit** / **Geh-Modus**, Geh-Modus analog ohne Swipe-Löschen
- iPhone-Hauptlisten ohne Navigationstitel, Toolbar kompakt (`einkaufToolbarChrome`); Sheets behalten ihren Titel
- Listen nativ: optionales `lists`/`listId`, Filter **Alle**, PDF+Siri+Watch folgen `currentListId`; HTML-Site nicht in diesem Repo
- Bewusstes Rest-Delta zur HTML-PWA (Watch, PDF Liste teilen, System-Appearance in Einstellungen vs. Markdown/Bring/Erinnerungen/`einkauf-laeden`/Mast/SW) nicht angleichen
- Gemeinsame Slice (savedLists, Sonstiges-Slot, Wörterbuch, Settings-Gerüst) nicht als Native-only oder HTML-only führen

## Akzeptanzkriterien

- [ ] Bundle `net.tschelle.einkauf`, Watch eingebettet, Geh-Modus Watch, iPhone Geh + Edit mit Cross-Dept-Drag. iPhone-Einkauf: kein Navigationstitel „Einkaufsliste“, Toolbar kompakt. Ladenfeld `Name (offen/erledigt/gesamt)` folgt `LangfrFilter` (Alle = ganze Liste, kurzfristig nur `!langfr`, langfristig nur `langfr`, leer `Name (0/0/0)`). Das Auge blendet Zeilen aus und ändert die Klammerzahlen nicht. `watchTitle`, Complication und Homescreen-Widget bleiben unverändert.
- [ ] iPhone-Edit-Zeile zweizeilig: Name volle Breite oben, Abteilungs-Picker volle Breite darunter (kein `.fixedSize` am Picker); Löschen/Checkbox/Ziehen/Chip/Import bleiben; Geh-Modus unverändert eine Zeile.
- [ ] Umsortieren in jeder Stundenglas-Ansicht (Alle, kurzfristig, langfristig; Geh-Modus und Edit): der gezogene Artikel landet direkt hinter seinem sichtbaren Vorgänger, ganz oben vor dem sichtbaren Nachfolger; ausgeblendete Artikel (Stundenglas, Auge) behalten ihre Stelle, in **Alle** steht die gemeinsame Reihenfolge. Nur der gezogene Artikel bekommt einen neuen `ord` (Bruchindex, `OrdIndex`); Abhaken, Chip-Wechsel und Backup ändern die Reihenfolge nicht.
- [ ] Ziehen ans Ende einer Abteilung (vor die nächste Überschrift), auch von einer früheren Rubrik nach unten, bleibt in dieser Abteilung; SwiftUI-`onMove`-`destination` ist der Index vor dem Entfernen (`postRemovalDestination` / `Array.move`).
- [ ] Seeds + Custom; Neuer Laden kopiert das Layout des ausgewählten Ladens; Swipe-Delete nur Custom in Einstellungen → Aktueller Laden; Builtins nie weg.
- [ ] Settings-Reihenfolge (iPhone-Tab **Einstellungen**, `gearshape`): **Allgemein** (Hell/Dunkel/System, Creme/Blau) → **Einkauf** (Backup import/export/teilen, Archiv… / Archiv teilen, Inbox) → Aktueller Laden → Neuer Laden → Ladenweg (`sonstiges` movable, `vor`/`nach` locked) → **Eigene Abteilungen** (anlegen / umbenennen / löschen mit Confirm; Löschen remappt nach `sonstiges` und entfernt aus allen Layouts) → Abteilungen hinzufügen (inkl. Custom-IDs) → Reset → Stamm → Gespeicherte Listen (Bearbeiten + Übernehmen + Swipe-Delete) → Wörterbuch → **To-Do** (JSON-Backup / To-Do Backup import/export/teilen + Archiv… / Archiv teilen; Einkauf-JSON abgelehnt).
- [ ] `ListGrouping` sanitized inkl. `sonstiges`-Position und Custom-IDs; Rest-Depts mit Items nach dem letzten Nicht-`nach`-Gang; kein Remap von bekannter `item.dept` nach `sonstiges`.
- [ ] Eigene Abteilungen: `customDepartments` im Backup-Roundtrip; alte Backups `[]`; Watch zeigt Catalog-Titel; Löschen → Items/Staples/SavedLists/`mappings` nach `sonstiges`. Kein HTML-UI.
- [ ] `DepartmentGuesser` + `KeywordDictionary.source` lokal, kein Netz; Nutzer-Mapping vor Sonderregeln/Keywords.
- [ ] Wörterbuch **Meine Zuordnungen**: View/Edit/Delete von `mappings` (Picker, Swipe-Delete, optional Hinzufügen); mitgelieferte Liste nur lesen; Backup-Feld bleibt `mappings`.
- [ ] Gespeicherte Listen: Name+Dept+`langfr`-Snapshot, füllen nicht ersetzen, Backup-Feld `savedLists`. Apply schreibt `langfr`. iPhone-Einstellungen: Umbenennen + Inhalt bearbeiten (`SavedListEditView`), **Übernehmen** separat von Edit, Swipe-Delete mit Confirm. Overflow-Menü bleibt Tippen = Apply.
- [ ] Backup `einkauf-backup` mit stores, items (`imported`/`urgency`/`langfr` mitgeschrieben), staples, savedLists, `customDepartments`, walkMode, …; Backup teilen; Liste teilen PDF mit leeren Quadrat-Kästchen, respektiert das iPhone-Auge (`einkauf.iphone.hideCompleted`) und den Stundenglas-Filter (`einkauf.iphone.langfrFilter`); Titel ohne Klammern bei Alle, sonst `Einkaufsliste (langfristig)` bzw. `Einkaufsliste (kurzfristig)` vor dem Laden. Roundtrip behält `imported`, `urgency`, `langfr` und eigene Abteilungen. Alte Backups ohne `langfr` → false, ohne `customDepartments` → `[]`.
- [ ] Einkauf-Artikel: `imported` nur Inbox-Abruf / expliziter Fremd-Datei-Anhang (nie Siri/Tippen/Stamm/Saved-List; Backup-Restore und eigenes PDF stempeln nicht); UI-Streifen teal/`theme.slate`, read-only, **ganz rechts** nach Langfristig- und Urgency-Chip (links nur Checkbox + Text). `urgency` Chip ⚡ / ↔ / ↓ (nicht leerer Rahmen, nicht `<->`, nicht ○, nicht –), Zyklus eilig→normal→später, iPhone tippbar, Watch nur Anzeige. `langfr` Chip tippbar (iPhone Geh+Edit und Watch), orthogonal. Nicht auf To-Do.
- [ ] Watch-Titel: gekürzter Ladenname + Einkauf oo/xx/yy; Auge blendet Erledigte nur in der Watch-Gehliste aus (`einkauf.watch.hideCompleted`, nicht Backup); daneben Stundenglas-Filter (`einkauf.watch.langfrFilter`); iPhone-Geh-Modus hat dasselbe Auge mit `einkauf.iphone.hideCompleted` und eigenen Filter `einkauf.iphone.langfrFilter`; Edit filtert Erledigte nicht, filtert aber `langfr`; kein Picker/Edit/Share auf der Watch; WatchConnectivity.
- [ ] Siri / App Intents: Utterance mit genau einem App-Namen + **besorgen** (kein `String`/`$items` in der Phrase; keine Bring-ähnlichen „hinzufügen“-Phrasen); Siri fragt „o“ (`requestValueDialog` „o“); getippte Antwort darf mit `Einkauf:` / `Besorgen:` beginnen; Splitter wie Sprache, Guesser+Mappings; iPhone Persistenz+WatchConnectivity, Watch-Siri schreibt nur eine Pending-Queue in App-Group-`UserDefaults` (`group.net.tschelle.einkauf`, kein `ShoppingStore` / kein volles `AppState`-Encode im Intent; `openAppWhenRun = false`; App übernimmt beim Aktivwerden **und** `onAppear` / `.task` — Watch-App ggf. einmal öffnen); leerer Text = freundliches No-op; kein Watch-Mikro, kein Speech.framework. iOS reserviert „besorgen“ nicht OS-weit (Best Effort vs Bring).
- [ ] Watch-Complication (WidgetKit, watchOS 10): `compactCountText` ist `<kurzfristig> (<langfristig>)` (offene Artikel, `langfr` false/true; Beispiel `3 (2)`; leer `0 (0)`; kein Schrägstrich), Titel **Einkauf** wo Platz (Rectangular / Corner / Inline; Circular nur Zähler), Tap öffnet Geh-Modus; Update aus `einkauf-local.json` / WatchConnectivity; nicht auf dem iPhone.
- [ ] iPhone-Widget (WidgetKit, iOS 17): `systemSmall` zwei gestapelte Blöcke — Label in eigener Zeile (Caption, `lineLimit(1)`), darunter der Zähler (Headline rounded semibold, monospaced, volle Breite); Einkauf `kurz (lang)`, To-Do `oo/xx/yy`; Abstand zwischen den Blöcken; `Einkaufsliste` sonst **Einkauf**; `To Do (<Liste>)` (`To Do (Alle)` bei leerer ID); `systemMedium`/`systemLarge` Mini-Tabelle Offen / Erledigt / Gesamt unverändert; To-Do nur aktuelle Liste; Taps `einkauf://list` / `einkauf://todo`; App Group `group.net.tschelle.einkauf`; nicht auf der Watch.
- [ ] Theme nur in Einstellungen; HTML-Delta bleibt: kein Markdown/Bring/Erinnerungen/`einkauf-laeden`/PWA-SW/Mast-Theme in der nativen App; kein Watch/PDF/System-Appearance im HTML. Gemeinsame Slice (Listen, Sonstiges-Slot, Wörterbuch, Settings-Gerüst) nicht als Native-only führen.
- [ ] `TabView` **Einkauf | To-Do | Einstellungen** auf dem iPhone (`gearshape`); Watch nur **Einkauf | To-Do**; getrennte Stores/Dateien/Backups (`todo-local.json` / `kind: "todo-local"` / `format: "todo-v3-json"`); Archive `einkauf-archiv.json` / `todo-archiv.json` (Append nur beim Löschen erledigter Einträge); WC-Context `{einkauf, todo}`; nie To-Do in `ShoppingStore` / `einkauf-local.json`.
- [ ] Archiv teilen und **Archiv…** (neueste zuerst; **Zurückspielen** = offene Kopie auf die Live-Liste, Archiv bleibt; Dauerhaft löschen einzeln) nur im iPhone-Tab Einstellungen (Sektion **Einkauf** und **To-Do** / To-Do Backup), analog Backup-Share; kein Archiv im Listen-Overflow, kein Watch-Sync, **kein** „Archiv leeren“ / Clear-All.
- [ ] iPhone-To-Do: kein Navigationstitel, Toolbar kompakt (`einkaufToolbarChrome`); Text, Person, Prio A/B, Datum, optionales `listId`; Zeile zeigt `#uid` Badge + reopen-Pills wie HTML sowie **Abgeschlossen-Datum** wenn gesetzt; Auge `todo.iphone.showCompleted`; Listenfilter `todo.iphone.currentListId` (leer = **Alle**); **Edit** / **Fertig** (`TodoEditSheet`); Swipe-Löschen **nur** Edit (`todo-browse` / `todo-edit`); Wieder öffnen; Sort `todo.iphone.sortKey`; Suche **Person oder Text …**; Backup `todo-v3-json` inkl. `lists`; **Liste teilen** PDF `TodoListPDF` folgt Liste + Auge.
- [ ] Watch-To-Do nur Geh-Modus (Toggle, Auge `todo.watch.hideCompleted`, kompaktes `#uid`); Filter `todo.currentListId` (WC-Feld, leer = Alle); kein Reopen/Suche/Sort/Edit/Listen-UI. Complication `TodoProgress`: Label = aktueller Listenname (Fallback **Alle**), offene Anzahl der aktuellen Liste / **erledigt**, `todo-local.json` + `todo.currentListId`, Tap `einkauf://todo`. Circular nur Zahl.
- [ ] To-Do-Siri: ein Phrase-Token **Todo** (`shortTitle` **Todo**, `parameterSummary` `Todo \(.$items)`), gesprochen **„Hey Siri, Einkauf Todo“**; iPhone `requestValueDialog` **„o“**; Watch **kein** `requestValueDialog`; ein `AppShortcutsProvider` `EinkaufShortcuts` (nicht „besorgen“); neue Aufgaben in die aktuelle Liste. Nach Update Shortcut löschen/neu und **„Auf Apple Watch anzeigen“** erneut. Zwei-Wort-Cap gelöst über Phrase-Tokens + Watch-`shortTitle`/Dialog (siehe Sprach-Eingabe).
- [ ] To-Do-MD/CSV auf dem iPhone: `TodoMarkdown` / `TodoCSV`, **volle Liste**, `fileImporter` `.json,.md,.markdown,.csv`. Watch ohne MD/CSV-UI. iPhone-Widget zeigt To-Do der aktuellen Liste (kein per-Liste-Raster). Benannte Listen `lists`/`listId`.
- [ ] iPhone-Nav (Einkauf + To-Do): kein Listen-Titel, Toolbar kompakt (`einkaufToolbarChrome`).
- [ ] iCloud-Inbox Phasen 1–3: Einkauf-**…** **Inbox verbinden…** / **Inbox abrufen** (iCloud-Download vor dem Lesen, Sheet, alle markiert, **Übernehmen**, **Löschen** pro Zeile ohne Import); ausgewählte `inbox.txt`-Zeilen → `ShoppingStore.addItems(fromSpeech:imported: true)`; Abgewählte bleiben in der Datei; gelöschte nie in `ShoppingStore`; nie To-Do; kein CloudKit / kein iCloud-Entitlement. Rezept **Kurzbefehl (Phase 3)** — zwei Kurzbefehle **Einkauf-Inbox eintragen** / **Einkauf-Inbox vorlesen** auf dem Zweit-iPhone (iOS 26); Anhängen per **An Textdatei anhängen**; Split in der App (`SpeechItemSplitter`); Datei = nur noch nicht Abgeholte.
- [ ] iCloud-Inbox Phase 4 (optional, nicht v1): concurrent Append während **Inbox abrufen**, Bookmark ungültig.
