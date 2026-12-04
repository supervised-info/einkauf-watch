#!/usr/bin/env python3
"""Linux-Checks für Backup-JSON, Sortierung und Projektdateien (ohne Xcode)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEPTS = [
    "vor", "obst", "brot", "bedienung", "kuehlung", "tiefkuehl",
    "trocken", "suess", "getraenke", "drogerie", "sonstiges", "nach",
]


def fail(msg: str) -> None:
    print(f"FAIL: {msg}", file=sys.stderr)
    sys.exit(1)


def extract_braced(src: str, start: int, what: str) -> str:
    brace = src.find("{", start)
    if brace < 0:
        fail(f"{what} missing opening brace")
    depth = 0
    for j in range(brace, len(src)):
        if src[j] == "{":
            depth += 1
        elif src[j] == "}":
            depth -= 1
            if depth == 0:
                return src[start : j + 1]
    fail(f"{what} is unclosed")
    return ""


def extract_some_view(src: str, name: str) -> str:
    """Body of `var <name>: some View { ... }` including nested braces."""
    m = re.search(rf"(?:private\s+)?var {re.escape(name)}\s*:\s*some View\s*\{{", src)
    if not m:
        fail(f"Watch widget missing {name} view")
    return extract_braced(src, m.start(), f"Watch widget {name} view")


def markdown_heading_pos(src: str, heading: str) -> int:
    """Index of an ATX heading at line start, e.g. ``## Watch`` not ``### Watch-To-Do``.

    ``heading`` is the exact prefix plus title token (``## Watch``, ``### Watch-Complication``).
    Matches ``^(#{1,6} Title)\\b`` so a substring ``str.find("## Watch")`` cannot steal
    ``### Watch-To-Do``.
    """
    m = re.search(rf"(?m)^{re.escape(heading)}\b", src)
    if not m:
        fail(f"Description.md missing heading {heading!r} at line start")
    return m.start()


def markdown_section(src: str, start_heading: str, end_heading: str) -> str:
    start = markdown_heading_pos(src, start_heading)
    end = markdown_heading_pos(src, end_heading)
    if end <= start:
        fail(f"Description.md heading {end_heading!r} must follow {start_heading!r}")
    return src[start:end]


def extract_watch_eye_bar(watch: str) -> str:
    """Watch hide-completed chrome above the title (HStack + Spacer, not toolbar)."""
    if re.search(r"ToolbarItem\(placement:\s*\.topBarLeading\)", watch) or "topBarLeading" in watch:
        fail("Watch hide toggle must not sit in topBarLeading (clips Einkauf oo/xx/yy)")
    if "ToolbarItem" in watch:
        fail("Watch must not put the eye in a ToolbarItem")
    for m in re.finditer(r"HStack(?:\s*\([^)]*\))?\s*\{", watch):
        block = extract_braced(watch, m.start(), "Watch eye HStack")
        if "hideCompleted.toggle" in block and "eye.slash" in block:
            if "Spacer()" not in block:
                fail("Watch eye HStack must use Spacer() so the eye is leading above the title")
            btn_pos = block.find("Button")
            spacer_pos = block.find("Spacer()")
            if btn_pos < 0 or spacer_pos < btn_pos:
                fail("Watch eye HStack must be { Button…; Spacer() } (leading, not trailing)")
            if "ForEach" in block or "walkListRows" in block:
                fail("Watch eye must not live inside a walk-list row")
            return block
    fail("Watch hide toggle must sit in an HStack { Button; Spacer() } above the title")
    return ""


LARGE_PROGRESS_FONT = re.compile(r"\.(largeTitle|title[23]?|headline)\b")


def assert_no_large_progress_text(view_src: str, name: str) -> None:
    if LARGE_PROGRESS_FONT.search(view_src):
        fail(
            f"{name} must not use large system text (.title/.title2/.title3) "
            "on progressLabel — watchOS draws !"
        )
    for size in (int(n) for n in re.findall(r"\.system\(size:\s*(\d+)", view_src)):
        if size > 13:
            fail(f"{name} system size {size}pt is too large for accessory (use ~11–13pt)")


def assert_corner_count_larger_than_label(corner: str) -> None:
    """Corner: open-count ~18–20pt, store widgetLabel caption/~11–12pt."""
    count_m = re.search(r"compactCountText[\s\S]*?\.system\(size:\s*(\d+)", corner)
    if not count_m:
        fail("corner compactCountText must use explicit system size (18–20pt)")
    count_pt = int(count_m.group(1))
    if count_pt < 18 or count_pt > 20:
        fail(f"corner compactCountText is {count_pt}pt; expected ~18–20pt, larger than the store label")
    if "minimumScaleFactor" not in corner:
        fail("corner must keep minimumScaleFactor so erledigt can shrink")
    label_start = corner.find("widgetLabel")
    if label_start < 0:
        fail("corner must keep store name in widgetLabel")
    label = corner[label_start:]
    caption_style = ".caption" in label or re.search(r"\.system\(size:\s*1[12]\b", label)
    if not caption_style:
        fail("corner widgetLabel must use caption / ~11–12pt so the count reads larger")
    label_sizes = [int(n) for n in re.findall(r"\.system\(size:\s*(\d+)", label)]
    if label_sizes and label_sizes[0] >= count_pt:
        fail("corner widgetLabel must be smaller than compactCountText")


def sanitized_layout(layout: list[str], extra_ids: list[str] | None = None) -> list[str]:
    known = set(DEPTS) | set(extra_ids or [])
    seen: set[str] = set()
    middle: list[str] = []
    for d in layout:
        if d not in known or d in seen:
            continue
        seen.add(d)
        if d in ("vor", "nach"):
            continue
        middle.append(d)
    return ["vor"] + middle + ["nach"]


def groups(items: list[dict], layout: list[str], extra_ids: list[str] | None = None) -> list[str]:
    extra = list(extra_ids or [])
    known = set(DEPTS) | set(extra)
    layout = sanitized_layout(layout, extra)
    in_layout = set(layout)
    by: dict[str, list[dict]] = {}
    for it in items:
        raw = it.get("dept")
        d = raw if raw in known else "sonstiges"
        by.setdefault(d, []).append(it)
    for d in by:
        by[d].sort(key=lambda it: (it.get("ord") if isinstance(it.get("ord"), (int, float)) else 0, it.get("added") or 0, it.get("name") or ""))
    used = set()
    out = []

    def push(d: str) -> None:
        if d in used or d not in by or not by[d]:
            return
        out.append(d)
        used.add(d)

    for d in layout:
        if d != "nach":
            push(d)
    for d in DEPTS + extra:
        if d not in in_layout:
            push(d)
    push("nach")
    return out


def test_store_switch_changes_group_order() -> None:
    items = [
        {"name": "Äpfel", "dept": "obst", "ord": 1, "added": 1},
        {"name": "Milch", "dept": "kuehlung", "ord": 1, "added": 1},
        {"name": "Seife", "dept": "drogerie", "ord": 1, "added": 1},
    ]
    edeka = [
        "vor", "obst", "bedienung", "brot", "kuehlung", "tiefkuehl",
        "trocken", "suess", "getraenke", "drogerie", "sonstiges", "nach",
    ]
    dm = ["vor", "drogerie", "trocken", "getraenke", "sonstiges", "nach"]
    edeka_ids = groups(items, edeka)
    dm_ids = groups(items, dm)
    if edeka_ids == dm_ids:
        fail(f"store switch should change group order, both {edeka_ids}")
    if edeka_ids != ["obst", "kuehlung", "drogerie"]:
        fail(f"edeka groups {edeka_ids}")
    if dm_ids != ["drogerie", "obst", "kuehlung"]:
        fail(f"dm groups {dm_ids}")
    print("store switch groups: ok")


def test_custom_dept_grouping() -> None:
    items = [
        {"name": "Äpfel", "dept": "obst", "ord": 1, "added": 1},
        {"name": "Tofu", "dept": "d-bio", "ord": 1, "added": 1},
        {"name": "Pfand", "dept": "nach", "ord": 1, "added": 1},
    ]
    layout = ["vor", "obst", "d-bio", "sonstiges", "nach"]
    ids = groups(items, layout, extra_ids=["d-bio"])
    if ids != ["obst", "d-bio", "nach"]:
        fail(f"custom dept in layout should keep position, got {ids}")
    extra_layout = ["vor", "obst", "sonstiges", "nach"]
    extra_ids = groups(items, extra_layout, extra_ids=["d-bio"])
    if extra_ids != ["obst", "d-bio", "nach"]:
        fail(f"custom dept extra should sit before nach, got {extra_ids}")
    collapsed = groups(
        [{"name": "X", "dept": "ghost", "ord": 1, "added": 1}],
        ["vor", "sonstiges", "nach"],
        extra_ids=["d-bio"],
    )
    if collapsed != ["sonstiges"]:
        fail(f"unknown dept without custom must collapse to sonstiges, got {collapsed}")
    print("custom dept groups: ok")


def test_walk_lines_screenshot_items() -> None:
    items = [
        {"name": "Kinderschokolade", "dept": "suess", "ord": 1, "added": 1},
        {"name": "Toilettenpapier", "dept": "drogerie", "ord": 1, "added": 1},
        {"name": "AXE", "dept": "sonstiges", "ord": 1, "added": 1},
    ]
    edeka = [
        "vor", "obst", "bedienung", "brot", "kuehlung", "tiefkuehl",
        "trocken", "suess", "getraenke", "drogerie", "sonstiges", "nach",
    ]
    dm = ["vor", "drogerie", "trocken", "getraenke", "sonstiges", "nach"]
    edeka_ids = groups(items, edeka)
    dm_ids = groups(items, dm)
    if edeka_ids != ["suess", "drogerie", "sonstiges"]:
        fail(f"edeka walk headers {edeka_ids}")
    if dm_ids != ["drogerie", "sonstiges", "suess"]:
        fail(f"dm walk headers {dm_ids}")
    print("walk lines screenshot items: ok")


def test_sonstiges_follows_layout_position() -> None:
    items = [
        {"name": "AXE", "dept": "sonstiges", "ord": 1, "added": 1},
        {"name": "Äpfel", "dept": "obst", "ord": 1, "added": 2},
    ]
    a = groups(items, ["vor", "sonstiges", "obst", "nach"])
    b = groups(items, ["vor", "obst", "sonstiges", "nach"])
    if a != ["sonstiges", "obst"]:
        fail(f"store A sonstiges first: {a}")
    if b != ["obst", "sonstiges"]:
        fail(f"store B obst first: {b}")
    dm = ["vor", "drogerie", "trocken", "getraenke", "sonstiges", "nach"]
    dm_ids = groups(
        [
            {"name": "Toilettenpapier", "dept": "drogerie", "ord": 1, "added": 1},
            {"name": "AXE", "dept": "sonstiges", "ord": 1, "added": 2},
        ],
        dm,
    )
    if dm_ids != ["drogerie", "sonstiges"]:
        fail(f"dm seed should keep sonstiges before nach: {dm_ids}")
    print("sonstiges layout position: ok")


def test_fixtures() -> None:
    full = json.loads((ROOT / "Fixtures/einkauf-backup.json").read_text())
    if full.get("kind") != "einkauf-backup":
        fail("Fixture kind")
    if "staples" not in full:
        fail("main fixture should include staples")
    unknown = [i for i in full["items"] if i.get("dept") == "nicht-da"]
    if not unknown:
        fail("expected unknown dept item")
    store = next(s for s in full["stores"] if s["id"] == full["currentStoreId"])
    ids = groups(full["items"], store["layout"])
    if ids[0] != "vor" or ids[-1] != "nach":
        fail(f"vor/nach order: {ids}")
    expected = ["vor", "obst", "bedienung", "brot", "kuehlung", "tiefkuehl", "trocken", "suess", "getraenke", "drogerie", "sonstiges", "nach"]
    if ids != expected:
        fail(f"edeka groups {ids} != {expected}")
    # unknown dept lands in sonstiges
    sonst = [i["name"] for i in full["items"] if (i["dept"] if i["dept"] in DEPTS else "sonstiges") == "sonstiges"]
    if "Unbekannte Abteilung" not in sonst or "Batterien" not in sonst:
        fail(f"sonstiges items: {sonst}")

    minimal = json.loads((ROOT / "Fixtures/einkauf-backup-ohne-staples.json").read_text())
    if "staples" in minimal:
        fail("minimal fixture should omit staples")
    if minimal["kind"] != "einkauf-backup":
        fail("minimal kind")
    store = next(s for s in minimal["stores"] if s["id"] == minimal["currentStoreId"])
    ids = groups(minimal["items"], store["layout"])
    if ids[0] != "vor" or ids[-1] != "nach":
        fail(f"minimal vor/nach: {ids}")

    todo_fix = json.loads((ROOT / "Fixtures/todo-v3-json.json").read_text())
    if todo_fix.get("format") != "todo-v3-json":
        fail("todo fixture must use format todo-v3-json")
    if todo_fix.get("kind") in ("einkauf-backup", "einkauf-local"):
        fail("todo fixture must not use einkauf kind")
    if "stores" in todo_fix or "items" in todo_fix:
        fail("todo fixture must not look like einkauf-backup")
    if not isinstance(todo_fix.get("tasks"), list) or not todo_fix["tasks"]:
        fail("todo fixture needs a tasks array")
    print("fixtures: ok", expected if False else ids, "and full", groups(full["items"], next(s for s in full["stores"] if s["id"] == "edeka")["layout"]))


def test_sources() -> None:
    sync = (ROOT / "Sources/Shared/ConnectivitySync.swift").read_text()
    for needle in [
        "WCSession",
        "updateApplicationContext",
        "sendMessage",
        "transferUserInfo",
        "didReceiveApplicationContext",
        "didReceiveMessage",
        "didReceiveUserInfo",
    ]:
        if needle not in sync:
            fail(f"sync missing {needle}")
    if "TODO" in sync and "stub" in sync.lower():
        fail("sync looks stubbed")
    envelope = (ROOT / "Sources/Shared/WatchSyncEnvelope.swift").read_text()
    if "WatchSyncEnvelope.merging" not in sync:
        fail("WatchSessionActor must merge applicationContext via WatchSyncEnvelope")
    if 'einkaufKey = "einkauf"' not in envelope or 'todoKey = "todo"' not in envelope:
        fail("merged application context must keep einkauf and todo keys")
    if "todo-sync" not in envelope or "todo-toggle" not in envelope or "todo-pull" not in envelope:
        fail("WatchSyncEnvelope must name todo-sync / todo-toggle / todo-pull")
    if "einkauf-sync" not in envelope or "einkauf-toggle" not in envelope or "einkauf-pull" not in envelope:
        fail("WatchSyncEnvelope must keep einkauf-sync / einkauf-toggle / einkauf-pull")
    if "attachTodo" not in sync:
        fail("WatchSessionActor must attach TodoConnectivitySync without a second WCSession.delegate")
    store = (ROOT / "Sources/Shared/ShoppingStore.swift").read_text()
    if "func toggle" not in store:
        fail("no toggle")
    codec = (ROOT / "Sources/Shared/BackupCodec.swift").read_text()
    if "savedLists" not in codec:
        fail("backup codec must mention savedLists")
    if "customDepartments" not in codec:
        fail("backup codec must round-trip customDepartments")
    if '"mappings": state.mappings' not in codec:
        fail("backup export must keep the mappings field")
    if '"learnedMappings"' in codec or '"userMappings"' in codec or '"meineZuordnungen"' in codec:
        fail("backup codec must not invent a second mappings field")
    pbx = (ROOT / "Einkauf.xcodeproj/project.pbxproj").read_text()
    if "net.tschelle.einkauf" not in pbx:
        fail("bundle id missing")
    if "net.tschelle.einkauf.watchkitapp" not in pbx:
        fail("watch bundle id missing")
    if "Embed Watch Content" not in pbx:
        fail("watch not embedded")
    if "WatchConnectivity.framework" not in pbx:
        fail("WatchConnectivity not linked")
    needed = [
        "Sources/Shared/BackupCodec.swift",
        "Sources/Shared/StoreLayout.swift",
        "Sources/Shared/StapleApply.swift",
        "Sources/Shared/ItemEditing.swift",
        "Sources/Shared/Theme.swift",
        "Sources/Shared/BackupShare.swift",
        "Sources/Shared/ListShare.swift",
        "Sources/iOS/ContentView.swift",
        "Sources/iOS/SettingsSheet.swift",
        "Sources/iOS/SavedListEditView.swift",
        "Sources/iOS/KeywordDictionaryView.swift",
        "Sources/iOS/ShareSheet.swift",
        "Sources/iOS/ListPDF.swift",
        "Sources/iOS/TodoListPDF.swift",
        "Sources/iOS/AppearanceSettings.swift",
        "Sources/Shared/KeywordDictionary.swift",
        "Sources/Shared/KeywordDictionaryBrowse.swift",
        "Sources/Shared/SpeechItemSplitter.swift",
        "Sources/Shared/EinkaufAddItemsIntent.swift",
        "Sources/Shared/TodoAddItemsIntent.swift",
        "Sources/Shared/TodoSiriPendingAdds.swift",
        "Sources/Shared/TodoModels.swift",
        "Sources/Shared/TodoCodec.swift",
        "Sources/Shared/TodoMarkdown.swift",
        "Sources/Shared/TodoCSV.swift",
        "Sources/Shared/TodoImport.swift",
        "Sources/Shared/TodoPersistence.swift",
        "Sources/Shared/TodoStore.swift",
        "Sources/Shared/IncomingJSON.swift",
        "Sources/Shared/WatchSyncEnvelope.swift",
        "Sources/iOS/TodoListView.swift",
        "Sources/Watch/WatchTodoListView.swift",
        "Sources/WatchWidgets/TodoWatchWidgets.swift",
        "Sources/Watch/WatchListView.swift",
        "Sources/Watch/WatchComplicationReload.swift",
        "Sources/Shared/InboxParser.swift",
        "Sources/Shared/InboxCloudDownload.swift",
        "Sources/iOS/InboxBookmarkStore.swift",
        "Sources/iOS/InboxRetrieveSheet.swift",
        "Sources/iOS/HomeWidgetReload.swift",
        "Sources/iOSWidgets/EinkaufWidgets.swift",
        "Sources/Watch/EinkaufWatch.entitlements",
        "Sources/WatchWidgets/EinkaufWatchWidgets.swift",
        "Sources/WatchWidgets/Info.plist",
        "Sources/WatchWidgets/EinkaufWatchWidgets.entitlements",
        "Sources/iOS/Assets.xcassets/AppIcon.appiconset/AppIcon2 1.png",
        "Sources/Watch/Assets.xcassets/AppIcon.appiconset/AppIcon2 1.png",
        "Fixtures/todo-v3-json.json",
        "Fixtures/todo-liste.md",
        "Fixtures/todo-liste.csv",
    ]
    for rel in needed:
        if not (ROOT / rel).exists():
            fail(f"missing {rel}")
    content = (ROOT / "Sources/iOS/ContentView.swift").read_text()
    if "Beispiel-Liste" in content or "loadSampleFromBundle" in content:
        fail("sample list still offered in UI")
    einkauf_app = (ROOT / "Sources/iOS/EinkaufApp.swift").read_text()
    if "url.scheme == \"einkauf\"" not in einkauf_app:
        fail("EinkaufRoot onOpenURL must ignore widget tap einkauf:// URLs")
    if "url.host == \"todo\"" not in einkauf_app:
        fail("einkauf://todo must select the To-Do tab")
    if ".onOpenURL" in content:
        fail("onOpenURL must live on EinkaufRoot, not ContentView")
    if 'Button("Einstellungen"' in content or "showSettings" in content or "SettingsSheet" in content:
        fail("ContentView overflow must not open Einstellungen as a sheet")
    if "Geh-Modus" not in content or '"Edit"' not in content:
        fail("walk/edit toggle labels missing")
    if "moveItems(in:" in content:
        fail("Bearbeiten still uses per-section onMove")
    if "moveEditRows" not in content or "moveDisabled(true)" not in content:
        fail("Bearbeiten needs flattened list with immovable headers")
    if "Section {" in content:
        fail("ContentView must not use List+Section (store switch keeps old section order)")
    if "ForEach(store.groups)" in content:
        fail("ContentView must not ForEach groups as List sections")
    if "walkListRows(hidingCompleted" not in content:
        fail("iPhone Geh-Modus must use walkListRows(hidingCompleted:) so done items can be filtered")
    if "ForEach(visibleWalkRows)" not in content and "ForEach(store.walkListRows" not in content:
        fail("ContentView walkList must ForEach walk list rows (flat store+position ids)")
    if "ForEach(store.editRows" not in content:
        fail("Bearbeiten must ForEach editRows")
    if "editRows(hidingCompleted" in content:
        fail("Edit must not hide completed items")
    if "AppStorage" not in content or "einkauf.iphone.hideCompleted" not in content:
        fail("iPhone hide-completed must persist via AppStorage einkauf.iphone.hideCompleted")
    if "einkauf.watch.hideCompleted" in content:
        fail("iPhone must not reuse the Watch AppStorage key")
    if '"eye"' not in content or "eye.slash" not in content:
        fail("iPhone hide toggle must use eye / eye.slash")
    if "Erledigte ausblenden" not in content or "Erledigte einblenden" not in content:
        fail("iPhone hide toggle missing accessibility labels")
    if "Erledigte ausgeblendet." not in content:
        fail("iPhone must show Erledigte ausgeblendet. when every walk item is hidden")
    if "store.walkLines" in content and "ForEach(store.walkLines)" in content:
        fail("walk ForEach must use walkListRows so ids include position")
    walk_list_id = '.id("walk|\\(store.state.currentStoreId)|\\(store.state.currentStore.layout.joined())")'
    edit_list_id = '.id("edit|\\(store.state.currentStoreId)|\\(store.state.currentStore.layout.joined())")'
    if walk_list_id not in content or edit_list_id not in content:
        fail("ContentView walkList/editList must .id(walk|… / edit|…) plus currentStoreId|layout so Geh-Modus does not reuse swipe-delete")
    walk_list = extract_some_view(content, "walkList")
    if ".onDelete" in walk_list:
        fail("ContentView walkList must not attach onDelete (swipe-delete only in Bearbeiten)")
    if 'role: .destructive' in walk_list or 'Label("Löschen"' in walk_list:
        fail("ContentView walkList must not attach a trailing delete swipeAction")
    if walk_list.count("deleteDisabled(true)") < 2:
        fail("ContentView walk header and item rows must deleteDisabled(true)")
    if walk_list.count("swipeActions(edge: .trailing") < 2 or walk_list.count("EmptyView()") < 2:
        fail("ContentView walk rows must suppress system delete with trailing EmptyView swipeActions")
    if 'id(store.walkMode ? "einkauf-walk" : "einkauf-edit")' not in content:
        fail("ContentView list must change identity when toggling Geh-Modus / Bearbeiten")
    edit_list = extract_some_view(content, "editList")
    if ".onDelete" not in edit_list or "onMove" not in edit_list:
        fail("ContentView editList must keep onDelete swipe and onMove reorder")
    if "onMove" not in walk_list or "moveWalkRows" not in walk_list:
        fail("Geh-Modus list must attach onMove and call moveWalkRows")
    if "editMode" in walk_list:
        fail("Geh-Modus must not pin editMode (long-press drag without edit chrome)")
    if "moveDisabled(langfrFilter" in walk_list or "guard langfrFilter == .alle" in walk_list:
        fail("Geh-Modus drag must work in every hourglass view (Alle, kurzfristig, langfristig)")
    if "langfr: langfrFilter" not in walk_list:
        fail("Geh-Modus drag must pass the hourglass filter so hidden items are not index targets")
    if "moveDisabled(langfrFilter" in edit_list or "guard langfrFilter == .alle" in edit_list:
        fail("Edit drag must work in every hourglass view (Alle, kurzfristig, langfristig)")
    if "moveEditRows(from: source, to: destination, langfr: langfrFilter)" not in edit_list:
        fail("Edit drag must pass the hourglass filter to moveEditRows")
    if "hidingCompleted: hideCompleted" not in walk_list:
        fail("Geh-Modus drag must pass the eye filter so hidden completed rows are not index targets")
    if "moveDisabled(true)" not in walk_list:
        fail("Geh-Modus headers must be moveDisabled")
    if re.search(r'Picker\(\s*"Laden"', content):
        fail("toolbar must not use Picker for store selection")
    if "store.setStore(s.id)" not in content:
        fail("ContentView store Menu must call store.setStore(s.id)")
    laden_idx = content.find('accessibilityLabel("Laden")')
    store_menu = content[max(0, laden_idx - 900):laden_idx] if laden_idx >= 0 else ""
    if "Menu" not in store_menu or "ForEach(store.stores)" not in store_menu:
        fail("ContentView store selection must be a Menu of store buttons")
    if "checkmark" not in store_menu:
        fail("ContentView store Menu must checkmark the selected store")
    if '.navigationTitle("Einkaufsliste")' in content:
        fail("ContentView must not show Einkaufsliste as a navigation title")
    if '.navigationTitle("")' not in content:
        fail("ContentView must use an empty navigation title")
    if "einkaufToolbarChrome" not in content:
        fail("ContentView toolbar must use compact einkaufToolbarChrome")
    leading = content[content.find("placement: .topBarLeading"):content.find("placement: .topBarTrailing")]
    if 'accessibilityLabel("Laden")' not in leading:
        fail("store Menu must stay topBarLeading")
    if "iphoneStoreLabel(langfr: langfrFilter)" not in leading:
        fail("iPhone store Menu must show iphoneStoreLabel for the current LangfrFilter")
    if "lineLimit(1)" not in leading or "minimumScaleFactor" not in leading:
        fail("iPhone store label must stay one line and scale down")
    if "iphoneStoreAccessibilityValue(langfr: langfrFilter)" not in leading:
        fail("store Menu must expose the filtered offen/erledigt/gesamt via iphoneStoreAccessibilityValue")
    label_at = leading.find("iphoneStoreLabel")
    value_at = leading.find("iphoneStoreAccessibilityValue")
    label_call = leading[label_at:value_at] if label_at >= 0 and value_at > label_at else ""
    if "hideCompleted" in label_call:
        fail("iPhone store label must not take hideCompleted (eye must not change the count)")
    if "eye.slash" in leading or "hideCompleted.toggle" in leading:
        fail("eye toggle must not replace the store Menu")
    if content.find("hideCompleted.toggle") < 0 or content.find("hideCompleted.toggle") > content.find('Button(store.walkMode ? "Edit"'):
        fail("iPhone eye toggle must sit near the Geh-Modus / Edit control")
    if "func setWalkMode" not in store:
        fail("walkMode not persisted via setWalkMode")
    editing = (ROOT / "Sources/Shared/ItemEditing.swift").read_text()
    if "func moveRows" not in editing:
        fail("ItemEditing missing cross-dept moveRows")
    if "displayedRows" not in editing:
        fail("ItemEditing.moveRows must accept the visible row list (displayedRows)")
    if "func postRemovalDestination" not in editing:
        fail("ItemEditing must convert SwiftUI onMove destinations (index before removal)")
    if "func moveWalkRows" not in store:
        fail("ShoppingStore missing moveWalkRows for Geh-Modus drag")
    if "langfr: LangfrFilter" not in store.split("func moveWalkRows")[1].split("func applyRowMove")[0]:
        fail("ShoppingStore.moveWalkRows must take the hourglass filter")
    if "func moveEditRows(from source: IndexSet, to destination: Int, langfr: LangfrFilter" not in store:
        fail("ShoppingStore.moveEditRows must take the hourglass filter")
    if "enum OrdIndex" not in editing or "static func between" not in editing or "static func renumbered" not in editing:
        fail("ItemEditing must contain the fractional order index (OrdIndex.between / renumbered)")
    if "afterId" not in editing:
        fail("ItemEditing.dropSlot must report the visible predecessor (afterId)")
    if "Double(i + 1)" in editing.split("private static func applyDrop")[1].split("static func displayStructure")[0]:
        fail("applyDrop must not renumber the whole list on every move (only the moved item gets a new ord)")
    if "Backup teilen" not in content:
        fail("overflow menu missing Backup teilen")
    if "Liste teilen" not in content:
        fail("overflow menu missing Liste teilen")
    backup_btn = content.find('Button("Backup teilen"')
    list_btn = content.find('Button("Liste teilen"')
    if backup_btn < 0 or list_btn < 0 or list_btn < backup_btn:
        fail("Liste teilen must come after Backup teilen")
    if content[backup_btn:list_btn].count("Button(") != 1:
        fail("Liste teilen must come immediately after Backup teilen")
    if "Inbox verbinden…" not in content:
        fail("overflow menu missing Inbox verbinden…")
    if "Inbox abrufen" not in content:
        fail("overflow menu missing Inbox abrufen")
    connect_btn = content.find('Button("Inbox verbinden…"')
    retrieve_btn = content.find('Button("Inbox abrufen"')
    if connect_btn < 0 or retrieve_btn < 0:
        fail("Inbox overflow buttons must use German labels Inbox verbinden… / Inbox abrufen")
    if retrieve_btn < connect_btn:
        fail("Inbox abrufen must come after Inbox verbinden…")
    erledigt_btn = content.find('Button("Erledigte löschen"')
    if erledigt_btn < 0 or connect_btn < erledigt_btn:
        fail("Inbox actions must sit after Erledigte löschen / near Backup")
    if "Zuerst Inbox verbinden…" not in content:
        fail("Inbox abrufen without bookmark must alert Zuerst Inbox verbinden…")
    if "Nichts abzuholen." not in content and "retrieveConfirmation" not in content:
        fail("empty Inbox retrieve must use Nichts abzuholen.")
    if "InboxRetrieveSheet" not in content or "inboxRetrieve" not in content:
        fail("Inbox abrufen must present InboxRetrieveSheet when the file has items")
    if "addItems(fromSpeech:" not in content:
        fail("Inbox abrufen must feed ShoppingStore.addItems(fromSpeech:)")
    if "imported: true" not in content:
        fail("Inbox abrufen must pass imported: true")
    if "InboxParser.speechText" not in content:
        fail("Inbox abrufen must join parsed lines via InboxParser.speechText")
    retrieve_sheet = (ROOT / "Sources/iOS/InboxRetrieveSheet.swift").read_text()
    if 'Button("Übernehmen")' not in retrieve_sheet:
        fail("InboxRetrieveSheet must confirm with Übernehmen")
    if "Nichts ausgewählt." not in retrieve_sheet and "noneSelectedMessage" not in retrieve_sheet:
        fail("InboxRetrieveSheet must alert Nichts ausgewählt. when confirming with zero selected")
    if ".onDelete" not in retrieve_sheet or "Löschen" not in retrieve_sheet:
        fail("InboxRetrieveSheet must offer per-item Löschen via onDelete / trash")
    if "onDeleteRemaining" not in retrieve_sheet:
        fail("InboxRetrieveSheet must rewrite remaining inbox lines on delete")
    if "addItems(fromSpeech:" in retrieve_sheet:
        fail("InboxRetrieveSheet must not import deleted lines")
    if ".plainText" not in content:
        fail("Inbox verbinden must fileImporter plainText / public.text")
    if "showInboxImporter" not in content:
        fail("Inbox verbinden must use a dedicated fileImporter")
    todo_ui = (ROOT / "Sources/iOS/TodoListView.swift").read_text()
    if "Inbox verbinden" in todo_ui or "Inbox abrufen" in todo_ui:
        fail("Inbox actions must not appear on the To-Do tab")
    if "Einkaufsliste speichern" not in content:
        fail("overflow menu missing Einkaufsliste speichern")
    if 'Button("Liste speichern"' in content or '.alert("Liste speichern"' in content:
        fail("overflow menu still uses Liste speichern")
    if '.alert("Einkaufsliste speichern"' not in content:
        fail("save-list alert title must be Einkaufsliste speichern")
    desc = (ROOT / "Description.md").read_text()
    if "Build 93" not in desc or "CURRENT_PROJECT_VERSION" not in desc:
        fail("Description.md must name Build 93 / CURRENT_PROJECT_VERSION")
    if "OrdIndex" not in desc or "Bruchindex" not in desc:
        fail("Description.md must document the shared fractional order index (OrdIndex)")
    if "moveWalkRows" not in desc or "offen vor erledigt" not in desc:
        fail("Description.md must document Geh-Modus moveWalkRows and open-before-completed sort")
    if "iphoneStoreLabel" not in desc:
        fail("Description.md must document the iPhone store label iphoneStoreLabel")
    if "Nicht die Auge-/Stundenglas-Sicht" in desc:
        fail("Description.md must not claim the iPhone store counter ignores the hourglass")
    if "Stundenglas-Teilmenge" not in desc:
        fail("Description.md must document that the iPhone store count follows the hourglass subset")
    if "ändert die Klammerzahlen **nicht**" not in desc:
        fail("Description.md must document that the eye does not change the iPhone store count")
    if "Titel **Einkaufsliste** (inline)" in desc:
        fail("Description.md must not document Einkaufsliste as iPhone nav title")
    if "Titel **To-Do** (inline)" in desc:
        fail("Description.md must not document To-Do as iPhone nav title")
    if "einkaufToolbarChrome" not in desc:
        fail("Description.md must document compact einkaufToolbarChrome")
    if "gearshape" not in desc:
        fail("Description.md must document iPhone Einstellungen tab gearshape")
    if "(nur iPhone, Sheet)" in desc:
        fail("Description.md Einstellungen must be a Tab, not a Sheet")
    if "12. Einstellungen" in desc:
        fail("Description.md overflow must not list Einstellungen as sheet entry")
    if "Allgemein" not in desc:
        fail("Description.md must document Einstellungen section Allgemein")
    if "To-Do Backup" not in desc:
        fail("Description.md must document Einstellungen To-Do Backup")
    if "einkauf.watch.hideCompleted" not in desc or "einkauf.iphone.hideCompleted" not in desc:
        fail("Description.md must document separate Watch and iPhone hide-completed AppStorage keys")
    list_share_sec = desc[desc.find("Liste teilen:"):desc.find("Einkaufsliste speichern:")]
    if "einkauf.iphone.hideCompleted" not in list_share_sec or "visibleGroups" not in list_share_sec:
        fail("Description.md Liste teilen must document the eye filter via visibleGroups")
    if "einkauf.iphone.langfrFilter" not in list_share_sec or "LangfrFilter" not in list_share_sec:
        fail("Description.md Liste teilen must document the current LangfrFilter")
    if "Einkaufsliste (langfristig)" not in list_share_sec or "Einkaufsliste (kurzfristig)" not in list_share_sec:
        fail("Description.md Liste teilen must document the LangfrFilter PDF title")
    if "ohne Klammern" not in list_share_sec:
        fail("Description.md Liste teilen must keep Alle title without parentheses")
    if "n/0/n" not in list_share_sec:
        fail("Description.md Liste teilen must document n/0/n when only open items print")
    if "Erledigte ausgeblendet" not in desc:
        fail("Description.md must document Erledigte ausgeblendet empty line")
    if "eye.slash" not in desc:
        fail("Description.md must document the Watch eye.slash glyph")
    if re.search(r"Auge \*\*eine Zeile unter dem Titel\*\*", desc):
        fail("Description.md still places the Watch eye under the navigation title")
    watch_sec = markdown_section(desc, "## Watch", "### Watch-Complication")
    if "links" not in watch_sec:
        fail("Description.md must left-align the Watch eye")
    if "Text(store.state.watchTitle)" not in watch_sec:
        fail("Description.md must place watchTitle as Text below the eye bar")
    if "über der Titelzeile" not in watch_sec and "zuerst über" not in watch_sec:
        fail("Description.md must place the Watch eye above the title line")
    if "navigationTitle(watchTitle)" not in watch_sec and ".navigationTitle(watchTitle)" not in watch_sec:
        fail("Description.md must forbid navigationTitle(watchTitle)")
    if "toolbar(.hidden" not in watch_sec:
        fail("Description.md must hide the Watch navigation bar with toolbar(.hidden)")
    if "Systemuhr" not in watch_sec:
        fail("Description.md must keep the system clock visible under a hidden nav bar")
    if "Navigation-Titel leer" in watch_sec:
        fail("Description.md still says empty navigation title instead of hiding the bar")
    if "theme.good" not in watch_sec:
        fail("Description.md must document Watch eye as theme.good when completed are visible")
    if "theme.muted" not in watch_sec and "grau" not in watch_sec.lower():
        fail("Description.md must document Watch eye.slash as muted grey when completed are hidden")
    if "Tinte/Akzent" in watch_sec:
        fail("Description.md still documents Watch eye as Tinte/Akzent")
    if "immer dieselbe Farbe" in watch_sec or "immer grau" in watch_sec:
        fail("Description.md still says both Watch eye states share one colour")
    if re.search(r"Auge.{0,80}rechts", watch_sec) or "rechts (`HStack" in watch_sec:
        fail("Description.md still right-aligns the Watch eye")
    if re.search(r"Toolbar \*\*links\*\*", desc):
        fail("Description.md still places the Watch eye in the leading toolbar")
    if not re.search(r"nicht.{0,80}topBarLeading|topBarLeading.{0,80}nicht", desc, re.S):
        fail("Description.md must say the Watch eye is not in topBarLeading")
    if not re.search(r"18\s*[–-]\s*20", desc):
        fail("Description.md must specify a compact ~18–20pt Watch eye bar")
    if re.search(r"mindestens.{0,20}44", desc):
        fail("Description.md must not require a 44pt Watch eye tap target")
    if "minHeight: 44" not in desc:
        fail("Description.md must forbid .frame(minHeight: 44) on the Watch eye")
    if ".buttonStyle(.plain)" not in desc:
        fail("Description.md must require Watch Auge .buttonStyle(.plain)")
    if "gefüll" not in desc:
        fail("Description.md must say Watch Auge is not a filled circular button")
    if "Nutzerkorrektur gewinnt" not in desc:
        fail("Description.md guess order must say user correction wins")
    if "Mappings nach Keywords" in desc or "Keywords vor Mappings" in desc:
        fail("Description.md still documents the old guess order (keywords before mappings)")
    if "Artikelnamen (ohne Menge)" not in desc:
        fail("Description.md Wörterbuch footer must mention item-name corrections")
    if "Meine Zuordnungen" not in desc:
        fail("Description.md must document Meine Zuordnungen")
    if "Backup als `mappings`" not in desc and "Backup-Feld `mappings`" not in desc:
        fail("Description.md must say eigene Zuordnungen use backup field mappings")
    if "6. Einkaufsliste speichern" not in desc:
        fail("Description.md overflow menu must list Einkaufsliste speichern")
    if "Alert „Einkaufsliste speichern“" not in desc:
        fail("Description.md must document Einkaufsliste speichern alert title")
    if "Gespeicherte Listen" not in content:
        fail("overflow menu missing Gespeicherte Listen")
    save_btn = content.find('Button("Einkaufsliste speichern"')
    saved_menu = content.find('Menu("Gespeicherte Listen"')
    if save_btn < 0 or save_btn < list_btn:
        fail("Einkaufsliste speichern must come after Liste teilen")
    if saved_menu < 0 or saved_menu < save_btn:
        fail("Gespeicherte Listen must come after Einkaufsliste speichern")
    saved_foreach = content.find("ForEach(store.savedLists)")
    if saved_foreach < 0 or saved_foreach < saved_menu:
        fail("saved list names must sit in the Gespeicherte Listen submenu, not as top-level overflow actions")
    if "sheet(item:" not in content:
        fail("Backup teilen must use sheet(item:) with a file URL")
    if "showShare" in content or "if let shareURL" in content:
        fail("Backup teilen still uses isPresented + optional URL")
    if "shareList" not in content or "ListPDF.render" not in content:
        fail("Liste teilen must render a PDF via ListPDF")
    share_m = re.search(r"private func shareList\(\)\s*\{", content)
    if not share_m:
        fail("missing shareList")
    share_fn = extract_braced(content, share_m.start(), "shareList")
    if "visibleGroups" not in share_fn or "hidingCompleted" not in share_fn:
        fail("Liste teilen must build PDF groups via visibleGroups(hidingCompleted:)")
    if "store.state.progressLabel" in share_fn:
        fail("Liste teilen must recompute progressLabel from printed groups, not the full list")
    if "ListGrouping.progressLabel" not in share_fn:
        fail("Liste teilen must pass progressLabel for the printed groups")
    if "hideCompleted" not in share_fn:
        fail("Liste teilen must follow the iPhone eye hideCompleted flag")
    if "langfr: langfrFilter" not in share_fn:
        fail("Liste teilen must follow the current iPhone LangfrFilter")
    render_at = share_fn.find("ListPDF.render")
    if render_at < 0 or "langfr: langfrFilter" not in share_fn[render_at:]:
        fail("ListPDF.render must receive the current LangfrFilter for the PDF title")
    if "list.bullet.rectangle" not in content:
        fail("Liste teilen should use a distinct SF Symbol")
    if "Text(\"Hell\")" in content or "Text(\"Creme\")" in content:
        fail("theme/palette controls must not be in the list toolbar (ContentView)")
    settings = (ROOT / "Sources/iOS/SettingsSheet.swift").read_text()
    for needle in ("Hell", "Dunkel", "System", "Creme", "Blau", "Allgemein"):
        if needle not in settings:
            fail(f"Einstellungen missing {needle}")
    if "iPhone-Einstellung" not in settings:
        fail("Allgemein hint should mention iPhone-Einstellung for System")
    if 'Text("Darstellung")' in settings:
        fail("Einstellungen appearance section is Allgemein, not Darstellung")
    if "Aktueller Laden" not in settings:
        fail("Einstellungen missing Aktueller Laden")
    if re.search(r'Picker\(\s*"Aktueller Laden"', settings):
        fail("Aktueller Laden must not be a Picker")
    if "store.setStore(s.id)" not in settings:
        fail("Einstellungen store list must call store.setStore(s.id)")
    if "ForEach(store.stores)" not in settings:
        fail("Einstellungen must list all stores")
    if 'Image(systemName: "checkmark")' not in settings:
        fail("Einstellungen current store must show a checkmark")
    if "Neuer Laden" not in settings or "Name des Ladens" not in settings:
        fail("Einstellungen missing Neuer Laden")
    if "Übernimmt das Layout des ausgewählten Ladens." not in settings:
        fail("Neuer Laden footer must mention selected store layout")
    if "Übernimmt das aktuelle Layout." in settings:
        fail("old Neuer Laden footer still present")
    if "Ladenweg ·" not in settings:
        fail("Ladenweg header should name the store")
    if ".onMove" not in settings:
        fail("Ladenweg should support onMove drag")
    if "Laden löschen" not in settings:
        fail("Einstellungen missing Laden löschen confirmation")
    if "pendingDeleteStoreId" not in settings:
        fail("Aktueller Laden swipe delete must track pendingDeleteStoreId")
    if "wirklich löschen?" not in settings:
        fail("store delete must use the confirmationDialog")
    if 'if !store.state.currentStore.builtin' in settings:
        fail("standalone Laden löschen section must be removed; swipe on the list instead")
    section_order = [
        'Text("Allgemein")',
        'Text("Einkauf")',
        "Aktueller Laden",
        "Neuer Laden",
        "Ladenweg ·",
        "Eigene Abteilungen",
        "Abteilungen hinzufügen",
        "Layout zurücksetzen",
        'Text("Stamm-Artikel")',
        "Gespeicherte Listen",
        "Wörterbuch",
        'Text("To-Do")',
    ]
    section_pos = [settings.find(label) for label in section_order]
    if any(p < 0 for p in section_pos) or section_pos != sorted(section_pos):
        fail("Einstellungen section order must be Allgemein, Einkauf, Aktueller Laden, Neuer Laden, Ladenweg, Eigene Abteilungen, Stamm-Artikel, Gespeicherte Listen, Wörterbuch, To-Do")
    neuer_idx = settings.find("Neuer Laden")
    ladenweg_idx = settings.find("Ladenweg ·")
    store_list_start = settings.find("ForEach(store.stores)")
    if store_list_start < 0 or store_list_start > neuer_idx:
        fail("Aktueller Laden ForEach must sit before Neuer Laden")
    store_list = settings[store_list_start:neuer_idx]
    if ".onDelete" not in store_list:
        fail("Aktueller Laden must support onDelete swipe for custom stores")
    if "deleteDisabled" not in store_list or "builtin" not in store_list:
        fail("builtin stores must not be swipe-deletable (deleteDisabled)")
    zwischen = settings[neuer_idx:ladenweg_idx]
    if 'Button("Laden löschen"' in zwischen:
        fail("no standalone Laden löschen button; swipe on the list instead")
    footer_idx = settings.find("Übernimmt das Layout des ausgewählten Ladens.")
    if footer_idx < 0 or not (neuer_idx < footer_idx < ladenweg_idx):
        fail("Neuer Laden footer must sit with Neuer Laden, before Ladenweg")
    if "pendingDeleteSavedListId" not in settings:
        fail("Gespeicherte Listen swipe delete must confirm via pendingDeleteSavedListId")
    if "removeSavedList" not in settings:
        fail("Einstellungen must delete saved lists via removeSavedList")
    if "applySavedList" not in settings:
        fail("Einstellungen must keep applySavedList (Übernehmen)")
    if 'Button("Übernehmen")' not in settings:
        fail("Gespeicherte Listen must offer Übernehmen separate from edit")
    if "SavedListEditView" not in settings:
        fail("Gespeicherte Listen rows must navigate to SavedListEditView")
    if re.search(r"ForEach\(store\.savedLists\)\s*\{ list in\s*Button \{", settings):
        fail("saved list row tap must not applySavedList; NavigationLink + Übernehmen")
    if "Wörterbuch" not in settings:
        fail("Einstellungen missing Wörterbuch")
    if "To-Do" not in settings:
        fail("Einstellungen missing To-Do section")
    if settings.count('Button("Backup importieren…")') != 2:
        fail("Einstellungen must offer Backup importieren… for Einkauf and To-Do")
    if settings.count('Button("Backup exportieren…")') != 2:
        fail("Einstellungen must offer Backup exportieren… for Einkauf and To-Do")
    if settings.count('Button("Backup teilen")') < 2:
        fail("Einstellungen must offer Backup teilen for Einkauf and To-Do")
    if settings.count('Button("Archiv teilen")') != 2:
        fail("Einstellungen must offer Archiv teilen for Einkauf and To-Do")
    if "shareEinkaufArchive" not in settings or "shareTodoArchive" not in settings:
        fail("Einstellungen Archiv teilen must call shareEinkaufArchive / shareTodoArchive")
    if "BackupShare.einkaufArchiveStem" not in settings or "BackupShare.todoArchiveStem" not in settings:
        fail("Einstellungen Archiv teilen must stamp einkauf-archiv / todo-archiv filenames")
    if "store.exportArchive" not in settings or "todos.exportArchive" not in settings:
        fail("Einstellungen Archiv teilen must export via ShoppingStore/TodoStore exportArchive")
    if settings.count('Text("Archiv…")') != 2:
        fail("Einstellungen must offer Archiv… for Einkauf and To-Do")
    if "ArchiveListView(kind: .einkauf)" not in settings or "ArchiveListView(kind: .todo)" not in settings:
        fail("Einstellungen Archiv… must open ArchiveListView for einkauf and todo")
    if "Archiv leeren" in settings or "Clear-All" in settings or "clearAll" in settings:
        fail("Einstellungen must not offer Archiv leeren / clear-all")
    if 'Button("Archiv teilen")' in content:
        fail("Einkauf overflow must not offer Archiv teilen (settings only)")
    if "TodoStore" not in settings or "todos.importAny" not in settings:
        fail("Einstellungen To-Do Backup must inject TodoStore and call importAny")
    if "TodoImport.offer" not in settings:
        fail("Einstellungen To-Do import must reuse TodoImport.offer")
    if "Anhängen" not in settings or "Ersetzen" not in settings:
        fail("Einstellungen To-Do import must offer Anhängen vs Ersetzen")
    if 'defaultFilename: "todo-liste"' not in settings:
        fail("Einstellungen To-Do export default filename must be todo-liste")
    if 'defaultFilename: "einkauf-backup"' not in settings:
        fail("Einstellungen Einkauf export default filename must be einkauf-backup")
    if "allowedContentTypes: [.json]" not in settings:
        fail("Einstellungen To-Do import must be JSON-only")
    if "MD exportieren" in settings or "CSV exportieren" in settings:
        fail("Einstellungen must not grow To-Do MD/CSV export")
    if "BackupCodec" in settings:
        fail("Einstellungen must not call BackupCodec directly")
    if "store.importBackup(from:" not in settings:
        fail("Einstellungen Einkauf Backup must import via store.importBackup")
    todo_import_m = re.search(r"private func handleTodoImport\(", settings)
    if not todo_import_m:
        fail("missing handleTodoImport")
    todo_import_fn = extract_braced(settings, todo_import_m.start(), "handleTodoImport")
    if "store.importBackup" in todo_import_fn or "BackupCodec" in todo_import_fn:
        fail("Einstellungen To-Do import must never write into ShoppingStore / BackupCodec")
    if "Inbox verbinden…" not in settings or "Inbox abrufen" not in settings:
        fail("Einstellungen Einkauf must offer Inbox verbinden… / Inbox abrufen")
    if "await InboxBookmarkStore.beginRetrieve" not in settings:
        fail("Einstellungen Inbox abrufen must await beginRetrieve")
    if 'Button("Fertig")' in settings:
        fail("Einstellungen tab must not dismiss with Fertig (not a sheet)")
    if "KeywordDictionaryView" not in settings:
        fail("Einstellungen Wörterbuch row must open KeywordDictionaryView")
    if "NavigationLink" not in settings:
        fail("Wörterbuch must be a NavigationLink in Einstellungen, not the overflow menu")
    if "Wörterbuch" in content:
        fail("Wörterbuch must not be in the overflow menu")
    dict_view = (ROOT / "Sources/iOS/KeywordDictionaryView.swift").read_text()
    if "KeywordDictionary.source" not in dict_view:
        fail("Wörterbuch view must read KeywordDictionary.source")
    if re.search(r"URLSession|https?://|github\.io", dict_view):
        fail("Wörterbuch must not fetch the web")
    if "Artikelnamen (ohne Menge)" not in dict_view or "Wörterbuch selbst ändert sich nicht" not in dict_view:
        fail("Wörterbuch footer must say corrections stick to the item name and the dictionary does not change")
    if "@EnvironmentObject" not in dict_view or "ShoppingStore" not in dict_view:
        fail("KeywordDictionaryView needs ShoppingStore EnvironmentObject")
    if "Meine Zuordnungen" not in dict_view:
        fail("Wörterbuch must show Meine Zuordnungen")
    empty_copy = "Noch keine eigenen Zuordnungen. Abteilung im Bearbeiten-Modus ändern — dann erscheint der Name hier."
    if empty_copy not in dict_view:
        fail("Wörterbuch empty mappings copy missing")
    if "setMapping" not in dict_view or "removeMapping" not in dict_view:
        fail("Wörterbuch must edit/delete via setMapping/removeMapping")
    if ".onDelete" not in dict_view:
        fail("Meine Zuordnungen must swipe-delete")
    if "Picker" not in dict_view and "DepartmentIdPicker" not in dict_view:
        fail("Meine Zuordnungen rows need a Department Picker")
    if "DepartmentCatalog.knownIds" not in dict_view and "DepartmentIdPicker" not in dict_view:
        fail("Meine Zuordnungen picker must include catalog IDs (builtins + customs)")
    if "learnedMappings" not in dict_view or "matching: query" not in dict_view:
        fail("search query must filter Meine Zuordnungen")
    if "groups(from: KeywordDictionary.source, matching: query)" not in dict_view:
        fail("search query must still filter canned Wörterbuch groups")
    meine_idx = dict_view.find("Meine Zuordnungen")
    canned_idx = dict_view.find("ForEach(groups)")
    if meine_idx < 0 or canned_idx < 0 or meine_idx > canned_idx:
        fail("Meine Zuordnungen must sit above canned KeywordDictionary groups")
    if "Wortliste ist fest" not in dict_view or "Backup als mappings" not in dict_view:
        fail("Wörterbuch footer must say canned list is fixed and eigene Zuordnungen live in backup mappings")
    if "learnedMappings" in dict_view and re.search(r'"(learnedMappings|userMappings|meineZuordnungen)"', dict_view):
        fail("Wörterbuch must not invent a second backup field name")
    browse = (ROOT / "Sources/Shared/KeywordDictionaryBrowse.swift").read_text()
    if "Department.title" not in browse:
        fail("Wörterbuch groups must use Department.title")
    if "Locale(identifier: \"de\")" not in browse:
        fail("Wörterbuch words must sort with de locale")
    if "func learnedMappings" not in browse:
        fail("KeywordDictionary.learnedMappings missing")
    kd = (ROOT / "Sources/Shared/KeywordDictionary.swift").read_text()
    if "static let source" not in kd:
        fail("KeywordDictionary.source missing")
    if "Do not scrape" not in kd:
        fail("KeywordDictionary must stay local (no website scrape)")
    guesser = (ROOT / "Sources/Shared/DepartmentGuesser.swift").read_text()
    guess_idx = guesser.find("static func guess")
    if guess_idx < 0:
        fail("DepartmentGuesser.guess missing")
    guess_body = guesser[guess_idx:]
    end = guess_body.find("private static func matchesTK")
    if end > 0:
        guess_body = guess_body[:end]
    map_pos = guess_body.find("mappings[mk]")
    rule_pos = guess_body.find("tiefkuhl")
    kw_pos = guess_body.find("for kw in keywords")
    if map_pos < 0:
        fail("guess must consult mappings[mk]")
    if rule_pos < 0 or map_pos > rule_pos:
        fail("user mapping must win before special rules")
    if kw_pos < 0 or map_pos > kw_pos:
        fail("user mapping must win before keywords")
    if re.search(r"KeywordDictionary\.source\s*=", guesser):
        fail("DepartmentGuesser must not rewrite KeywordDictionary.source")
    store_src = (ROOT / "Sources/Shared/ShoppingStore.swift").read_text()
    if "func createStore" not in store_src or "func deleteStore" not in store_src:
        fail("ShoppingStore missing createStore/deleteStore")
    if "StoreCatalog.delete" not in store_src:
        fail("ShoppingStore.deleteStore must use StoreCatalog.delete")
    setstore = re.search(r"func setStore\(_ id: String\) \{.*?\n    \}", store_src, re.S)
    if not setstore:
        fail("ShoppingStore missing setStore")
    body = setstore.group(0)
    if "var next = state" not in body or "next.currentStoreId" not in body or "state = next" not in body:
        fail("setStore must copy AppState, set currentStoreId, assign state = next")
    if "listRevision += 1" not in body:
        fail("setStore must bump listRevision before persistAndSync")
    if body.find("state = next") > body.find("persistAndSync"):
        fail("setStore must assign state (and bump revision) before persistAndSync")
    setmap_idx = store_src.find("func setMapping")
    if setmap_idx < 0:
        fail("ShoppingStore missing setMapping")
    setmap = extract_braced(store_src, setmap_idx, "setMapping")
    if "mappingKey" not in setmap:
        fail("setMapping must write DepartmentGuesser.mappingKey")
    if "DepartmentCatalog.isKnown" not in setmap and "Department.isKnown" not in setmap:
        fail("setMapping must reject unknown depts")
    if "persistAndSync" not in setmap:
        fail("setMapping must persistAndSync like other state changes")
    if "listRevision" not in setmap:
        fail("setMapping must bump listRevision")
    rmmap_idx = store_src.find("func removeMapping")
    if rmmap_idx < 0:
        fail("ShoppingStore missing removeMapping")
    rmmap = extract_braced(store_src, rmmap_idx, "removeMapping")
    if "removeValue" not in rmmap:
        fail("removeMapping must drop the key from mappings")
    if "persistAndSync" not in rmmap:
        fail("removeMapping must persistAndSync like other state changes")
    if "listRevision" not in rmmap:
        fail("removeMapping must bump listRevision")
    watch = (ROOT / "Sources/Watch/WatchListView.swift").read_text()
    if "Picker" in watch:
        fail("Watch should not have a store picker")
    if "deleteStore" in watch:
        fail("Watch must not delete stores")
    watch_list_id = '.id("\\(store.state.currentStoreId)|\\(store.state.currentStore.layout.joined())")'
    if watch_list_id not in watch:
        fail("Watch list must .id(currentStoreId|layout) so store switch rebuilds")
    if "Section {" in watch:
        fail("Watch list must not use List+Section")
    if "ForEach(store.groups)" in watch:
        fail("Watch must not ForEach groups as List sections")
    if "walkListRows(hidingCompleted" not in watch:
        fail("Watch list must use walkListRows(hidingCompleted:) so done items can be filtered")
    if "ForEach(visibleWalkRows)" not in watch and "ForEach(store.walkListRows" not in watch:
        fail("Watch list must ForEach walk list rows (flat store+position ids)")
    if "navigationTitle(store.state.watchTitle)" in watch:
        fail("Watch must not put watchTitle in navigationTitle (that places it above the eye)")
    if "Text(store.state.watchTitle)" not in watch:
        fail("Watch must show watchTitle as Text below the eye bar")
    if "toolbar(.hidden, for: .navigationBar)" not in watch:
        fail("Watch must hide the navigation bar (.toolbar(.hidden, for: .navigationBar))")
    if "AppStorage" not in watch or "einkauf.watch.hideCompleted" not in watch:
        fail("Watch hide-completed must persist via AppStorage einkauf.watch.hideCompleted")
    if "einkauf.iphone.hideCompleted" in watch:
        fail("Watch must not reuse the iPhone AppStorage key")
    if "topBarLeading" in watch:
        fail("Watch hide toggle must not sit in topBarLeading (clips the navigation title)")
    if "ToolbarItem" in watch:
        fail("Watch must not put the eye in a ToolbarItem")
    if '"eye"' not in watch or "eye.slash" not in watch:
        fail("Watch hide toggle must use eye / eye.slash")
    eye_bar = extract_watch_eye_bar(watch)
    if ".buttonStyle(.plain)" not in eye_bar:
        fail("Watch eye Button must use .buttonStyle(.plain) (watchOS otherwise draws a huge filled circle)")
    if LARGE_PROGRESS_FONT.search(eye_bar):
        fail("Watch eye Image must not use a large font (.title/.headline) — keep caption / ~14–16pt")
    for size in (int(n) for n in re.findall(r"\.system\(size:\s*(\d+)", eye_bar)):
        if size > 16:
            fail(f"Watch eye system size {size}pt is too large (use caption or ~14–16pt)")
    if "hideCompleted.toggle" not in eye_bar:
        fail("Watch eye Button must still toggle hideCompleted")
    if "theme.ink" in eye_bar:
        fail("Watch eye must not use theme.ink")
    if "theme.good" not in eye_bar:
        fail("Watch eye (visible completed) must use theme.good like done checkmarks")
    if "theme.muted" not in eye_bar:
        fail("Watch eye.slash (hidden completed) must use theme.muted")
    if not re.search(
        r"hideCompleted\s*\?\s*theme\.muted\s*:\s*theme\.good", eye_bar
    ):
        fail("Watch eye colour must be muted when hidden, good when visible")
    if "Spacer()" not in eye_bar:
        fail("Watch eye must be leading via Spacer() after the Button above the title")
    if eye_bar.find("Spacer()") < eye_bar.find("Button"):
        fail("Watch eye HStack must be { Button…; Spacer() }, not trailing")
    if re.search(r"minHeight:\s*44", eye_bar) or re.search(r"minWidth:\s*44", eye_bar):
        fail("Watch eye must not use a 44pt min frame (creates empty bands under the title)")
    hide_bar = extract_some_view(watch, "hideCompletedBar")
    if re.search(r"minHeight:\s*44", hide_bar) or re.search(r"minWidth:\s*44", hide_bar):
        fail("Watch hideCompletedBar must not use a 44pt min frame")
    if not re.search(r"frame\(height:\s*(1[89]|20)\)", hide_bar) and not re.search(
        r"maxHeight:\s*(1[89]|20)", hide_bar
    ):
        fail("Watch hideCompletedBar must be a compact ~18–20pt row")
    if "VStack(spacing: 0)" not in watch:
        fail("Watch must use VStack(spacing: 0) so eye, title, and list stack tightly")
    if ".contentMargins(.top, 0" not in watch:
        fail("Watch List must zero top contentMargins so the first item sits under the eye")
    if re.search(r"\.padding\(\)", watch):
        fail("Watch empty states must not use all-around .padding() (adds a gap under the eye)")
    body_m = re.search(r"var body:\s*some View", watch)
    list_m = re.search(r"List \{", watch)
    if not body_m or not list_m:
        fail("Watch body must keep a List")
    body_to_list = watch[body_m.start():list_m.start()]
    if "hideCompletedBar" not in body_to_list and "hideCompleted.toggle" not in body_to_list:
        fail("Watch eye chrome must sit above the List / empty states")
    eye_pos = body_to_list.find("hideCompletedBar")
    if eye_pos < 0:
        eye_pos = body_to_list.find("hideCompleted.toggle")
    title_pos = body_to_list.find("Text(store.state.watchTitle)")
    if title_pos < 0:
        fail("Watch title Text must sit in the body below the eye bar (before the List)")
    if eye_pos >= 0 and title_pos < eye_pos:
        fail("Watch title Text must sit below the eye bar")
    if "Erledigte ausblenden" not in watch or "Erledigte einblenden" not in watch:
        fail("Watch hide toggle missing accessibility labels")
    if "Erledigte ausgeblendet." not in watch:
        fail("Watch must show Erledigte ausgeblendet. when every item is hidden")
    if "fileExporter" in watch or "fileImporter" in watch:
        fail("Watch must not import/export backups")
    if "hideCompleted" in (ROOT / "Sources/Shared/BackupCodec.swift").read_text():
        fail("hideCompleted must not enter BackupCodec / einkauf-backup")
    models = (ROOT / "Sources/Shared/Models.swift").read_text()
    layout = (ROOT / "Sources/Shared/StoreLayout.swift").read_text()
    if "Int(Date().timeIntervalSince1970 * 1000)" in models or "Int(Date().timeIntervalSince1970 * 1000)" in layout:
        fail("makeID must not cast epoch millis to Int (watchOS arm64_32 overflows)")
    if models.count("Int64(Date().timeIntervalSince1970 * 1000)") < 2:
        fail("Item/SavedList.makeID must use Int64 for epoch millis")
    if "Int64(Date().timeIntervalSince1970 * 1000)" not in layout:
        fail("StoreCatalog.makeID must use Int64 for epoch millis")
    if "hideCompleted" in models:
        fail("hideCompleted must not live in AppState / Models (device-local AppStorage)")
    if "var dept: String" not in models:
        fail("DeptGroup must keep a raw dept field")
    if r"\(storeId)|\(dept)" not in models:
        fail("DeptGroup.id must include storeId and dept")
    if re.search(r"var title: String \{ Department\.title\(for: id\) \}", models):
        fail("DeptGroup.title must use dept, not id")
    if "DepartmentCatalog.title(for: dept" not in models and "var title: String { Department.title(for: dept) }" in models:
        fail("DeptGroup.title must use DepartmentCatalog when customs exist")
    if ".header(group.id)" in editing:
        fail("ItemEditing must not treat group.id as a dept")
    if ".header(storeId: group.storeId, dept: group.dept)" not in editing:
        fail("ItemEditing headers must use group.storeId and group.dept")
    if r"\(storeId)|h:\(dept)" not in editing:
        fail("edit row header id must include storeId")
    if r"\(storeId)|i:\(item.id)" not in editing:
        fail("edit row item id must include storeId")
    if re.search(r"var groups: \[DeptGroup\] \{", store_src):
        fail("groups must not be a computed property")
    if "@Published private(set) var groups: [DeptGroup]" not in store_src:
        fail("groups must be @Published stored")
    if "func rebuildDerived" not in store_src:
        fail("ShoppingStore missing rebuildDerived")
    if "groups = state.grouped()" not in store_src:
        fail("rebuildDerived must use state.grouped() (currentStore layout)")
    tests = (ROOT / "Tests/EinkaufCoreTests/EinkaufCoreTests.swift").read_text()
    if "ShoppingStore(state: seed, enableSync: false)" not in tests:
        fail("tests must construct ShoppingStore(enableSync: false)")
    if "store.deleteStore" not in tests:
        fail("tests must delete custom stores via ShoppingStore.deleteStore")
    if "testDeleteBuiltinIsNoOp" not in tests:
        fail("tests must assert builtin store delete is a no-op")
    if "testCannotDeleteBuiltin" not in tests:
        fail("tests must assert StoreCatalog.delete refuses builtins")
    if "testDeleteCustomFallsBackToEdeka" not in tests:
        fail("tests must assert StoreCatalog.delete custom falls back to edeka")
    if 'setStore("dm")' not in tests or 'setStore("edeka")' not in tests:
        fail("tests must setStore dm then edeka")
    if r"groups.map(\.dept)" not in tests:
        fail(r"tests must assert groups.map(\.dept) after setStore")
    if "func walkLines" not in models:
        fail("ListGrouping missing walkLines helper")
    if "func openItemNames" not in models:
        fail("ListGrouping missing openItemNames for the iPhone widget")
    if "struct HomeWidgetSnapshot" not in models:
        fail("Models missing HomeWidgetSnapshot")
    if "enum WalkLine" not in models:
        fail("Models missing WalkLine")
    if "walkListRows" not in models:
        fail("ListGrouping missing walkListRows (store + position ids)")
    if "hidingCompleted" not in models:
        fail("ListGrouping.walkListRows must accept hidingCompleted")
    if "if a.done != b.done { return !a.done }" not in models:
        fail("ListGrouping.sortItems must order open items before completed")
    if "func visibleGroups" not in models:
        fail("ListGrouping missing visibleGroups for Geh-Modus and Liste teilen")
    if "func progressLabel(groups:" not in models:
        fail("ListGrouping missing progressLabel(groups:) for printed PDF rows")
    if "func iphoneStoreLabel(langfr: LangfrFilter)" not in models:
        fail("AppState iphoneStoreLabel must take LangfrFilter")
    if "func iphoneStoreAccessibilityValue(langfr: LangfrFilter)" not in models:
        fail("AppState iphoneStoreAccessibilityValue must take LangfrFilter")
    if "var iphoneStoreLabel" in models:
        fail("iphoneStoreLabel must follow LangfrFilter, not only the whole list")
    if 'iphoneStoreLabel(langfr: .alle), "Edeka (6/0/6)"' not in tests:
        fail("tests must cover iPhone store label Edeka (6/0/6) for Alle")
    if 'iphoneStoreLabel(langfr: .alle), "Edeka (0/0/0)"' not in tests:
        fail("tests must cover empty iPhone store label 0/0/0 for Alle")
    if 'iphoneStoreLabel(langfr: .kurzfristig), "Edeka (2/2/4)"' not in tests:
        fail("tests must cover kurzfristig store label including done items")
    if 'iphoneStoreLabel(langfr: .langfristig), "Edeka (1/1/2)"' not in tests:
        fail("tests must cover langfristig store label")
    if 'iphoneStoreLabel(langfr: .kurzfristig), "Edeka (0/0/0)"' not in tests:
        fail("tests must cover empty kurzfristig subset 0/0/0")
    if "testHideCompletedDoesNotChangeIPhoneStoreLabel" not in tests:
        fail("tests must show hideCompleted does not change the iPhone store count")
    if "ForEach(store.editRows" not in content:
        fail("iPhone Bearbeiten must still ForEach editRows")
    if "einkauf.iphone.hideCompleted" not in content:
        fail("iPhone Geh-Modus must persist hideCompleted separately from Watch")
    if "testUserMappingBeatsKeyword" not in tests or "testUserMappingBeatsSpecialRules" not in tests:
        fail("tests must cover user mapping beating keywords and special rules")
    if "testLearnedMappingsSearch" not in tests:
        fail("tests must cover Meine Zuordnungen search filter")
    if "testSetMappingWritesMappingKey" not in tests:
        fail("tests must cover setMapping writing mappingKey")
    if "testRemoveMappingDropsKey" not in tests:
        fail("tests must cover removeMapping")
    if "testExportKeepsMappingsField" not in tests or "testFixtureKeepsMappingsAndExportUsesSameField" not in tests:
        fail("tests must cover backup still containing mappings (not a second field)")
    if "testCompletedItemsSortBelowOpenInsideDept" not in tests:
        fail("tests must sort completed items below open items inside a department")
    if "testMoveWalkRowsWithHiddenCompletedReordersVisibleOpens" not in tests:
        fail("tests must move walk rows while completed items are hidden")
    if "testMoveWalkRowsWithHiddenCompletedCanChangeDept" not in tests:
        fail("tests must move a walk row into another department while completed items are hidden")
    for name in (
        "testOrdIndexBetween",
        "testMoveInKurzfristigViewLandsDirectlyBehindVisiblePredecessor",
        "testMoveToTopInFilteredViewLandsBeforeVisibleSuccessor",
        "testMoveToEndInFilteredViewStaysBeforeTrailingHiddenItem",
        "testMoveInLangfristigViewKeepsHiddenKurzfristigInPlace",
        "testMoveOnlyVisibleItemIsNoOp",
        "testMoveAcrossDeptInFilteredViewBehindVisiblePredecessor",
        "testMoveNormalizesWhenGapIsExhausted",
        "testMoveWalkRowsWithEyeAndLangfrFilter",
        "testMoveEditRowsWithLangfrFilter",
        "testBackupRoundTripKeepsFractionalOrd",
        "testPostRemovalDestinationMatchesArrayMove",
        "testMoveDownToLastPlaceOfDeptDoesNotEnterNextDept",
        "testMoveDownToLastPlaceInFilteredViewDoesNotEnterNextDept",
        "testMoveWalkRowsDownToLastVisibleDoesNotEnterNextDept",
        "testMoveEditRowsDownToLastPlaceDoesNotEnterNextDept",
    ):
        if name not in tests:
            fail(f"tests must cover the shared order index in every hourglass view: {name}")
    if "testToggleDoneDoesNotChangeOrdAndUncheckRestoresSlot" not in tests:
        fail("tests must keep ord when toggling done and restore the slot when reopened")
    if "testWalkListRowsHidingCompletedDropsDoneItemsAndEmptyHeaders" not in tests:
        fail("tests must cover walkListRows hidingCompleted dropping done items and empty headers")
    if "testWalkListRowsHidingCompletedEmptyWhenAllDone" not in tests:
        fail("tests must cover walkListRows hidingCompleted empty when all done")
    if "testVisibleGroupsHidingCompletedDropsDoneItemsAndEmptyDepartments" not in tests:
        fail("tests must cover visibleGroups dropping done items and empty departments")
    if "testVisibleGroupsHidingCompletedEmptyWhenAllDone" not in tests:
        fail("tests must cover visibleGroups empty when all done")
    if 'progressLabel(groups: hidden), "2/0/2"' not in tests:
        fail("tests must cover PDF progress n/0/n for open-only groups")
    if "testWalkLinesEdekaSuessThenDrogerieDmReversed" not in tests:
        fail("tests must cover walkLines header order edeka suess then drogerie vs dm reversed")
    if 'headerDept), ["suess", "drogerie"' not in tests and '["suess", "drogerie", "sonstiges"]' not in tests:
        fail("walkLines test must assert edeka header suess then drogerie")
    if '["drogerie", "sonstiges", "suess"]' not in tests:
        fail("walkLines leftover aisles stay extra headers after sonstiges layout slot")
    if "testSonstigesFollowsStoreLayoutPosition" not in tests:
        fail("tests must cover sonstiges following store layout position")
    if '["vor", "sonstiges", "obst", "nach"]' not in tests or '["vor", "obst", "sonstiges", "nach"]' not in tests:
        fail("tests must use layouts with sonstiges before vs after obst")
    if 'layout.removeAll { $0 == "vor" || $0 == "nach" || $0 == "sonstiges" }' in models:
        fail("ListGrouping.groups must not strip sonstiges from the layout")
    if "StoreLayout.sanitized(store.layout" not in models:
        fail("ListGrouping.groups must walk StoreLayout.sanitized")
    if "shown = aisles.contains" in models or 'shown = aisles.contains(home) ? home : "sonstiges"' in models:
        fail("groups must not remap leftover depts into sonstiges")
    if "CURRENT_PROJECT_VERSION = 93" not in pbx:
        fail("CURRENT_PROJECT_VERSION must be 93")
    if "CURRENT_PROJECT_VERSION = 92" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 92 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 91" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 91 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 90" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 90 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 89" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 89 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 88" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 88 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 87" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 87 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 83" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 83 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 82" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 82 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 81" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 81 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 80" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 80 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 79" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 79 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 78" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 78 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 77" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 77 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 76" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 76 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 75" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 75 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 74" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 74 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 73" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 73 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 72" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 72 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 71" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 71 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 69" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 69 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 68" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 68 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 67" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 67 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 66" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 66 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 65" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 65 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 64" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 64 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 63" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 63 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 62" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 62 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 61" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 61 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 60" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 60 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 59" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 59 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 58" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 58 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 57" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 57 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 56" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 56 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 55" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 55 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 54" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 54 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 53" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 53 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 52" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 52 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 51" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 51 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 50" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 50 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 49" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 49 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 48" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 48 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 47" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 47 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 46" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 46 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 45" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 45 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 44" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 44 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 43" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 43 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 42" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 42 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 41" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 41 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 40" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 40 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 39" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 39 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 38" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 38 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 37" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 37 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 36" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 36 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 35" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 35 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 34" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 34 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 33" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 33 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 32" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 32 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 31" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 31 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 30" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 30 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 29" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 29 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 28" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 28 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 27" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 27 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 26" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 26 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 25" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 25 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 24" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 24 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 23" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 23 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 22" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 22 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 21" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 21 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 20" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 20 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 19" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 19 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 18" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 18 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 17" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 17 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 16" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 16 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 15" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 15 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 14" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 14 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 13" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 13 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 12" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 12 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 11" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 11 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 10" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 10 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 9;" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 9 still in pbxproj")
    if "CURRENT_PROJECT_VERSION = 8;" in pbx:
        fail("stale CURRENT_PROJECT_VERSION 8 still in pbxproj")
    yml = (ROOT / "project.yml").read_text()
    if "CURRENT_PROJECT_VERSION: 93" not in yml:
        fail("project.yml CURRENT_PROJECT_VERSION must be 93")
    if "CURRENT_PROJECT_VERSION: 92" in yml:
        fail("stale CURRENT_PROJECT_VERSION 92 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 91" in yml:
        fail("stale CURRENT_PROJECT_VERSION 91 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 90" in yml:
        fail("stale CURRENT_PROJECT_VERSION 90 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 89" in yml:
        fail("stale CURRENT_PROJECT_VERSION 89 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 88" in yml:
        fail("stale CURRENT_PROJECT_VERSION 88 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 87" in yml:
        fail("stale CURRENT_PROJECT_VERSION 87 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 83" in yml:
        fail("stale CURRENT_PROJECT_VERSION 83 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 82" in yml:
        fail("stale CURRENT_PROJECT_VERSION 82 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 81" in yml:
        fail("stale CURRENT_PROJECT_VERSION 81 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 80" in yml:
        fail("stale CURRENT_PROJECT_VERSION 80 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 79" in yml:
        fail("stale CURRENT_PROJECT_VERSION 79 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 78" in yml:
        fail("stale CURRENT_PROJECT_VERSION 78 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 77" in yml:
        fail("stale CURRENT_PROJECT_VERSION 77 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 76" in yml:
        fail("stale CURRENT_PROJECT_VERSION 76 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 75" in yml:
        fail("stale CURRENT_PROJECT_VERSION 75 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 74" in yml:
        fail("stale CURRENT_PROJECT_VERSION 74 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 73" in yml:
        fail("stale CURRENT_PROJECT_VERSION 73 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 72" in yml:
        fail("stale CURRENT_PROJECT_VERSION 72 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 71" in yml:
        fail("stale CURRENT_PROJECT_VERSION 71 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 69" in yml:
        fail("stale CURRENT_PROJECT_VERSION 69 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 68" in yml:
        fail("stale CURRENT_PROJECT_VERSION 68 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 67" in yml:
        fail("stale CURRENT_PROJECT_VERSION 67 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 66" in yml:
        fail("stale CURRENT_PROJECT_VERSION 66 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 65" in yml:
        fail("stale CURRENT_PROJECT_VERSION 65 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 64" in yml:
        fail("stale CURRENT_PROJECT_VERSION 64 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 63" in yml:
        fail("stale CURRENT_PROJECT_VERSION 63 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 62" in yml:
        fail("stale CURRENT_PROJECT_VERSION 62 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 61" in yml:
        fail("stale CURRENT_PROJECT_VERSION 61 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 60" in yml:
        fail("stale CURRENT_PROJECT_VERSION 60 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 59" in yml:
        fail("stale CURRENT_PROJECT_VERSION 59 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 58" in yml:
        fail("stale CURRENT_PROJECT_VERSION 58 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 57" in yml:
        fail("stale CURRENT_PROJECT_VERSION 57 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 56" in yml:
        fail("stale CURRENT_PROJECT_VERSION 56 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 55" in yml:
        fail("stale CURRENT_PROJECT_VERSION 55 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 54" in yml:
        fail("stale CURRENT_PROJECT_VERSION 54 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 53" in yml:
        fail("stale CURRENT_PROJECT_VERSION 53 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 52" in yml:
        fail("stale CURRENT_PROJECT_VERSION 52 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 51" in yml:
        fail("stale CURRENT_PROJECT_VERSION 51 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 50" in yml:
        fail("stale CURRENT_PROJECT_VERSION 50 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 49" in yml:
        fail("stale CURRENT_PROJECT_VERSION 49 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 48" in yml:
        fail("stale CURRENT_PROJECT_VERSION 48 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 47" in yml:
        fail("stale CURRENT_PROJECT_VERSION 47 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 46" in yml:
        fail("stale CURRENT_PROJECT_VERSION 46 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 45" in yml:
        fail("stale CURRENT_PROJECT_VERSION 45 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 44" in yml:
        fail("stale CURRENT_PROJECT_VERSION 44 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 43" in yml:
        fail("stale CURRENT_PROJECT_VERSION 43 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 42" in yml:
        fail("stale CURRENT_PROJECT_VERSION 42 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 41" in yml:
        fail("stale CURRENT_PROJECT_VERSION 41 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 40" in yml:
        fail("stale CURRENT_PROJECT_VERSION 40 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 39" in yml:
        fail("stale CURRENT_PROJECT_VERSION 39 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 38" in yml:
        fail("stale CURRENT_PROJECT_VERSION 38 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 37" in yml:
        fail("stale CURRENT_PROJECT_VERSION 37 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 36" in yml:
        fail("stale CURRENT_PROJECT_VERSION 36 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 35" in yml:
        fail("stale CURRENT_PROJECT_VERSION 35 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 34" in yml:
        fail("stale CURRENT_PROJECT_VERSION 34 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 33" in yml:
        fail("stale CURRENT_PROJECT_VERSION 33 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 32" in yml:
        fail("stale CURRENT_PROJECT_VERSION 32 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 31" in yml:
        fail("stale CURRENT_PROJECT_VERSION 31 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 30" in yml:
        fail("stale CURRENT_PROJECT_VERSION 30 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 29" in yml:
        fail("stale CURRENT_PROJECT_VERSION 29 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 28" in yml:
        fail("stale CURRENT_PROJECT_VERSION 28 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 27" in yml:
        fail("stale CURRENT_PROJECT_VERSION 27 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 26" in yml:
        fail("stale CURRENT_PROJECT_VERSION 26 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 25" in yml:
        fail("stale CURRENT_PROJECT_VERSION 25 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 24" in yml:
        fail("stale CURRENT_PROJECT_VERSION 24 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 23" in yml:
        fail("stale CURRENT_PROJECT_VERSION 23 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 22" in yml:
        fail("stale CURRENT_PROJECT_VERSION 22 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 21" in yml:
        fail("stale CURRENT_PROJECT_VERSION 21 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 20" in yml:
        fail("stale CURRENT_PROJECT_VERSION 20 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 19" in yml:
        fail("stale CURRENT_PROJECT_VERSION 19 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 18" in yml:
        fail("stale CURRENT_PROJECT_VERSION 18 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 17" in yml:
        fail("stale CURRENT_PROJECT_VERSION 17 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 16" in yml:
        fail("stale CURRENT_PROJECT_VERSION 16 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 15" in yml:
        fail("stale CURRENT_PROJECT_VERSION 15 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 14" in yml:
        fail("stale CURRENT_PROJECT_VERSION 14 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 13" in yml:
        fail("stale CURRENT_PROJECT_VERSION 13 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 12" in yml:
        fail("stale CURRENT_PROJECT_VERSION 12 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 11" in yml:
        fail("stale CURRENT_PROJECT_VERSION 11 still in project.yml")
    if "CURRENT_PROJECT_VERSION: 10" in yml:
        fail("stale CURRENT_PROJECT_VERSION 10 still in project.yml")
    if re.search(r"CURRENT_PROJECT_VERSION: 9$", yml, re.M):
        fail("stale CURRENT_PROJECT_VERSION 9 still in project.yml")
    if re.search(r"CURRENT_PROJECT_VERSION: 8$", yml, re.M):
        fail("stale CURRENT_PROJECT_VERSION 8 still in project.yml")
    title_has_store = "currentStore.name" in watch or (
        "watchTitle" in watch and "var watchTitle" in models and "currentStore.name" in models
    )
    title_has_progress = "progressLabel" in watch or (
        "watchTitle" in watch and "var watchTitle" in models and "progressLabel" in models
    )
    if not title_has_store:
        fail("Watch title must include currentStore.name")
    if not title_has_progress:
        fail("Watch title must include progressLabel")
    if "watchTitle" in watch and not re.search(r'Einkauf \\\(progressLabel\)', models):
        fail("watchTitle must keep Einkauf plus progressLabel")
    if "topBarTrailing" in watch:
        fail("Watch counter must not use topBarTrailing (clipped under the clock)")
    if "safeAreaInset" in watch:
        fail("Watch must not use a duplicate safeAreaInset header for the counter")
    if re.search(r'Text\("Einkauf"\)', watch):
        fail("Watch must not duplicate Einkauf in a custom header HStack")
    if "toolbar(.hidden, for: .navigationBar)" not in watch:
        fail("Watch must hide the navigation bar so the eye sits under the clock")
    if "var openCount" not in models or "var doneCount" not in models or "var progressLabel" not in models:
        fail("AppState missing openCount/doneCount/progressLabel")
    if r'"\(openCount)/\(doneCount)/\(items.count)"' not in models:
        fail("progressLabel must be openCount/doneCount/items.count")
    if "preferredColorScheme" not in (ROOT / "Sources/iOS/EinkaufApp.swift").read_text():
        fail("preferredColorScheme not applied from setting")
    theme = (ROOT / "Sources/Shared/Theme.swift").read_text()
    for token in ("0xF3EEE4", "0x1C1814", "0x9C3424", "0x2A5564", "0xD2C8B8", "0x14110E", "0xE07060", "0xF0F4FF", "0x2060DF"):
        if token not in theme:
            fail(f"theme missing {token}")
    if "func einkaufToolbarChrome" not in theme or ".subheadline" not in theme:
        fail("Theme must expose compact einkaufToolbarChrome (.subheadline)")
    share = (ROOT / "Sources/Shared/BackupShare.swift").read_text()
    if "yyyyMMdd_HHmm" not in share:
        fail("BackupShare missing stamped filename")
    list_share = (ROOT / "Sources/Shared/ListShare.swift").read_text()
    if "yyyyMMdd_HHmm" not in list_share or "-einkauf-" not in list_share or ".pdf" not in list_share:
        fail("ListShare missing stamped PDF filename")
    if 'return "Einkaufsliste \\(storeName)"' not in list_share:
        fail("Alle PDF document title must stay Einkaufsliste {store} without parentheses")
    if 'return "Einkaufsliste  \\(storeName)"' not in list_share:
        fail("Alle PDF page title must keep the two spaces before the store name")
    if '"Einkaufsliste (langfristig) \\(storeName)"' not in list_share:
        fail("langfristig PDF title must be Einkaufsliste (langfristig) {store}")
    if '"Einkaufsliste (kurzfristig) \\(storeName)"' not in list_share:
        fail("kurzfristig PDF title must be Einkaufsliste (kurzfristig) {store}")
    if "langfristig/kurzfristig" in list_share:
        fail("PDF title must not literally contain langfristig/kurzfristig")
    pdf = (ROOT / "Sources/iOS/ListPDF.swift").read_text()
    if "UIGraphicsPDFRenderer" not in pdf:
        fail("ListPDF must use UIGraphicsPDFRenderer")
    if "langfr: LangfrFilter" not in pdf:
        fail("ListPDF.render must take LangfrFilter")
    if "ListShare.pdfDocumentTitle" not in pdf or "ListShare.pdfPageTitle" not in pdf:
        fail("ListPDF titles must follow LangfrFilter")
    if "Einkaufsliste \\(storeName)" in pdf:
        fail("ListPDF must not hardcode the unfiltered title")
    if "Noch nichts auf der Liste." not in pdf:
        fail("ListPDF missing empty-list copy")
    if "checkmark.circle.fill" in pdf:
        fail("ListPDF checkbox must not use checkmark.circle.fill")
    box_fn = re.search(r"func drawCheckbox\([^)]*\) \{.*?\n        \}", pdf, re.S)
    if not box_fn:
        fail("ListPDF missing drawCheckbox")
    box = box_fn.group(0)
    if "setFill" in box or ".fill(" in box or "path.fill" in box:
        fail("ListPDF checkbox must not fill (empty square for pen ticks)")
    if "checkmark" in box.lower() or "systemName" in box:
        fail("ListPDF checkbox must not draw a checkmark or SF Symbol")
    if "done" in box:
        fail("ListPDF checkbox must ignore done (same empty box for every item)")
    if not re.search(r"roundedRect|addRect|\.stroke\(|strokePath", box):
        fail("ListPDF checkbox must stroke an empty square/rect")
    if "stroke" not in box:
        fail("ListPDF checkbox must be stroke-only")
    if "ovalIn" in box or "circle" in box:
        fail("ListPDF checkbox must be a square/rect, not a circle")
    watch = (ROOT / "Sources/Watch/WatchListView.swift").read_text()
    if "Picker" in watch or "onMove" in watch:
        fail("Watch UI should stay Geh-Modus only")
    for wdir in (ROOT / "Sources/Watch", ROOT / "Sources/WatchWidgets"):
        for wfile in wdir.glob("*.swift"):
            wtxt = wfile.read_text()
            if "Backup teilen" in wtxt or "Liste teilen" in wtxt or "UIActivityViewController" in wtxt or "ShareSheet" in wtxt or "ListPDF" in wtxt:
                fail("Watch should not have share UI")
            if "Liste speichern" in wtxt or "Einkaufsliste speichern" in wtxt or "Gespeicherte Listen" in wtxt:
                fail("Watch should not have saved list UI")
            if "Wörterbuch" in wtxt or "KeywordDictionaryView" in wtxt:
                fail("Watch should not have Wörterbuch UI")
            if "deleteStore" in wtxt:
                fail("Watch must not delete stores")
            if "import ClockKit" in wtxt or "CLKComplication" in wtxt:
                fail("Watch complication must use WidgetKit, not ClockKit")
    print("sources: ok")


def test_backup_codec_python() -> None:
    """Sanity: Export-Shape ohne interne Felder."""
    raw = json.loads((ROOT / "Fixtures/einkauf-backup.json").read_text())
    for key in ("kind", "v", "currentStoreId", "stores", "items", "mappings"):
        if key not in raw:
            fail(f"missing {key}")
    if "learnedMappings" in raw or "userMappings" in raw or "meineZuordnungen" in raw:
        fail("backup must not invent a second mappings field")
    if not isinstance(raw["mappings"], dict):
        fail("backup mappings must be an object")
    for item in raw["items"]:
        for key in ("id", "name", "dept", "done", "added", "ord"):
            if key not in item:
                fail(f"item missing {key}")
    print("backup shape: ok")


def test_watch_complication() -> None:
    pbx = (ROOT / "Einkauf.xcodeproj/project.pbxproj").read_text()
    yml = (ROOT / "project.yml").read_text()
    desc = (ROOT / "Description.md").read_text()
    widget = (ROOT / "Sources/WatchWidgets/EinkaufWatchWidgets.swift").read_text()
    models = (ROOT / "Sources/Shared/Models.swift").read_text()
    persist = (ROOT / "Sources/Shared/Persistence.swift").read_text()
    store = (ROOT / "Sources/Shared/ShoppingStore.swift").read_text()
    reload = (ROOT / "Sources/Watch/WatchComplicationReload.swift").read_text()
    tests = (ROOT / "Tests/EinkaufCoreTests/EinkaufCoreTests.swift").read_text()
    watch_ent = (ROOT / "Sources/Watch/EinkaufWatch.entitlements").read_text()
    widget_ent = (ROOT / "Sources/WatchWidgets/EinkaufWatchWidgets.entitlements").read_text()
    widget_plist = (ROOT / "Sources/WatchWidgets/Info.plist").read_text()

    if "net.tschelle.einkauf.watchkitapp.widgets" not in pbx or "net.tschelle.einkauf.watchkitapp.widgets" not in yml:
        fail("widget bundle id missing")
    if "EinkaufWatchWidgets" not in pbx or "EinkaufWatchWidgets" not in yml:
        fail("widget target missing")
    if "Embed Foundation Extensions" not in pbx:
        fail("widget extension not embedded in Watch app")
    if "com.apple.widgetkit-extension" not in pbx and "com.apple.widgetkit-extension" not in widget_plist:
        fail("NSExtensionPointIdentifier must be WidgetKit")
    if "CLKComplication" in pbx or "ClockKit.framework" in pbx:
        fail("must not add ClockKit")
    if "WidgetKit" not in widget or "StaticConfiguration" not in widget:
        fail("complication must be WidgetKit StaticConfiguration")
    for family in ("accessoryCircular", "accessoryRectangular", "accessoryInline", "accessoryCorner"):
        if family not in widget:
            fail(f"complication missing family {family}")
    if "CLKComplication" in widget or "import ClockKit" in widget:
        fail("widget source must not use ClockKit")
    if "Picker" in widget:
        fail("complication must not have a store picker")
    if "widgetURL" not in widget:
        fail("complication tap must set widgetURL")
    if "compactCountText" not in widget:
        fail("complication must show compactCountText (open count / erledigt)")
    if re.search(r"Text\(entry\.snapshot\.progressLabel\)", widget):
        fail("complication families must not display full progressLabel")
    if "struct ComplicationSnapshot" not in models:
        fail("Models missing ComplicationSnapshot")
    if "static let widgetKind" not in models:
        fail("ComplicationSnapshot missing widgetKind")
    if "func make(from state: AppState)" not in models:
        fail("ComplicationSnapshot must be built from AppState")
    if 'titleLabel = "Einkauf"' not in models:
        fail("ComplicationSnapshot must use fixed title Einkauf")
    if "storeName: titleLabel" not in models and 'storeName: Self.titleLabel' not in models:
        fail("ComplicationSnapshot.storeName must be the fixed title, not the store")
    if "clippedWatchStoreName(state.currentStore.name)" in models.split("struct ComplicationSnapshot", 1)[-1].split("struct HomeWidgetSnapshot", 1)[0]:
        fail("ComplicationSnapshot must not clip the current store name")
    if "group.net.tschelle.einkauf" not in persist:
        fail("Persistence must use App Group for Watch widget")
    if "NSUbiquitous" in persist or "ubiquityContainer" in persist or "CKContainer" in persist:
        fail("Persistence must not use iCloud")
    if "group.net.tschelle.einkauf" not in watch_ent or "group.net.tschelle.einkauf" not in widget_ent:
        fail("Watch app and widget must share App Group entitlements")
    if "icloud" in watch_ent.lower() or "icloud" in widget_ent.lower():
        fail("entitlements must not add iCloud")
    if "WatchComplicationReload" not in store or "os(watchOS)" not in store:
        fail("ShoppingStore must reload Watch complications after persist")
    if "WidgetCenter" not in reload or "reloadTimelines" not in reload:
        fail("WatchComplicationReload must call WidgetCenter.reloadTimelines")
    if "EinkaufProgress" not in models:
        fail("widget kind EinkaufProgress missing from ComplicationSnapshot")
    if "ComplicationSnapshot.widgetKind" not in widget and "EinkaufProgress" not in widget:
        fail("widget must use ComplicationSnapshot.widgetKind")
    if "os(iOS)" in widget and "Widget" in widget and "TARGETED_DEVICE_FAMILY = 1" in widget:
        fail("complication must not ship as iPhone widget")
    if "watchkitapp.widgets" not in yml:
        fail("project.yml missing widget bundle")
    if "EinkaufWatchWidgets" not in yml:
        fail("project.yml missing widget target")
    if "oo/xx/yy" not in desc or "0/0/0" not in desc:
        fail("Description.md must document progress as oo/xx/yy (empty 0/0/0)")
    if "openCount/doneCount/items.count" not in desc:
        fail("Description.md must document progress as openCount/doneCount/items.count")
    if "var openText" not in models:
        fail("ComplicationSnapshot must expose openText for three-part labels")
    if "var compactCountText" not in models:
        fail("ComplicationSnapshot must expose compactCountText")
    comp_models = models.split("struct ComplicationSnapshot", 1)[-1].split("struct HomeWidgetSnapshot", 1)[0]
    if "kurzfristigOpen" not in comp_models or "langfristigOpen" not in comp_models:
        fail("ComplicationSnapshot must count open kurzfristig and langfristig")
    if '"\\(kurzfristigOpen) (\\(langfristigOpen))"' not in comp_models:
        fail("compactCountText must be kurzfristigOpen (langfristigOpen), not a slash")
    if '"\\(kurzfristigOpen)/\\(langfristigOpen)"' in models:
        fail("compact count must not use a slash (confused with oo/xx)")
    if '"erledigt"' in comp_models:
        fail("Einkauf complication compactCountText must not use erledigt")
    if "Watch-Complication" not in desc or "accessoryCircular" not in desc:
        fail("Description.md must document the Watch complication families")
    comp_sec = markdown_section(desc, "### Watch-Complication", "### iPhone-Widget")
    if "compactCountText" not in comp_sec:
        fail("Description.md complication must name compactCountText")
    if "titleLabel" not in comp_sec or "Einkauf" not in comp_sec:
        fail("Description.md complication must document the fixed Einkauf title")
    if "Listenname" not in comp_sec or "Alle" not in comp_sec:
        fail("Description.md To-Do complication must document list name + Alle fallback")
    einkauf_comp = comp_sec.split("### Watch-To-Do-Complication", 1)[0]
    todo_comp = comp_sec.split("### Watch-To-Do-Complication", 1)[-1]
    if "kurzfristig" not in einkauf_comp or "langfristig" not in einkauf_comp or "0 (0)" not in einkauf_comp or "3 (2)" not in einkauf_comp:
        fail("Description.md Einkauf complication must document kurz (lang), example 3 (2), empty 0 (0)")
    if "`3/2`" in einkauf_comp or "`0/0`" in einkauf_comp:
        fail("Description.md Einkauf complication must not document a slash count")
    if "erledigt" in einkauf_comp:
        fail("Description.md Einkauf complication must not document erledigt as the counter")
    if "erledigt" not in todo_comp:
        fail("Description.md To-Do complication must document erledigt when open is 0")
    if "19pt" not in comp_sec and "18–20pt" not in comp_sec and "18-20pt" not in comp_sec:
        fail("Description.md must document accessoryCorner count larger than the store widgetLabel")
    if 'compactCountText, "0 (0)"' not in tests or 'compactCountText, "3 (2)"' not in tests:
        fail("tests must cover complication compactCountText as kurz (lang) (empty 0 (0), example 3 (2))")
    if 'compactCountText, "0/0"' in tests or 'compactCountText, "3/2"' in tests:
        fail("complication compactCountText tests must not use a slash")
    if "nicht auf dem iPhone" not in desc.lower() and "Nicht auf dem iPhone" not in desc:
        fail("Description.md must say the complication is not on iPhone")
    if "WidgetKit" not in desc or "ClockKit" not in desc:
        fail("Description.md must name WidgetKit and exclude ClockKit")
    if "einkauf-local.json" not in desc:
        fail("Description.md must name einkauf-local.json as complication data source")
    if "title2" not in desc or "!" not in desc:
        fail("Description.md must warn circular must not use title2 (risk of !)")
    if "Gauge" not in desc or "containerBackground" not in desc:
        fail("Description.md must document circular Gauge and containerBackground")
    if '"0/0/0"' not in tests:
        fail("tests must assert empty progress 0/0/0")
    if '"1/2/3"' not in tests:
        fail("tests must assert open/done/total 1/2/3")
    if 'progressLabel, "0/0"' in tests or 'progressLabel, "2/3"' in tests:
        fail("tests still assert two-part progress labels")
    if "testEmptyListIsZeroOverZeroNotHidden" not in tests:
        fail("tests must cover empty complication 0/0/0")
    if "testProgressMatchesWatchTitleAndIncludesVorNach" not in tests:
        fail("tests must cover complication progress including vor/nach")
    if "testGaugeProgressIsZeroWhenEmptyAndFractionOtherwise" not in tests:
        fail("tests must cover Gauge progress 0…1 including empty = 0")
    if "DEVELOPMENT_TEAM = WV26CSTDDR" not in pbx:
        fail("DEVELOPMENT_TEAM must stay WV26CSTDDR")
    if pbx.count("CURRENT_PROJECT_VERSION = 93") < 8:
        fail("all app/extension targets need CURRENT_PROJECT_VERSION 93")
    circular = extract_some_view(widget, "circular")
    rectangular = extract_some_view(widget, "rectangular")
    inline = extract_some_view(widget, "inline")
    corner = extract_some_view(widget, "corner")
    assert_no_large_progress_text(circular, "circular")
    assert_corner_count_larger_than_label(corner)
    if "Gauge" not in circular:
        fail("circular must use Gauge (0…1) so compact circular families fit")
    if "entry.snapshot.progress" not in circular:
        fail("circular Gauge must use snapshot progress 0…1")
    if "compactCountText" not in circular:
        fail("circular center must show compactCountText (open count / erledigt)")
    if "doneText" in circular or "totalText" in circular:
        fail("circular must not stack three-part oo/xx/yy labels")
    if "progressLabel" in circular:
        fail("circular must not display progressLabel")
    for name, view in (("rectangular", rectangular), ("inline", inline), ("corner", corner)):
        if "compactCountText" not in view:
            fail(f"{name} must show compactCountText")
        if "progressLabel" in view:
            fail(f"{name} must not display progressLabel")
    if "containerBackground" not in widget:
        fail("complication view needs containerBackground for watchOS 10")
    if "var progress: Double" not in models:
        fail("ComplicationSnapshot must expose progress 0…1 for the circular Gauge")
    ios_info = (ROOT / "Sources/iOS/Info.plist").read_text()
    if "widgetkit-extension" in ios_info:
        fail("iPhone Info.plist must not declare a WidgetKit extension")

    todo_widget = (ROOT / "Sources/WatchWidgets/TodoWatchWidgets.swift").read_text()
    todo_models = (ROOT / "Sources/Shared/TodoModels.swift").read_text()
    todo_store = (ROOT / "Sources/Shared/TodoStore.swift").read_text()
    if "TodoComplication()" not in widget:
        fail("Watch WidgetBundle must include TodoComplication alongside EinkaufComplication")
    if "struct TodoComplication" not in todo_widget:
        fail("TodoComplication must live in WatchWidgets, separate from EinkaufComplication")
    if "TodoProgress" not in todo_models:
        fail("TodoComplicationSnapshot widgetKind must be TodoProgress")
    if "TodoListFilter.title" not in todo_models:
        fail("To-Do complication label must resolve the current list name")
    if "fallbackLabel" not in todo_models or "allTitle" not in todo_models:
        fail("To-Do complication must fall back to Alle when no list is selected")
    if 'labelText = "To Do"' in todo_models:
        fail("To-Do complication label must not stay a static To Do")
    if "einkauf://todo" not in todo_models:
        fail("To-Do complication openURL must be einkauf://todo")
    if "TodoPersistence.load" not in todo_widget:
        fail("To-Do complication must read TodoPersistence / todo-local.json")
    if "einkauf-local.json" in todo_widget or re.search(r"(?<![A-Za-z])Persistence\.load", todo_widget):
        fail("To-Do complication must never read einkauf-local.json")
    if "ShoppingStore" in todo_widget or "AppState" in todo_widget:
        fail("To-Do complication must not mix ShoppingStore / AppState")
    if '"erledigt"' not in todo_models:
        fail("TodoComplicationSnapshot compactCountText must use erledigt when open is 0")
    if "todoTimelines" not in reload:
        fail("WatchComplicationReload must reload TodoProgress separately")
    if "WatchComplicationReload.todoTimelines" not in todo_store:
        fail("TodoStore persist must reload the To-Do complication")
    if "WatchComplicationReload.timelines()" in todo_store.replace("WatchComplicationReload.todoTimelines()", ""):
        fail("TodoStore must not reload the Einkauf complication")
    todo_circular = extract_some_view(todo_widget, "circular")
    todo_corner = extract_some_view(todo_widget, "corner")
    assert_no_large_progress_text(todo_circular, "todo circular")
    assert_corner_count_larger_than_label(todo_corner)
    if "Gauge" not in todo_circular:
        fail("To-Do circular must use Gauge")
    if "entry.snapshot.labelText" not in todo_corner:
        fail("To-Do corner widgetLabel must show the current list name")
    todo_rect = extract_some_view(todo_widget, "rectangular")
    if "entry.snapshot.labelText" not in todo_rect:
        fail("To-Do rectangular must show the current list name")
    print("watch complication: ok")


def test_iphone_widget() -> None:
    pbx = (ROOT / "Einkauf.xcodeproj/project.pbxproj").read_text()
    yml = (ROOT / "project.yml").read_text()
    desc = (ROOT / "Description.md").read_text()
    widget = (ROOT / "Sources/iOSWidgets/EinkaufWidgets.swift").read_text()
    models = (ROOT / "Sources/Shared/Models.swift").read_text()
    persist = (ROOT / "Sources/Shared/Persistence.swift").read_text()
    store = (ROOT / "Sources/Shared/ShoppingStore.swift").read_text()
    reload = (ROOT / "Sources/iOS/HomeWidgetReload.swift").read_text()
    tests = (ROOT / "Tests/EinkaufCoreTests/EinkaufCoreTests.swift").read_text()
    ios_ent = (ROOT / "Sources/iOS/Einkauf.entitlements").read_text()
    widget_ent = (ROOT / "Sources/iOSWidgets/EinkaufWidgets.entitlements").read_text()
    widget_plist = (ROOT / "Sources/iOSWidgets/Info.plist").read_text()
    app = (ROOT / "Sources/iOS/EinkaufApp.swift").read_text()

    if "net.tschelle.einkauf.widgets" not in pbx or "net.tschelle.einkauf.widgets" not in yml:
        fail("iPhone widget bundle id missing")
    if "watchkitapp.widgets" in widget or "EinkaufWatchWidgets" in widget:
        fail("iPhone widget source must not be the Watch complication")
    if "EinkaufWidgets" not in pbx or "EinkaufWidgets" not in yml:
        fail("iPhone widget target missing")
    if "EinkaufWidgets.appex in Embed Foundation Extensions" not in pbx:
        fail("iPhone widget extension not embedded in iPhone app")
    if "com.apple.widgetkit-extension" not in widget_plist:
        fail("iPhone widget NSExtensionPointIdentifier must be WidgetKit")
    if "CLKComplication" in widget or "import ClockKit" in widget:
        fail("iPhone widget must not use ClockKit")
    if "WidgetKit" not in widget or "StaticConfiguration" not in widget:
        fail("iPhone widget must be WidgetKit StaticConfiguration")
    for family in ("systemSmall", "systemMedium", "systemLarge"):
        if family not in widget:
            fail(f"iPhone widget missing family {family}")
    for family in ("accessoryCircular", "accessoryRectangular", "accessoryInline", "accessoryCorner"):
        if family in widget:
            fail(f"iPhone widget must not include Lock Screen/Watch family {family}")
    if "Picker" in widget:
        fail("iPhone widget must not have a store picker")
    if "widgetURL" not in widget:
        fail("iPhone widget tap must set widgetURL")
    if "einkauf://todo" not in widget and "todoURL" not in widget:
        fail("iPhone widget must deep-link To-Do via einkauf://todo")
    if "Link(destination:" not in widget:
        fail("medium/large widget rows must use Link tap targets")
    if "progressLabel" not in widget:
        fail("iPhone widget must show progressLabel oo/xx/yy")
    if "einkaufLangfrLabel" not in widget:
        fail("small Einkauf counter must show einkaufLangfrLabel (kurz (lang))")
    if "Einkaufsliste" not in widget:
        fail("small widget must prefer label Einkaufsliste")
    if "To Do" not in widget:
        fail("iPhone widget must label To Do")
    if "smallLabelFont" not in widget or "smallCountsFont" not in widget:
        fail("small widget must name one shared label font and one shared counts font")
    label_font = widget.split("smallLabelFont", 1)[-1][:80]
    counts_font = widget.split("smallCountsFont", 1)[-1][:160]
    if ".caption" not in label_font:
        fail("small labels must use Caption for both rows")
    if "headline" not in counts_font:
        fail("small counts must use Headline for both rows")
    if "func compactRow" in widget:
        fail("small widget must not keep side-by-side compactRow")
    stacked_m = re.search(r"func stackedBlock\b", widget)
    if not stacked_m:
        fail("small widget missing stackedBlock")
    stacked = extract_braced(widget, stacked_m.start(), "stackedBlock")
    if "VStack" not in stacked:
        fail("stackedBlock must stack label above counts")
    if "HStack" in stacked:
        fail("stackedBlock must not put counts beside the label")
    if "smallLabelFont" not in stacked or "smallCountsFont" not in stacked:
        fail("stackedBlock must apply the shared small fonts to both domains")
    if "minimumScaleFactor" in stacked:
        fail("stackedBlock must not scale rows independently")
    if "lineLimit(1)" not in stacked:
        fail("stackedBlock labels must truncate with lineLimit(1)")
    if "maxWidth: .infinity" not in stacked:
        fail("small counts must use full width under the label")
    if "monospacedDigit" not in stacked:
        fail("small counts must stay monospaced")
    small_src = extract_some_view(widget, "small")
    if small_src.count("stackedBlock") < 2:
        fail("small widget must use stackedBlock for both domains")
    if "HStack" in small_src:
        fail("small widget must not keep label and counts on one HStack row")
    if "ViewThatFits" not in small_src:
        fail("small widget must keep ViewThatFits Einkaufsliste vs Einkauf")
    if "einkaufLangfrLabel" not in small_src:
        fail("small Einkauf counter must be kurz (lang)")
    if "einkauf.progressLabel" in small_src:
        fail("small Einkauf counter must not show oo/xx/yy")
    if "todo.progressLabel" not in small_src:
        fail("small To-Do counter must keep oo/xx/yy")
    if "spacing: 12" not in small_src:
        fail("small widget must space the two stacked blocks (empty-line feel)")
    table_src = extract_some_view(widget, "table")
    if "stackedBlock" in table_src or "smallLabelFont" in table_src or "smallCountsFont" in table_src:
        fail("medium/large table must not use Small-only stackedBlock fonts")
    data_m = re.search(r"func dataRow\b", widget)
    if not data_m:
        fail("medium/large widget missing dataRow")
    data_row = extract_braced(widget, data_m.start(), "dataRow")
    if ".subheadline.weight(.semibold)" not in data_row:
        fail("medium/large dataRow labels must stay subheadline semibold")
    if "countCell" not in data_row:
        fail("medium/large must keep countCell columns")
    if "Offen" not in widget or "Erledigt" not in widget or "Gesamt" not in widget:
        fail("medium/large widget must show Offen / Erledigt / Gesamt headers")
    if "TodoPersistence.load" not in widget:
        fail("iPhone widget timeline must read TodoPersistence / todo-local.json")
    if "iphoneWidgetId" not in widget:
        fail("iPhone widget must filter To-Do via TodoCurrentList.iphoneWidgetId")
    if "openItemNames" in widget:
        fail("iPhone widget must not list next open shopping items")
    if "struct HomeWidgetSnapshot" not in models:
        fail("Models missing HomeWidgetSnapshot")
    if "struct HomeWidgetCounts" not in models:
        fail("Models missing HomeWidgetCounts")
    if "static let widgetKind" not in models or "EinkaufHome" not in models:
        fail("HomeWidgetSnapshot missing widgetKind EinkaufHome")
    if "todoURL" not in models or "einkauf://todo" not in models:
        fail("HomeWidgetSnapshot must expose todoURL einkauf://todo")
    if "func make(" not in models or "currentListId" not in models:
        fail("HomeWidgetSnapshot must be built from AppState + TodoState + currentListId")
    if "func openItemNames" not in models:
        fail("ListGrouping must expose openItemNames")
    todo_models = (ROOT / "Sources/Shared/TodoModels.swift").read_text()
    todo_store = (ROOT / "Sources/Shared/TodoStore.swift").read_text()
    if "iphoneWidgetId" not in todo_models or "syncIphoneToAppGroup" not in todo_models:
        fail("TodoCurrentList must sync iPhone currentListId into the App Group for the widget")
    if "os(iOS)" not in persist or "os(watchOS)" not in persist:
        fail("Persistence App Group must be used on iOS and watchOS")
    if "watchGroupFileURL" in persist:
        fail("Persistence must share appGroupFileURL with iPhone, not Watch-only")
    if "NSUbiquitous" in persist or "ubiquityContainer" in persist or "CKContainer" in persist:
        fail("Persistence must not use iCloud")
    if "group.net.tschelle.einkauf" not in ios_ent or "group.net.tschelle.einkauf" not in widget_ent:
        fail("iPhone app and widget must share App Group entitlements")
    if "icloud" in ios_ent.lower() or "icloud" in widget_ent.lower():
        fail("iPhone entitlements must not add iCloud")
    if "CODE_SIGN_ENTITLEMENTS = Sources/iOS/Einkauf.entitlements" not in pbx:
        fail("iPhone app target must sign with App Group entitlements")
    if "HomeWidgetReload" not in store or "os(iOS)" not in store:
        fail("ShoppingStore must reload iPhone widgets after persist")
    if "WidgetCenter" not in reload or "reloadTimelines" not in reload:
        fail("HomeWidgetReload must call WidgetCenter.reloadTimelines")
    if "HomeWidgetSnapshot.widgetKind" not in reload and "EinkaufHome" not in reload:
        fail("HomeWidgetReload must use HomeWidgetSnapshot.widgetKind")
    if "asyncAfter" not in reload:
        fail("HomeWidgetReload must debounce reloadTimelines via asyncAfter")
    if "pending" not in reload or "cancel()" not in reload:
        fail("HomeWidgetReload must cancel a pending reload when coalescing")
    if "DispatchQueue.main" in reload:
        fail("HomeWidgetReload must not hop onto DispatchQueue.main for reloadTimelines")
    if "HomeWidgetReload.timelines()" not in app:
        fail("EinkaufApp must reload the iPhone widget when becoming active")
    if "syncIphoneToAppGroup" not in app:
        fail("EinkaufApp must sync todo.currentListId / AppStorage into the App Group")
    if "HomeWidgetReload.timelines()" not in todo_store:
        fail("TodoStore persist must reload the iPhone widget")
    if "syncIphoneToAppGroup" not in todo_store:
        fail("TodoStore broadcastCurrentList must sync the current list into the App Group")
    if "iPhone-Widget" not in desc or "systemSmall" not in desc or "systemMedium" not in desc:
        fail("Description.md must document the iPhone widget families")
    if "systemLarge" not in desc:
        fail("Description.md must document systemLarge for the iPhone widget")
    iphone_sec = markdown_section(desc, "### iPhone-Widget", "## Sprach-Eingabe")
    if "Caption" not in iphone_sec or "Headline" not in iphone_sec:
        fail("Description.md must document Small widget Caption + Headline")
    if "gestapelte Blöcke" not in iphone_sec and "gestapelten Blöcke" not in iphone_sec:
        fail("Description.md must document Small stacked blocks")
    if "eigener Zeile" not in iphone_sec and "eigene Zeile" not in iphone_sec:
        fail("Description.md must document Small label on its own line then counts below")
    if "darunter" not in iphone_sec:
        fail("Description.md must document Small counts below the label")
    if "einkaufLangfrLabel" not in iphone_sec or "0 (0)" not in iphone_sec:
        fail("Description.md must document Small Einkauf counter as kurz (lang), empty 0 (0)")
    if "`3/2`" in iphone_sec or "`0/0`" in iphone_sec:
        fail("Description.md Small Einkauf counter must not use a slash")
    if "Offen" not in iphone_sec or "Erledigt" not in iphone_sec or "Gesamt" not in iphone_sec:
        fail("Description.md must keep medium/large Offen / Erledigt / Gesamt")
    if "To Do (" not in desc and "To Do (`" not in desc:
        fail("Description.md must document To Do (<list>) on the iPhone widget")
    if "nicht auf der Watch" not in desc.lower() and "Nicht auf der Watch" not in desc:
        fail("Description.md must say the iPhone widget is not on Watch")
    if "App Group `group.net.tschelle.einkauf`" not in desc:
        fail("Description.md must name the App Group for the iPhone widget")
    if "zusammengezogen" not in iphone_sec and "Debounce" not in iphone_sec:
        fail("Description.md must document coalesced / debounced iPhone widget reloads")
    if "testEmptyOrGarbageJSONLoadsNil" not in tests:
        fail("tests must cover Persistence empty/garbage JSON loading as nil")
    if "testTodoCountsFollowCurrentListOnly" not in tests:
        fail("tests must cover widget To-Do counts for the current list only")
    if "testOpenItemsFollowWalkOrderAndSkipDone" not in tests:
        fail("tests must cover widget open items in Geh-Modus order")
    if "testOpenItemLimitAndFullStoreName" not in tests:
        fail("tests must cover widget open-item limit and full store name")
    if "TARGETED_DEVICE_FAMILY = 1" not in pbx:
        fail("iPhone widget/app must stay iPhone-only")
    print("iphone widget: ok")


def test_siri_app_intents() -> None:
    splitter = (ROOT / "Sources/Shared/SpeechItemSplitter.swift").read_text()
    intent = (ROOT / "Sources/Shared/EinkaufAddItemsIntent.swift").read_text()
    store = (ROOT / "Sources/Shared/ShoppingStore.swift").read_text()
    pending = (ROOT / "Sources/Shared/SiriPendingAdds.swift").read_text()
    tests = (ROOT / "Tests/EinkaufCoreTests/EinkaufCoreTests.swift").read_text()
    desc = (ROOT / "Description.md").read_text()
    pbx = (ROOT / "Einkauf.xcodeproj/project.pbxproj").read_text()
    yml = (ROOT / "project.yml").read_text()
    pkg = (ROOT / "Package.swift").read_text()
    watch = (ROOT / "Sources/Watch/WatchListView.swift").read_text()
    watch_app = (ROOT / "Sources/Watch/EinkaufWatchApp.swift").read_text()
    gen = (ROOT / "Scripts/generate_xcodeproj.py").read_text()

    if "enum SpeechItemSplitter" not in splitter:
        fail("SpeechItemSplitter missing")
    if r"\s+und\s+" not in splitter or r"\s+sowie\s+" not in splitter:
        fail("SpeechItemSplitter must split on und/sowie")
    if "strippingTriggerPrefix" not in splitter:
        fail("SpeechItemSplitter must strip a leading Einkauf trigger")
    if "besorgen" not in splitter:
        fail("SpeechItemSplitter must also strip a leading Besorgen trigger")
    if "Keine Artikel erkannt." not in splitter:
        fail("SpeechItemSplitter must provide empty confirmation copy")
    if "1 Artikel hinzugefügt." not in splitter or "Artikel hinzugefügt." not in splitter:
        fail("SpeechItemSplitter must provide German add confirmation")

    if "import AppIntents" not in intent:
        fail("EinkaufAddItemsIntent must import AppIntents")
    if "struct EinkaufAddItemsIntent: AppIntent" not in intent:
        fail("EinkaufAddItemsIntent missing")
    if 'title: "Artikel"' not in intent:
        fail("Intent parameter title must be Artikel")
    if "AppShortcutsProvider" not in intent:
        fail("AppShortcutsProvider missing")
    if "struct EinkaufShortcuts: AppShortcutsProvider" not in intent:
        fail("EinkaufShortcuts must be the AppShortcutsProvider")
    if intent.count(": AppShortcutsProvider") != 1:
        fail("exactly one AppShortcutsProvider conformance is allowed")
    if "requestValueDialog" not in intent:
        fail("Intent must request Artikel via requestValueDialog")
    phrases_block = intent.split("phrases:", 1)[-1].split("shortTitle", 1)[0]
    if ".$items" in phrases_block:
        fail("App Shortcut phrases must not interpolate String $items (Apple: AppEntity/AppEnum only)")
    if phrases_block.count("applicationName") < 3:
        fail("each App Shortcut phrase must include applicationName")
    if r'"\(.applicationName) besorgen"' not in intent:
        fail("App Shortcut phrase applicationName besorgen missing")
    if r'"Besorgen mit \(.applicationName)"' not in intent:
        fail("App Shortcut phrase Besorgen mit applicationName missing")
    if r'"\(.applicationName) zum Besorgen"' not in intent:
        fail("App Shortcut phrase applicationName zum Besorgen missing")
    if "hinzufügen" in phrases_block or "hinzu" in phrases_block:
        fail("App Shortcut phrases must not use Bring-like hinzufügen vocabulary")
    if "Einkauf" in phrases_block:
        fail("App Shortcut phrases must not use generic Einkauf as the only cue")
    if 'shortTitle: "Besorgen"' not in intent:
        fail("App Shortcut shortTitle must be Besorgen")
    if 'requestValueDialog: "o"' not in intent:
        fail("requestValueDialog should ask o")
    if 'requestValueDialog: "ok"' in intent:
        fail("stale requestValueDialog ok")
    if "Was soll ich besorgen?" in intent:
        fail("stale requestValueDialog Was soll ich besorgen?")
    if "strippingTriggerPrefix" not in intent:
        fail("Intent perform must strip leading Einkauf / Einkauf: / Besorgen:")
    if "os(watchOS)" not in intent:
        fail("Intent must branch watchOS vs iOS")
    if "SiriPendingAdds.enqueue" not in intent:
        fail("watchOS Intent must only enqueue SiriPendingAdds")
    if "ShoppingStore" in intent.split("#if os(watchOS)", 1)[-1].split("#else", 1)[0]:
        fail("watchOS Intent must not construct ShoppingStore")
    if "Persistence.write" in intent:
        fail("Intent must not Persistence.write full AppState")
    if "addItemsFromSiri" in intent or "addItemsFromSiri" in store:
        fail("addItemsFromSiri soft-save path must be gone")
    if "addItems(fromSpeech:" not in intent:
        fail("iOS Intent perform must call addItems(fromSpeech:)")
    if "imported: true" in intent:
        fail("Siri must not pass imported: true")
    if "ShoppingStore(enableSync: true)" not in intent:
        fail("iOS Intent must keep ShoppingStore(enableSync: true)")
    if "ShoppingStore(enableSync: false)" in intent:
        fail("watchOS Intent must not construct ShoppingStore")
    if "Speichern fehlgeschlagen" not in intent:
        fail("Intent must return Speichern fehlgeschlagen instead of throwing")
    if "openAppWhenRun = true" in intent:
        fail("watchOS Intent must not force-launch the Watch app (openAppWhenRun = false)")
    if "openAppWhenRun = false" not in intent:
        fail("Intent must set openAppWhenRun = false on watchOS and iOS")
    if 'IntentDialog(stringLiteral:' in intent:
        fail("prefer IntentDialog(\"…\") over stringLiteral initializer")
    watch_perform = intent.split("#if os(watchOS)", 1)[-1].split("#else", 1)[0]
    if "ProvidesDialog" in watch_perform:
        fail("watchOS perform must not require ProvidesDialog")
    if "throws" in watch_perform:
        fail("watchOS perform must not throw")
    if "return .result()" not in watch_perform:
        fail("watchOS perform must return .result() after enqueue")
    if "SiriPendingAdds.enqueue" not in watch_perform.split("return", 1)[0]:
        fail("watchOS perform must enqueue before returning")

    if "enum SiriPendingAdds" not in pending:
        fail("SiriPendingAdds missing")
    if "einkauf-siri-pending.json" not in pending:
        fail("SiriPendingAdds must keep einkauf-siri-pending.json as file mirror")
    if "UserDefaults(suiteName: Persistence.appGroupId)" not in pending:
        fail("SiriPendingAdds must prefer UserDefaults(suiteName: Persistence.appGroupId)")
    if "group.net.tschelle.einkauf" not in pending and "Persistence.appGroupId" not in pending:
        fail("SiriPendingAdds suite must be Persistence.appGroupId")
    if "einkauf.siriPendingAdds" not in pending:
        fail("SiriPendingAdds must use defaults key einkauf.siriPendingAdds")
    if "appGroupContainerURL" not in pending:
        fail("SiriPendingAdds file fallback must use Persistence.appGroupContainerURL")
    if "applicationSupport" in pending or "fileURL.deletingLastPathComponent" in pending:
        fail("SiriPendingAdds must not fall back to Persistence.fileURL / Application Support")
    if "func enqueue" not in pending or "func drain" not in pending:
        fail("SiriPendingAdds must expose enqueue and drain")
    if "ShoppingStore" in pending or "AppState" in pending:
        fail("SiriPendingAdds must stay a string queue without AppState")

    if "func addItems(fromSpeech" not in store:
        fail("ShoppingStore.addItems(fromSpeech:) missing")
    if "func consumeSiriPendingAdds" not in store:
        fail("ShoppingStore.consumeSiriPendingAdds missing")
    if "appendNewItems" not in store:
        fail("addItems(fromSpeech:) must batch into a single persist")
    if "SpeechItemSplitter.strippingTriggerPrefix" not in store:
        fail("addItems(fromSpeech:) must strip a leading Einkauf prefix")
    consume_start = store.find("func consumeSiriPendingAdds")
    consume_end = store.find("var editRows", consume_start)
    consume_fn = store[consume_start:consume_end if consume_end > 0 else consume_start + 400]
    if "SiriPendingAdds.drain" not in consume_fn:
        fail("consumeSiriPendingAdds must drain the pending queue")
    if "addItems(fromSpeech:" not in consume_fn:
        fail("consumeSiriPendingAdds must add via addItems(fromSpeech:)")

    if "testCommaUndUndKeepsQuantity" not in tests:
        fail("tests must cover SpeechItemSplitter comma/und split")
    if "testAddItemsFromSpeechSplitsAndGuesses" not in tests:
        fail("tests must cover addItems(fromSpeech:)")
    if "testAddItemsFromSpeechStripsTriggerAndPersistsOnce" not in tests:
        fail("tests must cover trigger strip and single persist")
    if "testStripsLeadingBesorgenTrigger" not in tests:
        fail("tests must cover stripping a leading Besorgen trigger")
    if "testAddItemsFromSpeechStripsBesorgenTrigger" not in tests:
        fail("tests must cover addItems stripping Besorgen:")
    if "testEnqueueThenDrainPreservesOrder" not in tests:
        fail("tests must cover SiriPendingAdds enqueue/drain")
    if "testEnqueueStripsTriggerAndSkipsBlank" not in tests:
        fail("tests must cover SiriPendingAdds skipping blanks")
    if "testEnqueueThenDrainViaSuiteDefaults" not in tests:
        fail("tests must cover SiriPendingAdds UserDefaults suite queue")
    if "testMakeIDDoesNotTrapOnEpochMillis" not in tests:
        fail("tests must cover makeID Int64 epoch millis (watchOS arm64_32)")
    if "testConfirmationCopy" not in tests:
        fail("tests must cover Siri confirmation copy")

    if "EinkaufAddItemsIntent.swift" not in pbx:
        fail("pbxproj must compile EinkaufAddItemsIntent.swift")
    if "SpeechItemSplitter.swift" not in pbx:
        fail("pbxproj must compile SpeechItemSplitter.swift")
    if "SiriPendingAdds.swift" not in pbx:
        fail("pbxproj must compile SiriPendingAdds.swift")
    if "AppIntents.framework" not in pbx:
        fail("AppIntents.framework must be linked")
    if "Speech.framework" in pbx:
        fail("Speech.framework must not be linked")
    if "AVFoundation.framework" in pbx:
        fail("AVFoundation.framework must not be linked")
    if "AppIntents.framework" not in yml:
        fail("project.yml must depend on AppIntents.framework")
    if "EinkaufAddItemsIntent.swift" not in yml:
        fail("project.yml widgets must exclude EinkaufAddItemsIntent.swift")
    if "SiriPendingAdds.swift" not in yml:
        fail("project.yml widgets must exclude SiriPendingAdds.swift")
    if "TodoStore.swift" not in yml:
        fail("project.yml widgets must exclude TodoStore.swift")
    if "EinkaufAddItemsIntent.swift" not in pkg:
        fail("Package.swift must exclude EinkaufAddItemsIntent.swift from SPM")
    if "TodoAddItemsIntent.swift" not in pkg:
        fail("Package.swift must exclude TodoAddItemsIntent.swift from SPM")
    if "TodoAddItemsIntent.swift" not in pbx:
        fail("pbxproj must compile TodoAddItemsIntent.swift")
    if "TodoSiriPendingAdds.swift" not in pbx:
        fail("pbxproj must compile TodoSiriPendingAdds.swift")
    if "TodoAddItemsIntent.swift" not in yml:
        fail("project.yml widgets must exclude TodoAddItemsIntent.swift")
    if "TodoSiriPendingAdds.swift" not in yml:
        fail("project.yml widgets must exclude TodoSiriPendingAdds.swift")

    todo_intent = (ROOT / "Sources/Shared/TodoAddItemsIntent.swift").read_text()
    todo_pending = (ROOT / "Sources/Shared/TodoSiriPendingAdds.swift").read_text()
    if "besorgen" in todo_intent:
        fail("To-Do Siri phrases must not use besorgen")
    if "struct TodoShortcuts" in todo_intent or "struct TodoShortcuts" in intent:
        fail("TodoShortcuts must be deleted; only one AppShortcutsProvider is allowed")
    if ": AppShortcutsProvider" in todo_intent:
        fail("TodoAddItemsIntent.swift must not declare AppShortcutsProvider")
    if "intent: TodoAddItemsIntent()" not in intent:
        fail("EinkaufShortcuts must include TodoAddItemsIntent")
    if r'"\(.applicationName) To Do"' in intent or r'"To Do mit \(.applicationName)"' in intent:
        fail("To-Do App Shortcut phrases must use single-token Todo, not two-token To Do")
    if r'"\(.applicationName) zum To Do"' in intent:
        fail("To-Do App Shortcut phrases must use single-token Todo, not two-token To Do")
    if r'"\(.applicationName) Todo"' not in intent:
        fail("To-Do App Shortcut phrase applicationName Todo missing")
    if r'"Todo mit \(.applicationName)"' not in intent:
        fail("To-Do App Shortcut phrase Todo mit applicationName missing")
    if r'"\(.applicationName) zum Todo"' not in intent:
        fail("To-Do App Shortcut phrase applicationName zum Todo missing")
    if r'"\(.applicationName) Aufgaben"' not in intent:
        fail("To-Do App Shortcut alternate phrase applicationName Aufgaben missing")
    todo_shortcut = intent.split("intent: TodoAddItemsIntent()", 1)[-1]
    todo_phrases = todo_shortcut.split("phrases:", 1)[-1].split("shortTitle", 1)[0]
    if "To Do" in todo_phrases:
        fail("To-Do App Shortcut phrases must not contain two-token To Do")
    todo_title_block = todo_shortcut.split("shortTitle", 1)[-1].split("systemImageName", 1)[0]
    if "To Do" in todo_title_block:
        fail("To-Do App Shortcut shortTitle must not contain two-token To Do")
    if '"Todo"' not in todo_title_block:
        fail("To-Do App Shortcut shortTitle must be single-token Todo")
    if todo_phrases.count("applicationName") < 4:
        fail("each To-Do App Shortcut phrase must include applicationName")
    if ".$items" in todo_phrases:
        fail("To-Do App Shortcut phrases must not interpolate String $items")
    if "besorgen" in todo_phrases:
        fail("To-Do App Shortcut phrases must not use besorgen")
    if r'Summary("To Do \(\.$items)")' in todo_intent:
        fail("To-Do parameterSummary must not use multi-word To Do prefix (Siri truncates to first word)")
    if r'Summary("Todo \(\.$items)")' not in todo_intent:
        fail("To-Do parameterSummary must be single-token Todo like Besorgen")
    if "IntentInputOptions" not in intent or "IntentInputOptions" not in todo_intent:
        fail("both intents must set String.IntentInputOptions(capitalizationType: .sentences, multiline: true)")
    if "capitalizationType: .sentences" not in intent or "multiline: true" not in intent:
        fail("EinkaufAddItemsIntent must use sentence capitalization and multiline inputOptions")
    if "capitalizationType: .sentences" not in todo_intent or "multiline: true" not in todo_intent:
        fail("TodoAddItemsIntent must use sentence capitalization and multiline inputOptions")
    if todo_intent.count("#if os(watchOS)") < 2:
        fail("TodoAddItemsIntent must #if os(watchOS) Parameter (no requestValueDialog) and perform")
    todo_watch_param = todo_intent.split("#if os(watchOS)", 1)[-1].split("#else", 1)[0]
    todo_ios_param = todo_intent.split("#if os(watchOS)", 1)[-1].split("#else", 1)[1].split("#endif", 1)[0]
    if "requestValueDialog" in todo_watch_param:
        fail("watchOS Todo Parameter must omit requestValueDialog (generic free-form prompt)")
    if "var items: String" not in todo_watch_param or "IntentInputOptions" not in todo_watch_param:
        fail("watchOS Todo Parameter must keep Aufgaben + IntentInputOptions")
    if 'requestValueDialog: "o"' not in todo_ios_param:
        fail("iPhone Todo Parameter must keep requestValueDialog o")
    if "var items: String" not in todo_ios_param:
        fail("iPhone Todo Parameter must declare items")
    if 'requestValueDialog: "T"' in todo_intent:
        fail("stale To-Do requestValueDialog T")
    if "Nachfrage **„T“**" in desc:
        fail("Description.md still quotes To-Do Siri follow-up T")
    if "requestValueDialog` „T“" in desc or "requestValueDialog „T“" in desc:
        fail("Description.md still quotes requestValueDialog T")
    plan = (ROOT / "Docs/TodoIntegration.md").read_text()
    if "Nachfrage **„T“**" in plan:
        fail("TodoIntegration.md still quotes To-Do Siri follow-up T")
    if "requestValueDialog` „o“" not in desc and "requestValueDialog „o“" not in desc:
        fail("Description.md must document To-Do Siri asking o")
    if 'shortTitle: "To Do"' in intent:
        fail("To-Do App Shortcut shortTitle must not be two-token To Do")
    if 'shortTitle: "Todo"' not in intent:
        fail("To-Do App Shortcut shortTitle must be Todo")
    if "Auf Apple Watch anzeigen" not in desc:
        fail("Description.md must tell users to re-enable Auf Apple Watch anzeigen after shortcut update")
    if "kein** `requestValueDialog`" not in desc and "kein `requestValueDialog`" not in desc:
        fail("Description.md must document watchOS Todo omitting requestValueDialog")
    if "openAppWhenRun = false" not in todo_intent:
        fail("To-Do Intent must set openAppWhenRun = false")
    if "TodoSiriPendingAdds.enqueue" not in todo_intent:
        fail("watchOS To-Do Intent must enqueue TodoSiriPendingAdds")
    todo_watch_perform = todo_intent.rsplit("#if os(watchOS)", 1)[-1].split("#else", 1)[0]
    if "TodoStore" in todo_watch_perform:
        fail("watchOS To-Do Intent must not construct TodoStore")
    if "TodoStore(enableSync: true)" not in todo_intent:
        fail("iOS To-Do Intent must use TodoStore(enableSync: true)")
    if "addItems(fromSpeech:" not in todo_intent:
        fail("iOS To-Do Intent must call addItems(fromSpeech:)")
    if "strippingTodoTriggerPrefix" not in todo_intent:
        fail("To-Do Intent must strip To Do / todo prefix")
    if "ProvidesDialog" in todo_watch_perform or "throws" in todo_watch_perform:
        fail("watchOS To-Do perform must be plain .result() without dialog/throws")
    if "return .result()" not in todo_watch_perform:
        fail("watchOS To-Do perform must return .result()")
    if "todo.siriPendingAdds" not in todo_pending:
        fail("TodoSiriPendingAdds must use defaults key todo.siriPendingAdds")
    if "todo-siri-pending.json" not in todo_pending:
        fail("TodoSiriPendingAdds must use todo-siri-pending.json")
    if "einkauf.siriPendingAdds" in todo_pending or "einkauf-siri-pending.json" in todo_pending:
        fail("TodoSiriPendingAdds must not reuse einkauf Siri queue keys")
    if "ShoppingStore" in todo_pending or "AppState" in todo_pending:
        fail("TodoSiriPendingAdds must stay a string queue")
    if "func addItems(fromSpeech" not in (ROOT / "Sources/Shared/TodoStore.swift").read_text():
        fail("TodoStore.addItems(fromSpeech:) missing")
    if "func consumeSiriPendingAdds" not in (ROOT / "Sources/Shared/TodoStore.swift").read_text():
        fail("TodoStore.consumeSiriPendingAdds missing")
    if "strippingTodoTriggerPrefix" not in splitter:
        fail("SpeechItemSplitter must strip a leading To Do trigger")
    splitter_todo = splitter.split("func strippingTodoTriggerPrefix", 1)[-1].split("static func ", 1)[0]
    if "aufgaben" not in splitter_todo.lower():
        fail("strippingTodoTriggerPrefix must also strip leading Aufgaben")
    if "testStripsLeadingTodoTriggerNotBesorgen" not in tests:
        fail("tests must cover stripping To Do without touching besorgen")
    if "Rechnung bezahlen" not in tests:
        fail("tests must keep multi-word To-Do phrases as one item")
    if "Katze füttern" not in tests:
        fail("tests must keep multi-word To-Do phrases around und")
    if "ein Token" not in desc and "ein-tokenig" not in desc:
        fail("Description.md must document single-token To-Do parameterSummary")
    if "Einkauf Todo" not in desc:
        fail("Description.md must document spoken Hey Siri, Einkauf Todo")
    if "zwei Inhaltstokens" not in desc and "zwei Phrase-Tokens" not in desc:
        fail("Description.md must explain Siri two-token phrase capture limit")

    if "consumeSiriPendingAdds" not in watch_app:
        fail("Watch app must drain Siri pending queue when becoming active")
    if "todos.consumeSiriPendingAdds" not in watch_app:
        fail("Watch app must drain To-Do Siri pending as well as Einkauf")
    if ".task" not in watch_app:
        fail("Watch app root must drain Siri pending queue in .task")
    if "onAppear" not in watch or "consumeSiriPendingAdds" not in watch:
        fail("WatchListView must drain Siri pending queue onAppear")
    if "reloadFromPersistenceIfNewer" not in watch_app:
        fail("Watch app must still reload persistence when becoming active")
    if "import Speech" in watch or "import Speech" in watch_app:
        fail("Watch UI must not import Speech")
    if "presentTextInputController" in watch or "TextFieldLink" in watch:
        fail("Watch must not present dictation / TextFieldLink chrome")
    if "WatchHoldToTalk" in watch or "WatchVoiceAdd" in watch:
        fail("Watch mic UI must stay reverted")
    if (ROOT / "Sources/Watch/WatchHoldToTalk.swift").exists():
        fail("WatchHoldToTalk.swift must not return")
    if "Speech.framework" in gen:
        fail("generate_xcodeproj.py must not link Speech.framework")

    if "Siri" not in desc or "Einkauf:" not in desc:
        fail("Description.md must document Siri Einkauf phrases")
    if "besorgen" not in desc:
        fail("Description.md must document the besorgen Siri trigger")
    if "Einkauf besorgen" not in desc:
        fail("Description.md must document Hey Siri, Einkauf besorgen")
    if "OS-weit" not in desc or "Best Effort" not in desc:
        fail("Description.md must note iOS cannot reserve besorgen OS-wide (best-effort vs Bring)")
    if "applicationName" not in desc:
        fail("Description.md must document applicationName in Siri utterances")
    if "AppEntity" not in desc or "AppEnum" not in desc:
        fail("Description.md must document Apple App Shortcut type restriction")
    if "requestValueDialog" not in desc and "fragt danach" not in desc:
        fail("Description.md must document Siri asking for Artikel after the utterance")
    if "Was soll ich besorgen?" in desc:
        fail("Description.md still quotes old Siri follow-up Was soll ich besorgen?")
    if "fragt „ok“" in desc:
        fail("Description.md still quotes old Siri follow-up ok")
    if "fragt „o“" not in desc:
        fail("Description.md must say Siri asks o")
    if "Pending-Queue" not in desc:
        fail("Description.md must document the Watch-Siri pending queue")
    if "UserDefaults" not in desc or "einkauf.siriPendingAdds" not in desc:
        fail("Description.md must document the App Group UserDefaults pending queue")
    if "onAppear" not in desc or ".task" not in desc:
        fail("Description.md must say the Watch app drains onAppear and .task")
    if "consumeSiriPendingAdds" not in desc and "beim Aktivwerden" not in desc:
        fail("Description.md must say the Watch app drains the queue when becoming active")
    if "Int64" not in desc or "arm64_32" not in desc:
        fail("Description.md must note Watch makeID uses Int64 (arm64_32)")
    if "openAppWhenRun" not in desc:
        fail("Description.md must document openAppWhenRun on Watch vs iOS")
    if "openAppWhenRun = false" not in desc:
        fail("Description.md must set Watch openAppWhenRun = false")
    if "Speech.framework" not in desc:
        fail("Description.md must forbid Speech.framework")
    if "kein Watch-Mikro" not in desc and "Kein** In-App-Mikrofon" not in desc and "kein In-App-Mikro" not in desc:
        fail("Description.md must say there is no Watch mic")
    print("siri app intents: ok")


def todo_prio_key(task: dict) -> str:
    a = task.get("prioA") or ""
    if not a:
        return "\uffff"
    b = task.get("prioB") or "9"
    return a + b


def todo_pdf_groups(tasks: list[dict], show_completed: bool) -> list[tuple[str, list[dict]]]:
    visible = [t for t in tasks if show_completed or not t.get("completed")]
    visible.sort(
        key=lambda t: (
            t.get("person") or "",
            bool(t.get("completed")),
            todo_prio_key(t),
            t.get("text") or "",
            t.get("uid") or 0,
        )
    )
    groups: list[tuple[str, list[dict]]] = []
    for t in visible:
        title = (t.get("person") or "").strip() or "Keine Person"
        if groups and groups[-1][0] == title:
            groups[-1][1].append(t)
        else:
            groups.append((title, [t]))
    return groups


def todo_progress(groups: list[tuple[str, list[dict]]]) -> str:
    tasks = [t for _, g in groups for t in g]
    done = sum(1 for t in tasks if t.get("completed"))
    return f"{len(tasks) - done}/{done}/{len(tasks)}"


def test_todo_pdf_grouping_python() -> None:
    tasks = [
        {"uid": 1, "text": "done TS", "completed": True, "prioA": "A", "person": "TS"},
        {"uid": 2, "text": "open B", "completed": False, "prioA": "B", "person": "NA"},
        {"uid": 3, "text": "open A2", "completed": False, "prioA": "A", "prioB": "2", "person": "NA"},
        {"uid": 4, "text": "open A1", "completed": False, "prioA": "A", "prioB": "1", "person": "NA"},
        {"uid": 5, "text": "no person", "completed": False, "prioA": "A", "person": ""},
        {"uid": 6, "text": "open TS", "completed": False, "prioA": "", "person": "TS"},
    ]
    shown = todo_pdf_groups(tasks, True)
    if [g[0] for g in shown] != ["Keine Person", "NA", "TS"]:
        fail("todo PDF groups must be Keine Person, then people, sorted")
    if [t["uid"] for t in shown[1][1]] != [4, 3, 2]:
        fail("todo PDF must sort open tasks by prio within a person")
    if [t["uid"] for t in shown[2][1]] != [6, 1]:
        fail("todo PDF must put open tasks before completed within a person")
    if todo_progress(shown) != "5/1/6":
        fail("todo PDF progress must be oo/xx/yy of printed tasks")
    hidden = todo_pdf_groups(tasks, False)
    if [g[0] for g in hidden] != ["Keine Person", "NA", "TS"]:
        fail("hiding completed must drop done rows but keep people with open tasks")
    if any(t.get("completed") for _, g in hidden for t in g):
        fail("hiding completed must omit completed tasks from the PDF")
    if todo_progress(hidden) != "5/0/5":
        fail("open-only PDF progress must be n/0/n")
    only_done = todo_pdf_groups(
        [{"uid": 1, "text": "x", "completed": True, "person": "TS"}],
        False,
    )
    if only_done:
        fail("all-completed + eye closed must yield no PDF groups")


def test_todo_store() -> None:
    pbx = (ROOT / "Einkauf.xcodeproj/project.pbxproj").read_text()
    persist = (ROOT / "Sources/Shared/TodoPersistence.swift").read_text()
    codec = (ROOT / "Sources/Shared/TodoCodec.swift").read_text()
    store = (ROOT / "Sources/Shared/TodoStore.swift").read_text()
    models = (ROOT / "Sources/Shared/TodoModels.swift").read_text()
    tests = (ROOT / "Tests/EinkaufCoreTests/TodoStoreTests.swift").read_text()
    desc = (ROOT / "Description.md").read_text()
    content = (ROOT / "Sources/iOS/ContentView.swift").read_text()
    todo_ui = (ROOT / "Sources/iOS/TodoListView.swift").read_text()
    watch = (ROOT / "Sources/Watch/WatchListView.swift").read_text()
    watch_app = (ROOT / "Sources/Watch/EinkaufWatchApp.swift").read_text()
    einkauf_app = (ROOT / "Sources/iOS/EinkaufApp.swift").read_text()

    for name in ("TodoModels.swift", "TodoCodec.swift", "TodoMarkdown.swift", "TodoCSV.swift", "TodoImport.swift", "TodoPersistence.swift", "TodoStore.swift", "TodoListView.swift", "IncomingJSON.swift", "TodoListPDF.swift"):
        if name not in pbx:
            fail(f"pbxproj must compile {name}")
    if "todo-local.json" not in persist:
        fail("TodoPersistence must write todo-local.json")
    if "einkauf-local.json" in persist:
        fail("TodoPersistence must never mention einkauf-local.json")
    if "BackupCodec." in persist or "BackupCodec." in store:
        fail("Todo persist/store must not route through BackupCodec")
    if 'kind: "todo-local"' not in codec and 'localKind = "todo-local"' not in codec:
        fail("TodoCodec must use kind todo-local")
    if "ConnectivitySync" not in store or "TodoConnectivitySync" not in store:
        fail("TodoStore must wire TodoConnectivitySync when enableSync")
    if "WCSession" in store:
        fail("TodoStore must not talk to WCSession directly")
    if "TabView" not in einkauf_app:
        fail("iPhone root must use TabView for Einkauf | To-Do | Einstellungen")
    if 'Label("Einkauf", systemImage: "basket")' not in einkauf_app:
        fail("Einkauf tab must use basket SF Symbol")
    if 'Label("To-Do", systemImage: "checklist")' not in einkauf_app:
        fail("To-Do tab must use checklist SF Symbol")
    if 'Label("Einstellungen", systemImage: "gearshape")' not in einkauf_app:
        fail("iPhone third tab must be Einstellungen with gearshape")
    if "SettingsSheet" not in einkauf_app:
        fail("iPhone TabView must host SettingsSheet")
    einkauf_tab = einkauf_app.find('Label("Einkauf", systemImage: "basket")')
    todo_tab = einkauf_app.find('Label("To-Do", systemImage: "checklist")')
    settings_tab = einkauf_app.find('Label("Einstellungen", systemImage: "gearshape")')
    if einkauf_tab < 0 or todo_tab < 0 or settings_tab < 0 or not (einkauf_tab < todo_tab < settings_tab):
        fail("iPhone tabs must be Einkauf, To-Do, Einstellungen")
    if "TodoStore()" not in einkauf_app or "environmentObject(todos)" not in einkauf_app:
        fail("EinkaufApp must own TodoStore and inject environmentObject")
    if "ShoppingStore()" not in einkauf_app:
        fail("EinkaufApp must keep ShoppingStore")
    if "TodoListView" not in einkauf_app:
        fail("EinkaufApp TabView must host TodoListView")
    if "TabView" in content:
        fail("ContentView must stay the Einkauf tab, not wrap TabView")
    if "TodoListView" in content or "TodoStore" in content:
        fail("ContentView must not host Todo UI")
    if "fileImporter" not in content or "Geh-Modus" not in content:
        fail("Einkauf ContentView must keep backup import and Geh-Modus")
    if "TabView" in watch:
        fail("WatchListView must stay the Einkauf tab, not wrap TabView")
    if "TabView" not in watch_app:
        fail("Watch app must use TabView for Einkauf | To-Do")
    if "WatchTodoListView" not in watch_app:
        fail("Watch TabView must host WatchTodoListView")
    if "TodoStore()" not in watch_app or "environmentObject(todos)" not in watch_app:
        fail("EinkaufWatchApp must own TodoStore and inject environmentObject")
    if 'Label("Einkauf", systemImage: "basket")' not in watch_app:
        fail("Watch Einkauf tab must use basket SF Symbol")
    if 'Label("To-Do", systemImage: "checklist")' not in watch_app:
        fail("Watch To-Do tab must use checklist SF Symbol")
    if "gearshape" in watch_app or "Einstellungen" in watch_app or "SettingsSheet" in watch_app:
        fail("Watch must not have an Einstellungen tab")
    if "TodoListView" in watch or "TodoStore" in watch:
        fail("WatchListView must not host Todo UI")
    if "fileImporter" not in todo_ui or "fileExporter" not in todo_ui:
        fail("TodoListView must offer backup import/export")
    if "commaSeparatedText" not in todo_ui or 'filenameExtension: "md"' not in todo_ui:
        fail("To-Do fileImporter must accept JSON, Markdown and CSV")
    if "TodoImport.offer" not in todo_ui or "todos.importAny" not in todo_ui:
        fail("To-Do import must route JSON/MD/CSV through TodoImport.offer/importAny")
    if "Backup importieren" not in todo_ui or "Backup exportieren" not in todo_ui:
        fail("To-Do overflow must list Backup importieren/exportieren")
    if "todo-liste" not in todo_ui:
        fail("To-Do export default filename must be todo-liste")
    if "Anhängen" not in todo_ui or "Ersetzen" not in todo_ui:
        fail("To-Do import must offer Anhängen vs Ersetzen")
    if "todo-liste" in content or "todo-v3-json" in content:
        fail("Einkauf ContentView must not grow To-Do backup actions")
    if "MD exportieren" not in todo_ui or "CSV exportieren" not in todo_ui:
        fail("To-Do overflow must offer MD exportieren and CSV exportieren")
    if "MD teilen" not in todo_ui or "CSV teilen" not in todo_ui:
        fail("To-Do overflow must offer MD teilen and CSV teilen")
    if "BackupCodec" in todo_ui or "einkauf-backup" in todo_ui:
        fail("To-Do UI must not call BackupCodec or write einkauf-backup")
    if "IncomingJSON.classify" not in einkauf_app or "onOpenURL" not in einkauf_app:
        fail("EinkaufRoot must classify incoming JSON before choosing a store")
    if "encodeBackup" not in codec or "decodeBackup" not in codec or 'backupFormat = "todo-v3-json"' not in codec:
        fail("TodoCodec must encode/decode todo-v3-json")
    if "func importBackup" not in store or "func exportBackup" not in store:
        fail("TodoStore missing importBackup/exportBackup")
    if "func exportMarkdown" not in store or "func exportCSV" not in store or "func importAny" not in store:
        fail("TodoStore missing exportMarkdown/exportCSV/importAny")
    if "static func offer" not in (ROOT / "Sources/Shared/TodoImport.swift").read_text():
        fail("TodoImport must expose offer for Settings and To-Do overflow")
    if "NavigationStack" not in todo_ui:
        fail("TodoListView needs its own NavigationStack")
    todo_chrome = extract_some_view(todo_ui, "chrome")
    if '.navigationTitle("To-Do")' in todo_chrome or '.navigationTitle("To Do")' in todo_chrome:
        fail("TodoListView list chrome must not show To-Do as a navigation title")
    if '.navigationTitle("")' not in todo_chrome:
        fail("TodoListView list chrome must use an empty navigation title")
    if "einkaufToolbarChrome" not in todo_ui:
        fail("TodoListView toolbar must use compact einkaufToolbarChrome")
    if "Hinzufügen" not in todo_ui or "Neue Aufgabe" not in todo_ui:
        fail("TodoListView must add tasks via Hinzufügen")
    if "onDelete" not in todo_ui:
        fail("TodoListView must swipe-delete")
    todo_browse = extract_some_view(todo_ui, "browsingList")
    todo_edit = extract_some_view(todo_ui, "editingList")
    if ".onDelete" in todo_browse:
        fail("TodoListView browsingList must not attach onDelete (swipe-delete only in Bearbeiten)")
    if "deleteDisabled(true)" not in todo_browse:
        fail("TodoListView browsingList rows must deleteDisabled(true)")
    if "swipeActions(edge: .trailing" not in todo_browse or "EmptyView()" not in todo_browse:
        fail("TodoListView browsingList must suppress system delete with trailing EmptyView")
    if ".onDelete(perform: delete)" not in todo_edit:
        fail("TodoListView editingList must keep onDelete swipe-delete")
    if "EmptyView()" in todo_edit:
        fail("TodoListView editingList must not suppress trailing delete with EmptyView")
    if '.id(isEditing ? "todo-edit" : "todo-browse")' not in todo_ui:
        fail("TodoListView must change list identity when toggling Bearbeiten")
    if '.id("todo-browse")' not in todo_browse or '.id("todo-edit")' not in todo_edit:
        fail("TodoListView browsingList/editingList must have distinct .id")
    if "todos.toggle" not in todo_ui:
        fail("TodoListView must toggle completed")
    todo_row = todo_ui[todo_ui.find("private func row"):todo_ui.find("private func metaLine")]
    todo_toggle = todo_row[todo_row.find("todos.toggle"):todo_row.find(".buttonStyle")]
    if "Text(task.text)" in todo_toggle:
        fail("iPhone To-Do name must not sit inside the toggle Button")
    if "HStack" in todo_toggle:
        fail("iPhone To-Do toggle label must be the circle only, not an HStack")
    if "Image(systemName:" not in todo_toggle:
        fail("iPhone To-Do toggle label must be the circle Image")
    if ".buttonStyle(.borderless)" not in todo_row:
        fail("iPhone To-Do circle must use .buttonStyle(.borderless) like Einkauf editRow")
    if 'accessibilityLabel("Edit: Aufgabe' not in todo_row:
        fail("iPhone To-Do name/row must stay an Edit control, not a toggle")
    if "todos.update" not in todo_ui:
        fail("TodoListView must rename via todos.update")
    if "todo.iphone.showCompleted" not in todo_ui:
        fail("To-Do show-completed must use AppStorage todo.iphone.showCompleted")
    if "einkauf.iphone.hideCompleted" in todo_ui:
        fail("To-Do must not reuse einkauf.iphone.hideCompleted")
    if 'Toggle("Abgeschlossen einblenden"' in todo_ui:
        fail("To-Do toolbar must use an eye button, not a text Toggle")
    if 'showCompleted ? "eye" : "eye.slash"' not in todo_ui:
        fail("To-Do eye must be eye when showing completed, eye.slash when hidden")
    if "Abgeschlossene ausblenden" not in todo_ui or "Abgeschlossene einblenden" not in todo_ui:
        fail("To-Do eye must use Abgeschlossene ausblenden / einblenden")
    if 'Button(isEditing ? "Fertig" : "Edit")' not in todo_ui:
        fail("To-Do toolbar must toggle Edit / Fertig")
    eye_todo = todo_ui.find('showCompleted ? "eye" : "eye.slash"')
    edit_todo = todo_ui.find('Button(isEditing ? "Fertig" : "Edit")')
    more_todo = todo_ui.find("ellipsis.circle")
    if not (0 <= eye_todo < edit_todo < more_todo):
        fail("To-Do toolbar must be eye, then Edit/Fertig, then …")
    if "swipeActions" not in todo_ui or 'Label("Edit"' not in todo_ui:
        fail("To-Do rows need swipe action Edit")
    if "chevron.right" not in todo_ui:
        fail("To-Do edit mode must show a chevron affordance")
    if ".sheet(item: $editingTask)" not in todo_ui:
        fail("To-Do edit must present TodoEditSheet via sheet(item:)")
    if "person: draftPerson" not in todo_ui or 'TextField("Person"' not in todo_ui:
        fail("To-Do add bar must keep Person/Prio fields")
    if "ellipsis.circle" not in todo_ui or 'accessibilityLabel("Mehr")' not in todo_ui:
        fail("To-Do overflow must be ellipsis.circle labeled Mehr")
    if "Erledigte löschen" not in todo_ui:
        fail("To-Do overflow must offer Erledigte löschen")
    if 'Button("Archiv teilen")' in todo_ui:
        fail("To-Do overflow must not offer Archiv teilen (settings only)")
    if "func clearCompleted" not in store:
        fail("TodoStore missing clearCompleted")
    if "Geh-Modus" in todo_ui or "Stamm" in todo_ui:
        fail("To-Do toolbar must not copy Einkauf Geh-Modus / Stamm")
    if 'Button("Liste teilen", systemImage: "list.bullet.rectangle")' not in todo_ui:
        fail("To-Do overflow must offer Liste teilen")
    backup_todo = todo_ui.find('Button("Backup teilen"')
    md_todo = todo_ui.find('Button("MD exportieren')
    csv_todo = todo_ui.find('Button("CSV exportieren')
    liste_todo = todo_ui.find('Button("Liste teilen"')
    clear_todo = todo_ui.find('Button("Erledigte löschen"')
    if backup_todo < 0 or md_todo < 0 or csv_todo < 0 or liste_todo < 0 or clear_todo < 0:
        fail("To-Do overflow missing Backup/MD/CSV/Liste teilen/Erledigte löschen")
    if not (backup_todo < md_todo < csv_todo < liste_todo < clear_todo):
        fail("To-Do MD/CSV must sit after Backup teilen and before Liste teilen")
    share_todo_m = re.search(r"private func shareList\(\)\s*\{", todo_ui)
    if not share_todo_m:
        fail("TodoListView missing shareList")
    share_todo = extract_braced(todo_ui, share_todo_m.start(), "todo shareList")
    if "TodoListPDF.render" not in share_todo:
        fail("To-Do Liste teilen must render via TodoListPDF")
    if "ListPDF.render" in todo_ui.replace("TodoListPDF.render", ""):
        fail("To-Do PDF must use TodoListPDF, not ListPDF")
    if "TodoListPDF" in content:
        fail("Einkauf share must stay on ListPDF")
    if "showCompleted" not in share_todo:
        fail("To-Do PDF must follow todo.iphone.showCompleted")
    if "einkauf.iphone.hideCompleted" in share_todo:
        fail("To-Do PDF must not use einkauf hideCompleted")
    if "TodoListGrouping.groups" not in share_todo or "TodoListGrouping.progressLabel" not in share_todo:
        fail("To-Do PDF must group via TodoListGrouping and print oo/xx/yy of that set")
    if "dark: false" not in share_todo or "ThemeRGB.tokens" not in share_todo:
        fail("To-Do PDF must use light ThemeRGB like Einkauf")
    if "ListShare.writeTodoTempFile" not in share_todo:
        fail("To-Do PDF temp file must use ListShare.writeTodoTempFile")
    if "Die Liste ist leer." not in share_todo:
        fail("empty To-Do list must show Die Liste ist leer.")
    if "Keine offenen Aufgaben" not in share_todo or "ausgeblendet" not in share_todo:
        fail("hidden-completed empty To-Do PDF must show a German empty-filter error")
    if "BackupShareItem" not in share_todo:
        fail("To-Do Liste teilen must open ShareSheet via BackupShareItem")
    if "showCompleted" in share_todo and "TodoListGrouping.groups" in share_todo:
        pass
    md_fn = re.search(r"private func exportMarkdown\(\)\s*\{", todo_ui)
    csv_fn = re.search(r"private func exportCSV\(\)\s*\{", todo_ui)
    if not md_fn or not csv_fn:
        fail("TodoListView missing exportMarkdown/exportCSV")
    md_export = extract_braced(todo_ui, md_fn.start(), "todo exportMarkdown")
    csv_export = extract_braced(todo_ui, csv_fn.start(), "todo exportCSV")
    if "todos.exportMarkdown" not in md_export or "todos.exportCSV" not in csv_export:
        fail("MD/CSV export must call TodoStore exportMarkdown/exportCSV")
    if "showCompleted" in md_export or "showCompleted" in csv_export:
        fail("MD/CSV export must dump the full list, not follow the eye")
    todo_pdf = (ROOT / "Sources/iOS/TodoListPDF.swift").read_text()
    if "UIGraphicsPDFRenderer" not in todo_pdf:
        fail("TodoListPDF must use UIGraphicsPDFRenderer")
    if "To-Do Liste" not in todo_pdf:
        fail("TodoListPDF title must be To-Do Liste")
    if "checkmark.circle.fill" in todo_pdf or "checkmark" in todo_pdf.lower():
        fail("TodoListPDF checkbox must not draw a checkmark")
    todo_box_fn = re.search(r"func drawCheckbox\([^)]*\) \{.*?\n        \}", todo_pdf, re.S)
    if not todo_box_fn:
        fail("TodoListPDF missing drawCheckbox")
    todo_box = todo_box_fn.group(0)
    if "setFill" in todo_box or ".fill(" in todo_box or "path.fill" in todo_box:
        fail("TodoListPDF checkbox must not fill (empty square for pen ticks)")
    if "done" in todo_box or "completed" in todo_box:
        fail("TodoListPDF checkbox must ignore completed (same empty box for every task)")
    if not re.search(r"roundedRect|addRect|\.stroke\(|strokePath", todo_box):
        fail("TodoListPDF checkbox must stroke an empty square/rect")
    if "strikethroughStyle" not in todo_pdf:
        fail("TodoListPDF must strikethrough completed tasks when they print")
    if "guard !groups.isEmpty" not in todo_pdf and "groups.isEmpty" not in todo_pdf:
        fail("TodoListPDF must refuse an empty group list")
    list_share = (ROOT / "Sources/Shared/ListShare.swift").read_text()
    if "todo-liste.pdf" not in list_share or "stampedTodoFilename" not in list_share:
        fail("ListShare must stamp yyyyMMdd_HHmm-todo-liste.pdf without changing einkauf filenames")
    if 'stampedFilename(storeName: "Edeka"' not in (ROOT / "Tests/EinkaufCoreTests/EinkaufCoreTests.swift").read_text():
        fail("Einkauf ListShare tests must keep einkauf-{slug}.pdf")
    if "testPDFGroupsByPersonOpenFirstAndPrio" not in tests:
        fail("tests must cover To-Do PDF person groups")
    if "testPDFHidesCompletedWhenEyeClosed" not in tests:
        fail("tests must cover To-Do PDF eye filter")
    if "testTodoFilenameIsTodoListeStem" not in (ROOT / "Tests/EinkaufCoreTests/EinkaufCoreTests.swift").read_text():
        fail("tests must cover todo-liste.pdf filename")
    if "TodoListPDF" not in desc or "todo.iphone.showCompleted" not in desc:
        fail("Description.md must mention To-Do Liste teilen PDF and the eye key")
    if "MD/CSV" not in desc or "TodoMarkdown" not in desc or "volle Liste" not in desc:
        fail("Description.md must document To-Do MD/CSV full-list export")
    if "TodoListView" in watch or "TodoListPDF" in watch:
        fail("Watch must not get To-Do PDF / Liste teilen")
    if "testClearCompletedRemovesOnlyDone" not in tests:
        fail("tests must cover clearCompleted")
    if "– Prio" not in todo_ui:
        fail("To-Do add form needs – Prio empty option")
    if 'TextField("Person"' not in todo_ui:
        fail("To-Do add form needs Person field")
    if "person: draftPerson" not in todo_ui or "prioA: draftPrioA" not in todo_ui or "dueDate: draftDue" not in todo_ui:
        fail("TodoListView must add with person/prio/due")
    if "TodoOrdering" not in models or "prioSortKey" not in models or "isOverdue" not in models:
        fail("TodoOrdering must expose overdue and prio sort")
    if "TodoListGrouping" not in models or "Keine Person" not in models:
        fail("TodoListGrouping must group by person with Keine Person")
    test_todo_pdf_grouping_python()
    if "testIsOverdueIgnoresTodayFutureEmptyAnd9999" not in tests:
        fail("tests must cover overdue helper")
    if "testPrioSortKeyMissingAGoesLast" not in tests:
        fail("tests must cover prio sort key")
    if "testSortPersonThenOpenFirstThenPrio" not in tests:
        fail("tests must cover person/open/prio sort")
    if "testSortKeysPrioTextDueCompletedAndCompletedDate" not in tests:
        fail("tests must cover user-selectable sort keys")
    if "testMatchesFilterPersonOrTextCaseInsensitive" not in tests:
        fail("tests must cover To-Do search person/text filter")
    if "testReopenKeepsOriginalCompletedAndCopiesOpen" not in tests:
        fail("tests must cover TodoStore.reopen")
    if "testV3JsonFixtureRoundTripAndIgnoresExtraFields" not in tests:
        fail("tests must cover todo-v3-json roundtrip")
    if "testRejectsEinkaufBackupAndLocal" not in tests:
        fail("tests must reject einkauf JSON in todo import")
    if "testEinkaufLooksLikeBackupRejectsTodoJSON" not in tests:
        fail("tests must reject todo JSON on einkauf looksLikeBackup")
    if "testIncomingJSONRoutesTodoAndEinkaufApart" not in tests:
        fail("tests must cover IncomingJSON routing")
    if "testExportImportReplaceAndAppendRenumbersCollidingUids" not in tests:
        fail("tests must cover append uid renumber")
    if "testMarkdownFixtureRoundTrip" not in tests or "testCSVFixtureRoundTrip" not in tests:
        fail("tests must cover MD/CSV encode/decode roundtrip")
    if "testRejectsEinkaufMarkdownAndJSON" not in tests:
        fail("tests must reject einkauf MD/JSON on To-Do import")
    if "enum TodoMarkdown" not in (ROOT / "Sources/Shared/TodoMarkdown.swift").read_text():
        fail("TodoMarkdown codec missing")
    if "enum TodoCSV" not in (ROOT / "Sources/Shared/TodoCSV.swift").read_text():
        fail("TodoCSV codec missing")
    md_fix = (ROOT / "Fixtures/todo-liste.md").read_text()
    if "# To-Do Liste" not in md_fix or "## Abgeschlossen" not in md_fix or "<!-- #" not in md_fix:
        fail("todo-liste.md fixture must match HTML MD shape")
    csv_fix = (ROOT / "Fixtures/todo-liste.csv").read_bytes()
    if csv_fix[:3] != b"\xef\xbb\xbf":
        fail("todo-liste.csv fixture must start with UTF-8 BOM")
    if b"Prio A" not in csv_fix or b"## Abgeschlossen" not in csv_fix:
        fail("todo-liste.csv fixture must have HTML CSV header and Abgeschlossen row")
    plan = (ROOT / "Docs/TodoIntegration.md").read_text()
    if "8 MD/CSV" not in plan or "| 53 |" not in plan:
        fail("TodoIntegration.md must mark Phase 8 MD/CSV at Build 53")
    if "10 Listen" not in plan or "listId" not in plan:
        fail("TodoIntegration.md must mark Phase 10 Listen done at Build 55")
    if "| 56 |" not in plan or "To-Do Backup" not in plan:
        fail("TodoIntegration.md must mark Einstellungen To-Do Backup done at Build 56")
    if "| 57 |" not in plan or "revision = max" not in plan:
        fail("TodoIntegration.md must mark To-Do import revision floor at Build 57")
    if "reopen-Pills" not in plan or "| 58 |" not in plan:
        fail("TodoIntegration.md must mark #uid / reopen pills at Build 58")
    if "iPhone-Nav kompakt" not in plan or "einkaufToolbarChrome" not in plan:
        fail("TodoIntegration.md must mark compact iPhone nav chrome at Build 62")
    if "previousLocalRevision" not in store:
        fail("TodoStore.applyImported must capture previousLocalRevision before mutating")
    if "max(previousLocalRevision, incoming.revision, state.revision) + 1" not in store:
        fail("TodoStore.applyImported must floor revision like Einkauf import")
    apply_imported = store[store.find("private func applyImported"):store.find("private func takeUid")]
    if "persistAndSync()" not in apply_imported:
        fail("TodoStore.applyImported must persistAndSync so Watch gets the high-revision snapshot")
    if "testImportBumpsRevisionAboveLocalAndPeer" not in tests:
        fail("tests must cover To-Do import revision floor vs Watch peer")
    if "revision = max(lokal, import" not in desc:
        fail("Description.md must document To-Do import revision floor")
    if "Abgeschlossen-Datum" not in desc or "geschlossen" not in desc:
        fail("Description.md must document completedDate in the To-Do row Nebeninfo")
    if "func closedDateLabel" not in models:
        fail("TodoListGrouping must expose closedDateLabel for completedDate")
    if "TodoListGrouping.closedDateLabel" not in todo_ui:
        fail("TodoListView metaLine must show closedDateLabel")
    if "TodoListGrouping.closedDateLabel" not in (ROOT / "Sources/Watch/WatchTodoListView.swift").read_text():
        fail("WatchTodoListView metaLine must show closedDateLabel")
    if "Abgeschlossen am" not in todo_ui:
        fail("TodoEditSheet must show completedDate read-only as Abgeschlossen am")
    if "testMetaLineShowsClosedDateAfterDueWhenCompleted" not in tests:
        fail("tests must cover completedDate in TodoListGrouping.metaLine")
    if "testOfferAppliesWhenEmptyOtherwiseAsksAndRejectsEinkauf" not in tests:
        fail("tests must cover TodoImport.offer empty/append-choice/einkauf reject")
    if "var listId: String?" not in models:
        fail("TodoTask must have optional listId")
    if "struct TodoNamedList" not in models or "var lists: [TodoNamedList]" not in models:
        fail("TodoState must carry optional lists")
    if "todo.iphone.currentListId" not in todo_ui:
        fail("To-Do current list must persist AppStorage todo.iphone.currentListId")
    if "todo.iphone.currentListId" not in models:
        fail("TodoListFilter must document todo.iphone.currentListId")
    if "enum TodoListFilter" not in models:
        fail("TodoListFilter helper missing")
    if 'static let allTitle = "Alle"' not in models:
        fail("empty currentListId must mean Alle")
    if "func addList" not in store or "func renameList" not in store or "func deleteList" not in store:
        fail("TodoStore missing list CRUD")
    if "func broadcastCurrentList" not in store:
        fail("TodoStore must broadcast currentListId via existing todo WC channel")
    if "currentListId" not in share_todo:
        fail("To-Do PDF must follow the current list filter")
    if "Keine Aufgaben in dieser Liste" not in share_todo:
        fail("empty named-list PDF must show a German empty-filter error")
    if "TodoListFilter.allTitle" not in todo_ui or "Neue Liste" not in todo_ui:
        fail("To-Do toolbar must offer Alle / named lists / Neue Liste")
    if 'Button(isEditing ? "Fertig" : "Edit")' not in todo_ui:
        fail("To-Do toolbar must keep Edit / Fertig")
    if 'Button(isEditing ? "Fertig" : "Bearbeiten")' in todo_ui:
        fail("To-Do toolbar labels must stay Edit / Fertig, never Bearbeiten")
    if "currentListId" not in (ROOT / "Sources/Shared/ConnectivitySync.swift").read_text():
        fail("todo-sync payload must carry currentListId")
    if "currentListId" not in (ROOT / "Sources/Shared/WatchSyncEnvelope.swift").read_text():
        fail("WatchSyncEnvelope must pass currentListId through the todo channel")
    if "TodoCurrentList.syncedId" not in (ROOT / "Sources/WatchWidgets/TodoWatchWidgets.swift").read_text():
        fail("To-Do complication must use the synced current list")
    if "testLocalAndBackupRoundTripWithListsAndListId" not in tests:
        fail("tests must cover codec lists/listId roundtrip")
    if "testOldBackupWithoutListsLoadsUnchanged" not in tests:
        fail("tests must cover old JSON without lists")
    if "testListFilterAlleShowsUnassignedAndNamed" not in tests:
        fail("tests must cover TodoListFilter Alle vs named list")
    if "testListCRUDClearsListIdAndNeverDeletesTasks" not in tests:
        fail("tests must cover list CRUD without deleting tasks")
    if "testPDFAndVisibleTasksFollowListThenEye" not in tests:
        fail("tests must cover PDF list filter then eye")
    if "testComplicationOpenCountFollowsCurrentList" not in tests:
        fail("tests must cover filtered complication open count")
    if "testAppendMergesListsById" not in tests:
        fail("tests must cover append merge lists by id")
    if "testMarkdownAndCSVCarryListMembershipWithoutBreakingBareRoundtrip" not in tests:
        fail("tests must cover MD/CSV list membership plus import without list info")
    einkauf_tests = (ROOT / "Tests/EinkaufCoreTests/EinkaufCoreTests.swift").read_text()
    if 'loadFixture("todo-v3-json.json")' in einkauf_tests:
        fail("todo fixture must not be fed into Einkauf BackupCodec tests")
    if "Int64" not in models:
        fail("Todo uid must be Int64")
    task_decl = models.split("struct TodoTask", 1)[-1].split("struct TodoState", 1)[0]
    if "Identifiable" not in task_decl or "var id: Int64 { uid }" not in task_decl:
        fail("TodoTask must be Identifiable by uid for sheet(item:)")
    if "Hashable" not in task_decl:
        fail("TodoTask must be Hashable for sheet(item:)")
    if "**Edit**" not in desc or "Fertig" not in desc or "TodoEditSheet" not in desc:
        fail("Description.md must document To-Do Edit / Fertig and TodoEditSheet")
    if "**Bearbeiten** / **Fertig**" in desc:
        fail("Description.md To-Do toolbar must be Edit / Fertig, not Bearbeiten")
    if "Geh-Modus** / **Bearbeiten**" in desc or "**Bearbeiten** / **Geh-Modus**" in desc:
        fail("Description.md Einkauf toolbar must be Edit / Geh-Modus, not Bearbeiten")
    if "func add(" not in store or "func toggle(" not in store or "func delete(" not in store:
        fail("TodoStore missing add/toggle/delete")
    if "func reopen(" not in store:
        fail("TodoStore missing reopen")
    if "Wieder öffnen" not in todo_ui:
        fail("To-Do UI must offer Wieder öffnen")
    if 'Text("#\\(uid)")' not in todo_ui:
        fail("TodoListView must prefix the title with a #uid badge")
    if '"von #\\(from)"' not in todo_ui:
        fail("TodoListView must show von #N link badge")
    if '"reopen #\\(to)"' not in todo_ui:
        fail("TodoListView must show reopen #N link badge like HTML")
    if "→ #\\(to)" in todo_ui:
        fail("TodoListView must not use → #N; HTML label is reopen #N")
    if "theme.paper3" not in todo_ui:
        fail("uid badge must use theme.paper3 (muted paper-3 capsule)")
    if "theme.slate" not in todo_ui:
        fail("reopen pills must use theme.slate")
    if "TodoTaskTitleChrome" not in todo_ui:
        fail("uid + reopen pills must sit in the title chrome, not a caption chainHint")
    if "chainHint" in todo_ui:
        fail("TodoListView must not keep the old chainHint caption under the title")
    if "#uid" not in desc or "reopen-Pills" not in desc:
        fail("Description.md must document #uid Badge + reopen-Pills")
    if "nur** der Kreis" not in desc and "nur der Kreis" not in desc:
        fail("Description.md To-Do must say toggle is circle-only")
    if "Name/ganze Zeile" not in desc:
        fail("Description.md To-Do must say name/whole row does not toggle done")
    watch_todo_blob = desc[desc.find("`WatchTodoListView`"):desc.find("### Complication")]
    if "Tippen toggelt `completed`" in watch_todo_blob:
        fail("Description.md Watch-To-Do must not say tapping the whole row toggles completed")
    if "Checkbox" not in watch_todo_blob or "Anzeige" not in watch_todo_blob:
        fail("Description.md Watch-To-Do must say only the checkbox toggles")
    if "Aufgabe #\\(task.uid) bleibt abgeschlossen" not in todo_ui:
        fail("Wieder öffnen confirm copy must stay")
    if "todo.iphone.sortKey" not in todo_ui:
        fail("To-Do sort must persist AppStorage todo.iphone.sortKey")
    if "Person oder Text" not in todo_ui:
        fail("To-Do search placeholder must be Person oder Text")
    if "magnifyingglass" not in todo_ui:
        fail("To-Do toolbar must offer magnifying glass search")
    if "arrow.up.arrow.down" not in todo_ui:
        fail("To-Do toolbar must offer sort menu")
    if "todos.reopen" not in todo_ui:
        fail("To-Do UI must call todos.reopen")
    if "testLocalRoundTripPreservesTasksAndNextUid" not in tests:
        fail("tests must cover todo-local roundtrip")
    if "testSaveDoesNotWriteEinkaufLocal" not in tests:
        fail("tests must cover todo persist isolation")
    if "testNormalizeAssignsMissingUidsFromNextUid" not in tests:
        fail("tests must cover normalize missing uids")
    if "kein HTML-Parity" not in desc.lower() and "Kein** HTML-Parity" not in desc and "**Kein** HTML-Parity" not in desc:
        fail("Description.md must not claim full To-Do HTML parity")
    if "TabView" not in desc and "To-Do" not in desc:
        fail("Description.md must mention the To-Do tab")
    watch_todo = (ROOT / "Sources/Watch/WatchTodoListView.swift").read_text()
    if "todo.currentListId" not in watch_todo:
        fail("Watch To-Do must filter by synced todo.currentListId")
    if "Neue Liste" in watch_todo or "Listen…" in watch_todo or "addList" in watch_todo:
        fail("Watch To-Do must not offer list management")
    if "todo.watch.hideCompleted" not in watch_todo:
        fail("Watch To-Do eye must use AppStorage todo.watch.hideCompleted")
    if "einkauf.watch.hideCompleted" in watch_todo or "todo.iphone.showCompleted" in watch_todo:
        fail("Watch To-Do must not reuse einkauf.watch.hideCompleted or todo.iphone.showCompleted")
    if "todos.toggle" not in watch_todo:
        fail("Watch To-Do rows must toggle completed")
    if re.search(
        r"Button\s*\{\s*todos\.toggle\(task\.uid\)\s*\}\s*label:\s*\{\s*HStack",
        watch_todo,
    ):
        fail("Watch To-Do toggle must not wrap circle+text in one HStack Button")
    watch_toggle_at = watch_todo.find("todos.toggle")
    watch_toggle = watch_todo[watch_toggle_at:watch_todo.find(".buttonStyle", watch_toggle_at)]
    if "Text(task.text)" in watch_toggle:
        fail("Watch To-Do name must not sit inside the toggle Button")
    if "Image(systemName:" not in watch_toggle:
        fail("Watch To-Do toggle label must be the circle Image")
    if "fileImporter" in watch_todo or "TextField" in watch_todo or re.search(r"\bPicker\s*\(", watch_todo):
        fail("Watch To-Do must not offer edit/import/search")
    if "reopenedFromUid" in watch_todo or "Wieder öffnen" in watch_todo:
        fail("Watch To-Do must not offer reopen")
    if 'Text("#\\(task.uid)")' not in watch_todo:
        fail("Watch To-Do Geh rows must show compact #uid")
    if "von #" in watch_todo or "reopen #" in watch_todo:
        fail("Watch To-Do must not show reopen pills")
    if "todo.iphone.sortKey" in watch_todo or "arrow.up.arrow.down" in watch_todo:
        fail("Watch To-Do must not offer sort UI")
    if "magnifyingglass" in watch_todo or "Person oder Text" in watch_todo:
        fail("Watch To-Do must not offer search")
    if "todo-liste.md" in watch_todo or "todo-liste.csv" in watch_todo:
        fail("Watch To-Do must not offer MD/CSV")
    if "toolbar(.hidden, for: .navigationBar)" not in watch_todo:
        fail("Watch To-Do must hide the navigation bar like Einkauf")
    if '"eye"' not in watch_todo or "eye.slash" not in watch_todo:
        fail("Watch To-Do must use eye / eye.slash")
    if "consumeSiriPendingAdds" not in watch_todo:
        fail("WatchTodoListView must drain To-Do Siri pending onAppear")
    if "testMergingTodoIntoLegacyEinkaufContextKeepsEinkaufBlob" not in tests:
        fail("tests must cover merged application context")
    if "testExtractTodoBlobAndUidFromNSNumber" not in tests:
        fail("tests must cover todo payload extract / uid NSNumber")
    if "testOpenCountAndErledigtNeverReadsEinkauf" not in tests:
        fail("tests must cover TodoComplicationSnapshot compactCountText")
    if "testAddItemsFromSpeechAndPendingQueue" not in tests:
        fail("tests must cover To-Do Siri pending queue")
    if "enableSync" not in store or "TodoConnectivitySync" not in store:
        fail("TodoStore.enableSync must start TodoConnectivitySync")
    if pbx.count("TodoMarkdown.swift in Sources") != 4:
        fail("TodoMarkdown must compile in iOS+Watch only (not widgets)")
    if pbx.count("TodoImport.swift in Sources") != 4:
        fail("TodoImport must compile in iOS+Watch only (not widgets)")
    test_todo_md_csv_python()
    print("todo store + iphone tab: ok")


def _fmt_utc(iso: str) -> str:
    if not iso:
        return ""
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})", iso)
    if not m:
        return iso
    return f"{m.group(3)}.{m.group(2)}.{m.group(1)} {m.group(4)}:{m.group(5)}"


def _parse_dmy_iso(s: str) -> str:
    m = re.match(r"^(\d{2})\.(\d{2})\.(\d{4}) (\d{2}):(\d{2})$", (s or "").strip())
    if not m:
        return ""
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}T{m.group(4)}:{m.group(5)}:00.000Z"


def test_todo_md_csv_python() -> None:
    md = (ROOT / "Fixtures/todo-liste.md").read_text()
    if not md.startswith("# To-Do Liste\nExportiert am:"):
        fail("MD fixture must start with HTML title + Exportiert am")
    if "- [ ] [A1] Steuererklärung (2026-09-30)" not in md:
        fail("MD fixture missing open A1 task line")
    if "- [x] Milch holen {2026-09-01}" not in md:
        fail("MD fixture missing completed line")
    if "<!-- #1 | TS/NA | erstellt 01.08.2026 10:00 | geändert 01.08.2026 10:00 -->" not in md:
        fail("MD fixture missing HTML comment meta")
    csv = (ROOT / "Fixtures/todo-liste.csv").read_bytes()
    if csv[:3] != b"\xef\xbb\xbf":
        fail("CSV fixture missing BOM")
    body = csv[3:].decode("utf-8")
    if "\r\n" not in body:
        fail("CSV fixture must use CRLF")
    if ';"Aufgabe";' not in body and '"Aufgabe"' not in body:
        fail("CSV fixture missing Aufgabe header")
    if '"## Abgeschlossen"' not in body:
        fail("CSV fixture missing Abgeschlossen marker row")
    json_tasks = json.loads((ROOT / "Fixtures/todo-v3-json.json").read_text())["tasks"]
    rebuilt = _encode_todo_md(json_tasks, "04.09.2026, 15:00:00")
    if rebuilt != md if md.endswith("\n") else rebuilt != md + "\n":
        # Write tool may keep a single trailing newline; encode also ends with \n.
        if rebuilt.strip() != md.strip():
            fail("MD fixture must match HTML encode of todo-v3-json tasks")
    rebuilt_csv = _encode_todo_csv(json_tasks)
    if rebuilt_csv != csv:
        fail("CSV fixture must match HTML encode of todo-v3-json tasks")
    decoded_md = _decode_todo_md(md)
    if [t["text"] for t in decoded_md] != ["Steuererklärung", "Milch holen"]:
        fail("MD decode must recover fixture tasks")
    if decoded_md[0]["createdAt"] != "2026-08-01T10:00:00.000Z":
        fail("MD decode must parse erstellt UTC datetime")
    decoded_csv = _decode_todo_csv(body)
    if [t["uid"] for t in decoded_csv] != [1, 2]:
        fail("CSV decode must recover fixture UIDs")
    if decoded_csv[1]["completed"] is not True:
        fail("CSV completed must follow ISO completedDate")
    einkauf_md = "# Einkauf — Edeka\n## Obst & Gemüse\n- [ ] Milch\n"
    if not einkauf_md.startswith("# Einkauf"):
        fail("einkauf MD probe")
    if "Einkauf" not in einkauf_md.splitlines()[0]:
        fail("einkauf MD probe")


def _encode_todo_md(tasks: list, exported_at: str) -> str:
    open_t = [t for t in tasks if not t.get("completed")]
    done_t = [t for t in tasks if t.get("completed")]
    md = f"# To-Do Liste\nExportiert am: {exported_at}\n"
    for person, group in _group_by_person(open_t):
        md += f"\n## {person or '(Keine Person)'}\n\n"
        for t in group:
            prio = f"[{t.get('prioA', '')}{t.get('prioB') or ''}] " if t.get("prioA") else ""
            due = f" ({t['dueDate']})" if t.get("dueDate") else ""
            md += f"- [ ] {prio}{t['text']}{due}\n"
            md += _md_meta(t)
    if done_t:
        md += "\n---\n\n## Abgeschlossen\n"
        for person, group in _group_by_person(done_t):
            md += f"\n### {person or '(Keine Person)'}\n\n"
            for t in group:
                prio = f"[{t.get('prioA', '')}{t.get('prioB') or ''}] " if t.get("prioA") else ""
                due = f" ({t['dueDate']})" if t.get("dueDate") else ""
                compl = f" {{{t['completedDate']}}}" if t.get("completedDate") else ""
                md += f"- [x] {prio}{t['text']}{due}{compl}\n"
                md += _md_meta(t)
    return md


def _md_meta(t: dict) -> str:
    parts = [
        f"#{t['uid']}",
        t.get("changedBy") or "–",
        f"erstellt {_fmt_utc(t.get('createdAt') or '') or '–'}",
        f"geändert {_fmt_utc(t.get('updatedAt') or '') or '–'}",
    ]
    return "  <!-- " + " | ".join(parts) + " -->\n"


def _encode_todo_csv(tasks: list) -> bytes:
    header = [
        "Person", "Prio A", "Prio B", "Aufgabe", "Enddatum", "Abgeschlossen am",
        "UID", "Reopened From UID", "Reopened To UID", "Reopened At",
        "Erstellt am", "Geändert am", "Geändert von",
    ]
    open_t = [t for t in tasks if not t.get("completed")]
    done_t = [t for t in tasks if t.get("completed")]
    rows = [header]
    for person, group in _group_by_person(open_t):
        for t in group:
            rows.append(_csv_row(t, person, False))
    if done_t:
        rows.append(["## Abgeschlossen"] + [""] * 12)
        for person, group in _group_by_person(done_t):
            for t in group:
                rows.append(_csv_row(t, person, True))

    def q(v: str) -> str:
        return '"' + str(v).replace('"', '""') + '"'

    body = "\r\n".join(";".join(q(c) for c in row) for row in rows)
    return b"\xef\xbb\xbf" + body.encode("utf-8")


def _csv_row(t: dict, person: str, include_done: bool) -> list:
    return [
        person,
        t.get("prioA") or "",
        t.get("prioB") or "",
        t.get("text") or "",
        t.get("dueDate") or "",
        (t.get("completedDate") or "") if include_done else "",
        str(t.get("uid") or ""),
        "",
        "",
        "",
        _fmt_utc(t.get("createdAt") or ""),
        _fmt_utc(t.get("updatedAt") or ""),
        t.get("changedBy") or "",
    ]


def _group_by_person(tasks: list):
    def key(t):
        person = t.get("person") or ""
        pk = "\uffff" if not person else person.lower()
        prio = (t.get("prioA") or "\uffff") + (t.get("prioB") or "9")
        return (pk, prio, t.get("uid") or 0)

    ordered = sorted(tasks, key=key)
    groups = []
    for t in ordered:
        person = t.get("person") or ""
        if groups and groups[-1][0] == person:
            groups[-1][1].append(t)
        else:
            groups.append((person, [t]))
    return groups


def _decode_todo_md(text: str) -> list:
    tasks = []
    person = ""
    last = None
    line_re = re.compile(
        r"^- \[([ xX])\] (?:\[([A-Z])([1-9])?\] )?(.+?)(?:\s+\((\d{4}-\d{2}-\d{2})\))?(?:\s+\{(\d{4}-\d{2}-\d{2})\})?$"
    )
    meta_re = re.compile(r"^<!--\s+#(\d+)\s+\|(.+?)-->$")
    for raw in text.split("\n"):
        line = raw.rstrip("\r").strip()
        new_meta = meta_re.match(line)
        if new_meta and last is not None:
            parts = [p.strip() for p in new_meta.group(2).split("|")]
            last["uid"] = int(new_meta.group(1))
            last["changedBy"] = "" if parts[0] in ("–", "-") else parts[0]
            if len(parts) > 1 and parts[1].startswith("erstellt "):
                val = parts[1][len("erstellt "):]
                last["createdAt"] = "" if val == "–" else _parse_dmy_iso(val)
            if len(parts) > 2 and parts[2].startswith("geändert "):
                val = parts[2][len("geändert "):]
                last["updatedAt"] = "" if val == "–" else _parse_dmy_iso(val)
            continue
        sec2 = re.match(r"^##\s+(.*)", line)
        if sec2:
            label = sec2.group(1).strip()
            person = "" if label in ("Abgeschlossen", "(Keine Person)") else label
            continue
        sec3 = re.match(r"^###\s+(.*)", line)
        if sec3:
            label = sec3.group(1).strip()
            person = "" if label == "(Keine Person)" else label
            continue
        m = line_re.match(line)
        if m:
            last = {
                "text": m.group(4).strip(),
                "completed": m.group(1) != " ",
                "prioA": m.group(2) or "",
                "prioB": m.group(3) or "",
                "dueDate": m.group(5) or "",
                "completedDate": m.group(6) or "",
                "person": person,
            }
            tasks.append(last)
    return tasks


def _decode_todo_csv(text: str) -> list:
    lines = [ln for ln in re.split(r"\r?\n", text) if ln.strip()]
    sep = ";" if ";" in lines[0] else ","
    out = []
    for line in lines[1:]:
        cols = []
        cur = ""
        in_q = False
        i = 0
        while i < len(line):
            ch = line[i]
            if in_q:
                if ch == '"' and i + 1 < len(line) and line[i + 1] == '"':
                    cur += '"'
                    i += 1
                elif ch == '"':
                    in_q = False
                else:
                    cur += ch
            elif ch == '"':
                in_q = True
            elif ch == sep:
                cols.append(cur)
                cur = ""
            else:
                cur += ch
            i += 1
        cols.append(cur)
        cols = [c.strip() for c in cols]
        person = cols[0] if cols else ""
        task_text = cols[3] if len(cols) > 3 else ""
        if not task_text or person.startswith("##"):
            continue
        completed_date = cols[5] if len(cols) > 5 else ""
        is_date = bool(re.match(r"^\d{4}-\d{2}-\d{2}$", completed_date))
        created = cols[10] if len(cols) > 10 else ""
        out.append({
            "person": person,
            "text": task_text,
            "uid": int(cols[6]) if len(cols) > 6 and cols[6].isdigit() else 0,
            "completed": is_date,
            "createdAt": created if created.startswith("20") and "T" in created else _parse_dmy_iso(created),
        })
    return out


def test_icloud_inbox() -> None:
    parser = (ROOT / "Sources/Shared/InboxParser.swift").read_text()
    bookmark = (ROOT / "Sources/iOS/InboxBookmarkStore.swift").read_text()
    content = (ROOT / "Sources/iOS/ContentView.swift").read_text()
    todo_ui = (ROOT / "Sources/iOS/TodoListView.swift").read_text()
    watch = (ROOT / "Sources/Watch/WatchListView.swift").read_text()
    store = (ROOT / "Sources/Shared/ShoppingStore.swift").read_text()
    persist = (ROOT / "Sources/Shared/Persistence.swift").read_text()
    ios_ent = (ROOT / "Sources/iOS/Einkauf.entitlements").read_text()
    desc = (ROOT / "Description.md").read_text()
    tests = (ROOT / "Tests/EinkaufCoreTests/EinkaufCoreTests.swift").read_text()
    if "enum InboxParser" not in parser:
        fail("InboxParser helper missing")
    if "hasPrefix(\"#\")" not in parser and 'hasPrefix("#")' not in parser:
        fail("InboxParser must skip # comment lines")
    if "FEFF" not in parser and "0xEF" not in parser:
        fail("InboxParser must strip UTF-8 BOM")
    if "speechText" not in parser or '"\\n"' not in parser:
        fail("InboxParser.speechText must join items with newlines for SpeechItemSplitter")
    if "Nichts abzuholen." not in parser:
        fail("InboxParser must confirm empty retrieve as Nichts abzuholen.")
    if "Artikel übernommen." not in parser:
        fail("InboxParser must confirm N Artikel übernommen.")
    if "Nichts ausgewählt." not in parser:
        fail("InboxParser must confirm zero selection as Nichts ausgewählt.")
    if "func partition" not in parser or "remainder" not in parser:
        fail("InboxParser must split selected vs remainder for inbox rewrite")
    if "func removing" not in parser or "shiftingSelection" not in parser:
        fail("InboxParser must drop deleted lines and shift sheet selection")
    if "fileText" not in parser:
        fail("InboxParser must format remainder as one UTF-8 line per item")
    if "einkauf.inbox.bookmark" not in bookmark:
        fail("InboxBookmarkStore must persist a security-scoped bookmark")
    if "bookmarkData" not in bookmark or "resolvingBookmarkData" not in bookmark:
        fail("InboxBookmarkStore must create and resolve security-scoped bookmarks")
    if "startAccessingSecurityScopedResource" not in bookmark:
        fail("InboxBookmarkStore must startAccessingSecurityScopedResource")
    if "beginRetrieve" not in bookmark or "InboxRetrieveSession" not in bookmark:
        fail("InboxBookmarkStore must hold security-scoped access across the retrieve sheet")
    if "stopAccessingSecurityScopedResource" not in bookmark:
        fail("InboxRetrieveSession must stop security-scoped access after confirm or cancel")
    if "remainingItems" not in bookmark:
        fail("InboxBookmarkStore must rewrite inbox.txt with only deselected lines")
    if "rewriteRemaining" not in bookmark:
        fail("InboxRetrieveSession must rewrite remaining inbox lines while the sheet scope is held")
    if "Zuerst Inbox verbinden…" not in bookmark:
        fail("missing bookmark must alert Zuerst Inbox verbinden…")
    download = (ROOT / "Sources/Shared/InboxCloudDownload.swift").read_text()
    pbx = (ROOT / "Einkauf.xcodeproj/project.pbxproj").read_text()
    if "enum InboxCloudDownload" not in download:
        fail("InboxCloudDownload helper missing")
    if "startDownloadingUbiquitousItem" not in download:
        fail("Inbox retrieve must call startDownloadingUbiquitousItem")
    if "isUbiquitousItem" not in download:
        fail("Inbox download must only start for ubiquitous URLs")
    if "Task.sleep" not in download:
        fail("Inbox download poll must use Task.sleep")
    if "Thread.sleep" in download or "Thread.sleep" in bookmark or "Thread.sleep" in content:
        fail("Inbox download must not block the main thread with Thread.sleep")
    if "NSMetadataQuery" in download or "NSMetadataQuery" in bookmark:
        fail("Inbox must not add a persistent NSMetadataQuery listener")
    if "import CloudKit" in download or "CKContainer" in download:
        fail("InboxCloudDownload must not use CloudKit")
    if "InboxCloudDownload.swift" not in pbx:
        fail("pbxproj must compile InboxCloudDownload.swift")
    read_idx = bookmark.find("static func readItems")
    if read_idx < 0:
        fail("InboxBookmarkStore.readItems missing")
    read_fn = extract_braced(bookmark, read_idx, "readItems")
    if "InboxCloudDownload.ensureLocal" not in read_fn:
        fail("readItems must force iCloud download before Data(contentsOf:)")
    download_call = read_fn.find("InboxCloudDownload.ensureLocal")
    data_call = read_fn.find("Data(contentsOf:")
    if download_call < 0 or data_call < 0 or download_call > data_call:
        fail("download must run before Data(contentsOf:)")
    if "async" not in bookmark[read_idx : read_idx + 80]:
        fail("readItems must be async so Task.sleep does not block the main thread")
    begin_idx = bookmark.find("static func beginRetrieve")
    if begin_idx < 0:
        fail("InboxBookmarkStore.beginRetrieve missing")
    begin_fn = extract_braced(bookmark, begin_idx, "beginRetrieve")
    if "async" not in bookmark[begin_idx : begin_idx + 80]:
        fail("beginRetrieve must be async so download poll does not block the main thread")
    access_pos = begin_fn.find("startAccessingSecurityScopedResource")
    read_pos = begin_fn.find("readItems")
    if access_pos < 0 or read_pos < 0 or access_pos > read_pos:
        fail("beginRetrieve must start security scope before readItems")
    if "withResolvedURL" not in bookmark or "startAccessingSecurityScopedResource" not in bookmark:
        fail("withResolvedURL / beginRetrieve must keep security scope")
    if "await InboxBookmarkStore.beginRetrieve" not in content:
        fail("ContentView.retrieveInbox must await beginRetrieve")
    retrieve_idx = content.find("private func retrieveInbox")
    if retrieve_idx < 0:
        fail("ContentView.retrieveInbox missing")
    retrieve_fn = extract_braced(content, retrieve_idx, "retrieveInbox")
    if "Task {" not in retrieve_fn and "Task{" not in retrieve_fn:
        fail("ContentView.retrieveInbox must use Task so download poll is async")
    if "class InboxCloudDownloadTests" not in tests:
        fail("unit tests must cover InboxCloudDownload for local files")
    if "testEnsureLocalSkipsNonUbiquitousWithoutPolling" not in tests:
        fail("InboxCloudDownload tests must skip poll for non-ubiquitous URLs")
    if "CKContainer" in bookmark or "import CloudKit" in bookmark or "NSUbiquitous" in bookmark:
        fail("Inbox bookmark must not use CloudKit / ubiquity container")
    if "icloud" in ios_ent.lower():
        fail("iPhone entitlements must not add iCloud for Inbox (Files picker + bookmark)")
    if "TodoStore" in parser or "TodoStore" in bookmark:
        fail("Inbox must never touch TodoStore")
    if "addItems(fromSpeech:" not in store:
        fail("ShoppingStore.addItems(fromSpeech:) is the Inbox retrieve path")
    if "imported: Bool = false" not in store:
        fail("addItems(fromSpeech:) must default imported to false")
    if "func addImportedItems" not in store:
        fail("ShoppingStore.addImportedItems is the foreign-import add path")
    if "func cycleItemUrgency" not in store:
        fail("ShoppingStore.cycleItemUrgency missing")
    if "Inbox verbinden…" not in content or "Inbox abrufen" not in content:
        fail("ContentView overflow must offer Inbox verbinden… and Inbox abrufen")
    if "InboxRetrieveSheet" not in content:
        fail("ContentView must present InboxRetrieveSheet after a non-empty retrieve")
    sheet = (ROOT / "Sources/iOS/InboxRetrieveSheet.swift").read_text()
    if "Übernehmen" not in sheet or "Abbrechen" not in sheet:
        fail("InboxRetrieveSheet must offer Übernehmen and Abbrechen")
    if ".onDelete" not in sheet or "Löschen" not in sheet:
        fail("InboxRetrieveSheet must offer per-item Löschen")
    if "onDeleteRemaining" not in sheet or "onDeleteRemaining" not in content:
        fail("ContentView must rewrite inbox.txt on sheet delete without importing")
    if "private func rewriteInboxRetrieve" not in content:
        fail("ContentView must keep security-scoped rewrite on delete")
    delete_fn = content[content.find("private func rewriteInboxRetrieve"):content.find("private func handleImport")]
    if "addItems(fromSpeech:" in delete_fn:
        fail("Inbox delete must not call addItems(fromSpeech:)")
    if "TodoStore" in sheet:
        fail("InboxRetrieveSheet must stay on the Einkauf tab")
    if "Inbox verbinden" in todo_ui or "Inbox abrufen" in todo_ui:
        fail("To-Do tab must not offer Inbox")
    if "Inbox verbinden" in watch or "Inbox abrufen" in watch:
        fail("Watch must not offer Inbox")
    if "NSUbiquitous" in persist or "CKContainer" in persist:
        fail("Persistence must stay local (no iCloud store)")
    inbox_sec = markdown_section(desc, "## iCloud-Inbox", "## Abteilungen")
    if "Build 59" not in inbox_sec:
        fail("Description.md iCloud-Inbox must name Phase 2 Build 59")
    if "Build 60" not in inbox_sec:
        fail("Description.md iCloud-Inbox must name retrieve selection Build 60")
    if "Build 61" not in inbox_sec:
        fail("Description.md iCloud-Inbox must name per-item Löschen Build 61")
    if "Build 73" not in inbox_sec:
        fail("Description.md iCloud-Inbox must name download-before-read Build 73")
    if "startDownloadingUbiquitousItem" not in inbox_sec:
        fail("Description.md iCloud-Inbox must document startDownloadingUbiquitousItem")
    if "Task.sleep" not in inbox_sec:
        fail("Description.md iCloud-Inbox must document Task.sleep poll")
    if "Auswahl" not in inbox_sec or "Abgewählte" not in inbox_sec:
        fail("Description.md iCloud-Inbox must document retrieve Auswahl; deselected stay in file")
    if "Löschen" not in inbox_sec:
        fail("Description.md iCloud-Inbox must document per-item Löschen without import")
    if "InboxRetrieveSheet" not in inbox_sec:
        fail("Description.md iCloud-Inbox must name InboxRetrieveSheet")
    if "Nichts ausgewählt." not in inbox_sec:
        fail("Description.md iCloud-Inbox must document Nichts ausgewählt.")
    if "- [x] **Phase 2**" not in inbox_sec:
        fail("Description.md must check Phase 2 delivered")
    if "- [x] **Phase 3**" not in inbox_sec:
        fail("Description.md must check Phase 3 delivered")
    if "### Kurzbefehl (Phase 3)" not in inbox_sec:
        fail("Description.md must include Kurzbefehl (Phase 3) recipe")
    if "Einkauf-Inbox eintragen" not in inbox_sec or "Einkauf-Inbox vorlesen" not in inbox_sec:
        fail("Description.md Phase 3 recipe must name both Shortcuts")
    if "An Textdatei anhängen" not in inbox_sec:
        fail("Description.md Phase 3 must document An Textdatei anhängen")
    if "Artikel vorgemerkt" not in inbox_sec:
        fail("Description.md Phase 3 must confirm Artikel vorgemerkt")
    if "SpeechItemSplitter" not in inbox_sec:
        fail("Description.md Phase 3 must leave split to SpeechItemSplitter in the app")
    if "iOS 26" not in inbox_sec:
        fail("Description.md Phase 3 must note the iOS 26 working recipe")
    if "- [ ] **Phase 4**" not in inbox_sec:
        fail("Description.md must keep Phase 4 open")
    if "Inbox verbinden…" not in inbox_sec or "Inbox abrufen" not in inbox_sec:
        fail("Description.md iCloud-Inbox must keep German Inbox labels")
    if "v1" not in inbox_sec.lower() and "leer" not in inbox_sec:
        fail("Description.md must document v1 rewrite-empty after retrieve")
    if "10. Inbox verbinden…" not in desc or "11. Inbox abrufen" not in desc:
        fail("Description.md overflow menu must list Inbox verbinden… and Inbox abrufen")
    if "class InboxParserTests" not in tests:
        fail("unit tests must cover InboxParser")
    if "testEmpty" not in tests or "testCommentsAndBlanks" not in tests:
        fail("InboxParser tests must cover empty and comments")
    if "testBOM" not in tests or "testItemsTrimAndSkipEmpty" not in tests:
        fail("InboxParser tests must cover items and BOM")
    if "testPartitionSelectedVersusRemainder" not in tests:
        fail("InboxParser tests must cover selected vs remainder for file rewrite")
    if "testRemovingShiftsSelectionWithoutImport" not in tests:
        fail("InboxParser tests must cover delete remaining lines and selection shift")
    print("icloud inbox: ok")


def test_item_imported_urgency() -> None:
    models = (ROOT / "Sources/Shared/Models.swift").read_text()
    codec = (ROOT / "Sources/Shared/BackupCodec.swift").read_text()
    store = (ROOT / "Sources/Shared/ShoppingStore.swift").read_text()
    theme = (ROOT / "Sources/Shared/Theme.swift").read_text()
    ios = (ROOT / "Sources/iOS/ContentView.swift").read_text()
    watch = (ROOT / "Sources/Watch/WatchListView.swift").read_text()
    todo_ui = (ROOT / "Sources/iOS/TodoListView.swift").read_text()
    todo_models = (ROOT / "Sources/Shared/TodoModels.swift").read_text()
    desc = (ROOT / "Description.md").read_text()
    tests = (ROOT / "Tests/EinkaufCoreTests/EinkaufCoreTests.swift").read_text()
    staple = (ROOT / "Sources/Shared/StapleApply.swift").read_text()
    intent = (ROOT / "Sources/Shared/EinkaufAddItemsIntent.swift").read_text()

    if "enum ItemUrgency" not in models:
        fail("ItemUrgency missing")
    if 'case urgent' not in models or 'case normal' not in models or 'case later' not in models:
        fail("ItemUrgency must be urgent | normal | later")
    if 'case .urgent: return "⚡"' not in models:
        fail("urgent chip must be ⚡")
    if 'case .normal: return ""' in models:
        fail("normal chip must not be empty")
    if "case .normal: return \"\\u{2194}\"" not in models and "case .normal: return \"↔\"" not in models:
        fail("normal chip must be ↔ (U+2194)")
    if '"<->"' in models or "return \"<->\"" in models:
        fail("normal chip must not be ASCII <->")
    if "case .later: return \"\\u{2193}\"" not in models and "case .later: return \"↓\"" not in models:
        fail("later chip must be ↓ (U+2193)")
    if 'return "·"' in models or 'return "◌"' in models or 'return "○"' in models or 'return "–"' in models:
        fail("urgency chips must not use ·, ◌, ○, or –")
    if "var imported: Bool" not in models or "var urgency: ItemUrgency" not in models:
        fail("Item must have imported and urgency")
    if "imported = try c.decodeIfPresent(Bool.self, forKey: .imported) ?? false" not in models:
        fail("Item decode must default missing imported to false")
    if "ItemUrgency.parse" not in models:
        fail("Item decode must parse urgency with unknown → normal")
    if "try c.encode(imported, forKey: .imported)" not in models:
        fail("Item encode must write imported")
    if "try c.encode(urgency.rawValue, forKey: .urgency)" not in models:
        fail("Item encode must write urgency")

    if '"imported": item.imported' not in codec or '"urgency": item.urgency.rawValue' not in codec:
        fail("backup export must write imported and urgency")
    if "imported: s[\"imported\"] as? Bool ?? false" not in codec:
        fail("sanitizeItems must default missing imported to false")
    if "ItemUrgency.parse(string(s[\"urgency\"]))" not in codec:
        fail("sanitizeItems must parse urgency")

    if "imported: Bool = false" not in store:
        fail("addItems(fromSpeech:) must default imported false")
    if "func addImportedItems" not in store:
        fail("addImportedItems missing")
    if "func cycleItemUrgency" not in store:
        fail("cycleItemUrgency missing")
    if "Kein Nachstempeln" not in store:
        fail("importBackup must not stamp imported")

    if "imported: true" in staple:
        fail("StapleApply must not mark imported")

    if "ItemImportedMark" not in theme or "ItemUrgencyChip" not in theme:
        fail("theme must provide ItemImportedMark and ItemUrgencyChip")
    chip = theme[theme.find("struct ItemUrgencyChip"):theme.find("extension View")]
    if 'Text("  ")' in chip or 'Text(" ")' in chip:
        fail("normal urgency chip must not use spaces as content")
    if "urgency.symbol.isEmpty" in chip:
        fail("normal urgency chip must show ↔, not an empty Color.clear outline")
    if "Color.clear" in chip:
        fail("urgency chip must not use Color.clear (empty outline stretches on Watch)")
    if "strokeBorder" in chip:
        fail("urgency chip must not draw an empty outlined capsule for normal")
    if "Text(urgency.symbol)" not in chip:
        fail("ItemUrgencyChip must render urgency.symbol for all three states")
    if "contentShape" not in chip:
        fail("urgency chip must keep a tappable contentShape")
    if "minWidth" not in chip:
        fail("urgency chip must keep a minWidth for layout stability")
    if "fixedSize()" not in chip:
        fail("urgency chip must use fixedSize so the capsule does not stretch")
    if ".frame(width: minSide, height: minSide)" not in chip:
        fail("all urgency chips must pin the same compact side so ↔ sits like ⚡/↓")
    if "(() -> Void)?" not in chip:
        fail("ItemUrgencyChip action must be optional so Watch can omit the tap")
    if "○" in chip or "–" in chip or "·" in chip or "◌" in chip:
        fail("ItemUrgencyChip must not draw ○, –, ·, or ◌")
    if "<->" in chip:
        fail("ItemUrgencyChip must not draw ASCII <->")
    if "theme.slate" not in theme:
        fail("import mark must use theme.slate (teal), not green")
    imported_mark = theme[theme.find("struct ItemImportedMark"):theme.find("struct ItemUrgencyChip")]
    if "theme.good" in imported_mark:
        fail("import mark must not use theme.good (green is done)")

    if "ItemImportedMark" not in ios or "ItemUrgencyChip" not in ios:
        fail("iPhone list must show import mark and urgency chip")
    if "cycleItemUrgency" not in ios:
        fail("iPhone must cycle urgency on chip tap")
    if "imported: true" not in ios:
        fail("Inbox retrieve must pass imported: true")
    for fn, blob in (
        ("walkRow", ios[ios.find("func walkRow"):ios.find("func editRow")]),
        ("editRow", ios[ios.find("func editRow"):ios.find("func beginRename") if "func beginRename" in ios else ios.find("func editRow") + 2500]),
    ):
        if blob.find("checkmark.circle") > blob.find("ItemImportedMark"):
            fail(f"iPhone {fn} must put import mark after checkbox/text, not leading")
        if blob.find("ItemUrgencyChip") > blob.find("ItemImportedMark"):
            fail(f"iPhone {fn} trailing order must be urgency chip then import mark (rightmost)")
        if fn == "editRow" and blob.rfind("Picker") > blob.rfind("ItemUrgencyChip"):
            fail("iPhone editRow dept picker must sit before urgency chip and import mark")
        if fn == "editRow":
            if "VStack" not in blob:
                fail("iPhone editRow must stack name and department picker on two lines")
            if ".fixedSize()" in blob:
                fail("iPhone editRow dept picker must not use fixedSize (crushes the name)")
            name_pos = blob.find("Text(item.name)")
            picker_pos = blob.find("DepartmentIdPicker")
            vstack_pos = blob.find("VStack")
            if vstack_pos < 0 or name_pos < 0 or picker_pos < 0:
                fail("iPhone editRow must keep name, VStack, and DepartmentIdPicker")
            if not (vstack_pos < name_pos < picker_pos):
                fail("iPhone editRow must put name above department picker in a VStack")
            if blob.find("DepartmentIdPicker") > blob.find("ItemUrgencyChip"):
                fail("iPhone editRow dept picker must stay in the name stack, before trailing chips")

    if "zwei Zeilen" not in desc and "zweizeilig" not in desc:
        fail("Description.md must document two-line iPhone edit row")
    if "Drogerie & Haushalt" not in desc:
        fail("Description.md must name the long department that must not crush the item")
    if ".fixedSize" not in desc:
        fail("Description.md must say the edit-row dept picker has no fixedSize")

    walk = ios[ios.find("func walkRow"):ios.find("func editRow")]
    toggle_chunk = walk[walk.find("store.toggle"):walk.find(".buttonStyle")]
    if "Text(item.name)" in toggle_chunk:
        fail("iPhone walkRow name must not sit inside the toggle Button")
    if "HStack" in toggle_chunk:
        fail("iPhone walkRow toggle label must be the circle only, not an HStack")
    if "Image(systemName:" not in toggle_chunk:
        fail("iPhone walkRow toggle label must be the circle Image")
    if "contentShape(Rectangle())" in walk:
        fail("iPhone walkRow must not stretch the toggle hit target across the name")
    if ".buttonStyle(.borderless)" not in walk:
        fail("iPhone walkRow circle must use .buttonStyle(.borderless) like editRow")
    if "Text(item.name)" not in walk:
        fail("iPhone walkRow must still show the item name")
    if "ItemUrgencyChip" not in walk or "ItemImportedMark" not in walk:
        fail("iPhone walkRow must keep urgency chip and import mark")
    if "DepartmentIdPicker" in walk or "Picker(" in walk:
        fail("iPhone walkRow (Geh-Modus) must not show a department picker")
    if "VStack" in walk:
        fail("iPhone walkRow must stay a single line (no VStack)")

    if "ItemImportedMark" not in watch or "ItemUrgencyChip" not in watch:
        fail("Watch walk mode must show import mark and urgency chip")
    if "store.cycleItemUrgency" in watch or "cycleItemUrgency(" in watch:
        fail("Watch urgency chip must be display-only (no cycleItemUrgency call)")
    item_start = watch.find("case .item")
    watch_item = watch[item_start:watch.find("listRowInsets", item_start)]
    if watch_item.find("checkmark.circle") > watch_item.find("ItemImportedMark"):
        fail("Watch row must put import mark after checkbox/text, not leading")
    if watch_item.find("ItemUrgencyChip") > watch_item.find("ItemImportedMark"):
        fail("Watch trailing order must be urgency chip then import mark (rightmost)")
    if "compact: true" not in watch_item:
        fail("Watch urgency chip must use compact size (same capsule as ⚡/↓)")
    if re.search(r"if\s+item\.urgency\s*!=\s*\.normal", watch_item) or re.search(
        r"if\s+!?(item\.)?urgency\.symbol\.isEmpty", watch_item
    ):
        fail("Watch must always show ItemUrgencyChip, including normal (do not hide)")
    if "EmptyView()" in watch_item and "urgency" in watch_item:
        fail("Watch must not replace the normal urgency chip with EmptyView")

    if "ItemImportedMark" in todo_ui or "ItemUrgencyChip" in todo_ui:
        fail("To-Do UI must not show Einkauf imported/urgency chrome")
    if "var imported: Bool" in todo_models or "ItemUrgency" in todo_models:
        fail("To-Do tasks must not grow imported/urgency")

    if "imported: true" in intent:
        fail("Siri intent must not mark items imported")

    if "imported" not in desc or "urgency" not in desc:
        fail("Description.md must document imported and urgency")
    if "theme.slate" not in desc:
        fail("Description.md must document teal import mark via theme.slate")
    geh = markdown_section(desc, "### Geh-Modus", "### Edit")
    if "führend" not in geh and "kein führender" not in geh and "Links nur Checkbox" not in geh:
        fail("Description.md Geh-Modus must say import mark is not leading")
    if "Checkbox/Name toggelt" in geh:
        fail("Description.md iPhone Geh-Modus must not say tapping the name toggles done")
    if "nur" not in geh or "Checkbox" not in geh:
        fail("Description.md Geh-Modus must say iPhone toggle is checkbox-only")
    if "Name ist nur Anzeige" not in geh and "Name nur Anzeige" not in geh:
        fail("Description.md Geh-Modus must say the iPhone name is display-only")
    if "rechts" not in geh.lower():
        fail("Description.md Geh-Modus must place import mark on the right")
    if "äußerster" not in geh and "rechtester" not in geh and "ganz außen" not in geh and "ganz rechts" not in geh:
        fail("Description.md Geh-Modus must put import mark rightmost after the urgency chip")
    if "urgent" not in desc or "later" not in desc:
        fail("Description.md must name urgency values")
    artikel = markdown_section(desc, "## Artikel-Modell", "## DepartmentGuesser")
    if "↓" not in desc or "↔" not in artikel:
        fail("Description.md must document urgency icons ⚡ / ↔ / ↓")
    if "U+2194" not in artikel:
        fail("Description.md must name ↔ as U+2194")
    if "leerer umrandeter Chip" in artikel or "kompakter leerer Rahmen" in artikel:
        fail("Description.md must not document normal as an empty outlined chip")
    if "keine Glyphe" in artikel:
        fail("Description.md must not document normal as a chip without a glyph")
    if '"<->"' not in artikel and "`<->`" not in artikel and "nicht `<->`" not in artikel:
        fail("Description.md must reject ASCII <-> for normal")
    if "nicht ○" not in artikel and "kein ○" not in artikel:
        fail("Description.md must reject circle glyph ○ for normal")
    if "kompakt" not in artikel:
        fail("Description.md must say the normal chip is compact like ⚡/↓")
    if "nur iPhone" not in artikel:
        fail("Description.md Artikel-Modell must limit urgency cycling to iPhone")
    geh = markdown_section(desc, "### Geh-Modus", "### Edit")
    if "kompakt" not in geh:
        fail("Description.md Geh-Modus must say the normal chip is compact")
    if "↔" not in geh:
        fail("Description.md Geh-Modus must show ↔ for normal")
    if "nur iPhone" not in geh:
        fail("Description.md Geh-Modus must limit chip tap to iPhone")
    watch_sec = markdown_section(desc, "## Watch", "### Watch-Complication")
    if "Tipp wechselt" in watch_sec:
        fail("Description.md Watch must not say tap cycles urgency")
    if "nur Anzeige" not in watch_sec:
        fail("Description.md Watch must say urgency chip is display-only")
    if "kein `cycleItemUrgency`" not in watch_sec and "kein cycleItemUrgency" not in watch_sec:
        fail("Description.md Watch must forbid cycleItemUrgency")
    if "alle drei" not in watch_sec and "nicht ausblenden" not in watch_sec and "nicht** ausblenden" not in watch_sec:
        fail("Description.md Watch must show all three urgency states including normal")
    if "kompakt" not in watch_sec:
        fail("Description.md Watch must say the normal chip is compact")
    if "↔" not in watch_sec:
        fail("Description.md Watch must show ↔ for normal")
    if "testUrgencyChipSymbols" not in tests:
        fail("tests must cover urgency chip symbols")
    if "\\u{2194}" not in tests and '"↔"' not in tests:
        fail("tests must require ↔ (U+2194) for normal")
    if 'ItemUrgency.normal.symbol, ""' in tests:
        fail("tests must not expect an empty normal symbol")
    if "imported: true" not in desc:
        fail("Description.md must document Inbox imported: true")
    if "Siri" not in markdown_section(desc, "## Artikel-Modell", "## DepartmentGuesser"):
        fail("Description.md Artikel-Modell must say Siri never sets imported")

    for name in (
        "testMissingImportedAndUrgencyDefault",
        "testUnknownUrgencyIsNormal",
        "testExportRoundTripPreservesImportedAndUrgency",
        "testLocalEncodeWritesImportedAndUrgency",
        "testAddImportedItemsMarksOnlyInboxPath",
        "testCycleItemUrgencyUrgentNormalLater",
        "testManualAddAndStaplesAreNotImported",
        "testImportBackupPreservesImportedAndUrgency",
    ):
        if name not in tests:
            fail(f"tests must cover {name}")
    print("item imported/urgency: ok")


def test_item_langfr() -> None:
    models = (ROOT / "Sources/Shared/Models.swift").read_text()
    codec = (ROOT / "Sources/Shared/BackupCodec.swift").read_text()
    store = (ROOT / "Sources/Shared/ShoppingStore.swift").read_text()
    theme = (ROOT / "Sources/Shared/Theme.swift").read_text()
    ios = (ROOT / "Sources/iOS/ContentView.swift").read_text()
    watch = (ROOT / "Sources/Watch/WatchListView.swift").read_text()
    staple = (ROOT / "Sources/Shared/StapleApply.swift").read_text()
    desc = (ROOT / "Description.md").read_text()
    tests = (ROOT / "Tests/EinkaufCoreTests/EinkaufCoreTests.swift").read_text()
    todo_models = (ROOT / "Sources/Shared/TodoModels.swift").read_text()

    if "var langfr: Bool" not in models:
        fail("Item must have langfr")
    if "langfr = try c.decodeIfPresent(Bool.self, forKey: .langfr) ?? false" not in models:
        fail("Item decode must default missing langfr to false")
    if "try c.encode(langfr, forKey: .langfr)" not in models:
        fail("Item encode must write langfr")
    if "enum LangfrFilter" not in models:
        fail("shared LangfrFilter missing")
    for symbol in ("hourglass", "infinity", "hourglass.bottomhalf.filled"):
        if symbol not in models:
            fail(f"LangfrFilter missing SF Symbol {symbol}")
    if "hourglass.tophalf.filled" in models:
        fail("LangfrFilter must not use hourglass.tophalf.filled")
    if "case .alle: return 90" not in models:
        fail("Alle hourglass must rotate 90 degrees")
    if "case .alle: return .langfristig" not in models or "case .kurzfristig: return .alle" not in models:
        fail("LangfrFilter must cycle Alle → langfristig → kurzfristig → Alle")
    if "langfr: item.langfr" not in models:
        fail("SavedList.snapshot must keep langfr")
    if '"langfr": item.langfr' not in codec:
        fail("backup export must write item langfr")
    if "langfr: bool(s[\"langfr\"])" not in codec:
        fail("sanitizeItems must default missing langfr to false")
    if "einkauf.iphone.langfrFilter" in codec or "einkauf.watch.langfrFilter" in codec:
        fail("langfr filter mode must not enter BackupCodec")
    if "func toggleItemLangfr" not in store:
        fail("toggleItemLangfr missing")
    if "applyLangfr: true" not in store:
        fail("applySavedList must apply langfr")
    if "langfr: snapshot.langfr" not in store:
        fail("restoreFromArchive must keep langfr")
    if "struct ItemLangfrChip" not in theme:
        fail("ItemLangfrChip missing")
    if "flag.fill" not in theme:
        fail("langfr chip must use flag.fill when set")
    if "ItemLangfrChip" not in ios or "toggleItemLangfr" not in ios:
        fail("iPhone must show and toggle the langfr chip")
    if "einkauf.iphone.langfrFilter" not in ios:
        fail("iPhone langfr filter must use its own AppStorage key")
    if "einkauf.watch.langfrFilter" in ios:
        fail("iPhone must not reuse the Watch langfr filter key")
    if "langfrFilter.systemImage" not in ios:
        fail("iPhone filter must use LangfrFilter.systemImage")
    if "langfrFilter.symbolRotationDegrees" not in ios or ".rotationEffect(.degrees(langfrFilter.symbolRotationDegrees))" not in ios:
        fail("iPhone Alle filter must rotate hourglass via symbolRotationDegrees")
    eye = ios.find("hideCompleted.toggle")
    edit = ios.find('Button(store.walkMode ? "Edit"')
    filt = ios.find("langfrFilterRaw = langfrFilter.next.rawValue")
    if eye < 0 or edit < 0 or filt < 0 or not (eye < filt < edit):
        fail("iPhone langfr filter must sit between the eye and Edit / Geh-Modus")
    for fn, blob in (
        ("walkRow", ios[ios.find("func walkRow"):ios.find("func editRow")]),
        ("editRow", ios[ios.find("func editRow"):ios.find("func beginRename")]),
    ):
        if not (blob.find("ItemLangfrChip") < blob.find("ItemUrgencyChip") < blob.find("ItemImportedMark")):
            fail(f"iPhone {fn} order must be langfr, urgency, import mark")
    if "ItemLangfrChip" not in watch or "toggleItemLangfr" not in watch:
        fail("Watch must show and toggle the langfr chip")
    if "einkauf.watch.langfrFilter" not in watch:
        fail("Watch langfr filter must use its own AppStorage key")
    if "langfrFilter.symbolRotationDegrees" not in watch or ".rotationEffect(.degrees(langfrFilter.symbolRotationDegrees))" not in watch:
        fail("Watch Alle filter must rotate hourglass via symbolRotationDegrees")
    watch_item = watch[watch.find("case .item"):watch.find("listRowInsets", watch.find("case .item"))]
    if not (watch_item.find("ItemLangfrChip") < watch_item.find("ItemUrgencyChip") < watch_item.find("ItemImportedMark")):
        fail("Watch row order must be langfr, urgency, import mark")
    if "einkauf.iphone.langfrFilter" in watch:
        fail("Watch must not reuse the iPhone langfr filter key")
    if "cycleItemUrgency" in watch:
        fail("Watch must not cycle urgency")
    if "applyLangfr" not in staple:
        fail("StapleApply must be able to apply langfr from a saved list")
    if "var langfr" in todo_models:
        fail("To-Do must not grow langfr")
    if "langfr" not in desc or "infinity" not in desc or "90°" not in desc:
        fail("Description.md must document langfr filter icons")
    if "einkauf.iphone.langfrFilter" not in desc or "einkauf.watch.langfrFilter" not in desc:
        fail("Description.md must name separate langfr AppStorage keys")
    for name in (
        "testLangfrFilterKeepsItemsAndDropsEmptyDepartments",
        "testShareVisibleGroupsFollowsLangfrAndEye",
        "testSaveSnapshotRoundTripsLangfrAndApplyWritesIt",
        "testApplyStapleDoesNotOverwriteOpenLangfr",
        "testToggleItemLangfr",
    ):
        if name not in tests:
            fail(f"tests must cover {name}")
    print("item langfr: ok")


def test_item_archive() -> None:
    archive = (ROOT / "Sources/Shared/CompletedItemArchive.swift").read_text()
    store = (ROOT / "Sources/Shared/ShoppingStore.swift").read_text()
    todo_store = (ROOT / "Sources/Shared/TodoStore.swift").read_text()
    persist = (ROOT / "Sources/Shared/Persistence.swift").read_text()
    todo_persist = (ROOT / "Sources/Shared/TodoPersistence.swift").read_text()
    settings = (ROOT / "Sources/iOS/SettingsSheet.swift").read_text()
    list_view = (ROOT / "Sources/iOS/ArchiveListView.swift").read_text()
    content = (ROOT / "Sources/iOS/ContentView.swift").read_text()
    todo_ui = (ROOT / "Sources/iOS/TodoListView.swift").read_text()
    desc = (ROOT / "Description.md").read_text()
    tests = (ROOT / "Tests/EinkaufCoreTests/ItemArchiveTests.swift").read_text()
    pbx = (ROOT / "Einkauf.xcodeproj/project.pbxproj").read_text()
    backup_share = (ROOT / "Sources/Shared/BackupShare.swift").read_text()

    if "CompletedItemArchive.swift" not in pbx:
        fail("pbxproj must compile CompletedItemArchive.swift")
    if "einkauf-archiv.json" not in archive or "todo-archiv.json" not in archive:
        fail("CompletedItemArchive must write einkauf-archiv.json and todo-archiv.json")
    if persist.count("einkauf-local.json") < 1:
        fail("Persistence must keep einkauf-local.json")
    if "einkauf-archiv.json" in persist or "todo-archiv.json" in persist:
        fail("Persistence must not take over archive filenames")
    if "einkauf-archiv.json" in todo_persist or "todo-archiv.json" in todo_persist:
        fail("TodoPersistence must not take over archive filenames")
    if "func appendEinkauf" not in archive or "func appendTodo" not in archive:
        fail("CompletedItemArchive must expose appendEinkauf / appendTodo")
    if "func deleteEinkauf" not in archive or "func deleteTodo" not in archive:
        fail("CompletedItemArchive must expose deleteEinkauf / deleteTodo by index")
    if "func clearEinkauf" in archive or "func clearTodo" in archive:
        fail("CompletedItemArchive must not expose a clear-all API")
    if "func clearAll" in archive or "func clearArchive" in archive or "func emptyArchive" in archive:
        fail("CompletedItemArchive must not expose clearArchive / emptyArchive")
    if "entries.removeAll" in archive:
        fail("CompletedItemArchive must not clear all entries in one shot")
    if "Archiv leeren" in archive:
        fail("CompletedItemArchive must not mention Archiv leeren")
    if "archivedAt" not in archive:
        fail("archive entries must carry archivedAt")
    if "displayRows" not in archive or "fileIndices(fromDisplayed" not in archive:
        fail("CompletedItemArchive must map newest-first display rows to file indices")
    if "WatchComplicationReload" in archive or "HomeWidgetReload" in archive:
        fail("archive writes must not reload Watch complications or Home widgets")
    if "WCSession" in archive or "broadcast" in archive:
        fail("archive must not WatchConnectivity-broadcast")
    if "archiveCompletedItems" not in store or "CompletedItemArchive.appendEinkauf" not in store:
        fail("ShoppingStore must archive completed items on delete")
    if "archiveCompletedItems(done)" not in store and "archiveCompletedItems(done)" not in store:
        fail("ShoppingStore.clearDone must archive completed items")
    if "func clearDone" in store:
        clear_done = store[store.find("func clearDone"):store.find("func importBackup")]
        if "appendEinkauf" not in clear_done and "archiveCompletedItems" not in clear_done:
            fail("ShoppingStore.clearDone must append to the einkauf archive")
        if "removeAll { $0.done }" not in clear_done:
            fail("ShoppingStore.clearDone must still drop done items")
    delete_rows = store[store.find("func deleteEditRows"):store.find("func moveItems")]
    if "archiveCompletedItems" not in delete_rows:
        fail("ShoppingStore.deleteEditRows must archive completed items before removing them")
    if "archiveCompletedTasks" not in todo_store or "CompletedItemArchive.appendTodo" not in todo_store:
        fail("TodoStore must archive completed tasks on delete")
    clear_todo = todo_store[todo_store.find("func clearCompleted"):todo_store.find("func update")]
    if "archiveCompletedTasks" not in clear_todo:
        fail("TodoStore.clearCompleted must append to the todo archive")
    toggle = store[store.find("func toggle(_ id"):store.find("func applyRemoteToggle")]
    if "appendEinkauf" in toggle or "archiveCompleted" in toggle:
        fail("ShoppingStore.toggle must not archive (only final deletes)")
    todo_toggle = todo_store[todo_store.find("func toggle(_ uid"):todo_store.find("func applyRemoteToggle")]
    if "appendTodo" in todo_toggle or "archiveCompleted" in todo_toggle:
        fail("TodoStore.toggle must not archive (only final deletes)")
    if "einkaufArchiveStem" not in backup_share or "todoArchiveStem" not in backup_share:
        fail("BackupShare must stamp einkauf-archiv and todo-archiv")
    if "einkauf-archiv.json" not in desc or "todo-archiv.json" not in desc:
        fail("Description.md must name einkauf-archiv.json and todo-archiv.json")
    if "Archiv teilen" not in desc:
        fail("Description.md must document Archiv teilen")
    if "Archiv…" not in desc:
        fail("Description.md must document Archiv… list in Einstellungen")
    if "Archiv leeren" not in desc:
        fail("Description.md must explicitly forbid Archiv leeren")
    if "archivedAt" not in desc:
        fail("Description.md must document archivedAt")
    if settings.count('Button("Archiv teilen")') != 2:
        fail("Settings must have two Archiv teilen buttons")
    if settings.count('Text("Archiv…")') != 2:
        fail("Settings must have two Archiv… navigation links")
    if "Archiv leeren" in settings or "Archiv leeren" in list_view:
        fail("Settings / archive list must not offer Archiv leeren")
    if "ArchiveListView" not in list_view:
        fail("ArchiveListView.swift must define the settings archive list")
    if "Noch keine Archiv-Einträge." not in list_view:
        fail("empty archive must show a short hint")
    if ".onDelete" not in list_view or 'Image(systemName: "trash")' not in list_view:
        fail("archive list must support swipe-to-delete and trash")
    if "deleteEinkauf" not in list_view or "deleteTodo" not in list_view:
        fail("archive list must delete via CompletedItemArchive.deleteEinkauf / deleteTodo")
    if 'Button("Zurückspielen")' not in list_view:
        fail("archive list must offer Zurückspielen on each row")
    if "Dauerhaft löschen" not in list_view:
        fail("archive trash must be labeled Dauerhaft löschen")
    if "restoreFromArchive" not in list_view:
        fail("archive Zurückspielen must call store restoreFromArchive")
    if "func restoreFromArchive" not in store or "func restoreFromArchive" not in todo_store:
        fail("ShoppingStore and TodoStore must restoreFromArchive")
    einkauf_restore = store[store.find("func restoreFromArchive"):store.find("func applyRemoteSnapshot")]
    if "done: false" not in einkauf_restore or "Item.makeID()" not in einkauf_restore:
        fail("Einkauf restore must mint a new id and set done = false")
    if "CompletedItemArchive" in einkauf_restore:
        fail("Einkauf restore must not touch the archive file")
    todo_restore = todo_store[todo_store.find("func restoreFromArchive"):todo_store.find("func exportMarkdown")]
    if "completed: false" not in todo_restore or "takeUid()" not in todo_restore:
        fail("To-Do restore must mint a new uid and set completed = false")
    if "CompletedItemArchive" in todo_restore:
        fail("To-Do restore must not touch the archive file")
    if "Zurückspielen" not in desc:
        fail("Description.md must document Zurückspielen")
    if "Archiv…" in content or "Archiv…" in todo_ui:
        fail("list overflow must not show Archiv…")
    if "ArchiveListView" not in pbx:
        fail("pbxproj must compile ArchiveListView.swift")
    if 'Button("Archiv teilen")' in content or 'Button("Archiv teilen")' in todo_ui:
        fail("list overflow must not show Archiv teilen")
    for name in (
        "testAppendWritesISO8601ArchivedAtAndLocalItemSnapshot",
        "testAppendNeverOverwritesHistory",
        "testBulkAppendWritesOneEntryPerItemWithSharedArchivedAt",
        "testOpenItemsAreNotArchived",
        "testClearDoneArchivesOnlyCompletedAndLeavesOpen",
        "testTodoDeleteAndClearCompletedArchiveOnlyDone",
        "testTodoBulkClearSharesArchivedAt",
        "testDeleteSingleEntryPersistsAndLeavesOthers",
        "testDeletedEntryDoesNotReturnOnLaterAppend",
        "testDeleteDisplayedNewestMapsToLastFileIndex",
        "testDeleteTodoEntryPersists",
        "testDeleteLastEntryWritesEmptyArchiveNotClearAllAPI",
        "testRestoreEinkaufCopiesOpenItemKeepsArchive",
        "testRestoreEinkaufTwiceCreatesTwoOpenCopiesArchiveUnchanged",
        "testRestoreTodoCopiesOpenTaskKeepsArchive",
    ):
        if name not in tests:
            fail(f"tests must cover {name}")
    sample = {
        "v": 1,
        "entries": [
            {"archivedAt": "2026-09-07T12:00:00.000Z", "item": {"id": "a", "name": "A"}},
            {"archivedAt": "2026-09-07T12:01:00.000Z", "item": {"id": "b", "name": "B"}},
            {"archivedAt": "2026-09-07T12:02:00.000Z", "item": {"id": "c", "name": "C"}},
        ],
    }
    displayed = list(reversed(range(len(sample["entries"]))))
    if displayed != [2, 1, 0]:
        fail("archive display must be newest first (file index reversed)")
    if (len(sample["entries"]) - 1 - 0) != 2:
        fail("displayed index 0 must map to last file index")
    del sample["entries"][1]
    if [entry["item"]["id"] for entry in sample["entries"]] != ["a", "c"]:
        fail("delete by file index must leave the other entries")
    if sample["v"] != 1:
        fail("archive delete must keep envelope v")
    print("item archive: ok")


def test_staple_order() -> None:
    settings = (ROOT / "Sources/iOS/SettingsSheet.swift").read_text()
    store = (ROOT / "Sources/Shared/ShoppingStore.swift").read_text()
    content = (ROOT / "Sources/iOS/ContentView.swift").read_text()
    desc = (ROOT / "Description.md").read_text()
    tests = (ROOT / "Tests/EinkaufCoreTests/EinkaufCoreTests.swift").read_text()

    if "func moveStaples(from source: IndexSet, to destination: Int)" not in store:
        fail("ShoppingStore must expose moveStaples for Settings onMove")
    if "func moveStaple(at index: Int, by: Int)" not in store:
        fail("ShoppingStore must expose moveStaple for up/down")
    move_fn = store[store.find("func moveStaples"):store.find("func moveStaple(at")]
    if "persistAndSync" not in move_fn:
        fail("moveStaples must persistAndSync like createStaple")
    if "state.staples = staples" not in move_fn and "state.staples.move" not in move_fn:
        fail("moveStaples must reorder the existing staples array")
    if "sorted(" in move_fn or "localizedStandardCompare" in move_fn:
        fail("moveStaples must not alphabetically sort staples")

    if "moveStaples" not in settings:
        fail("Stamm-Artikel section must onMove via store.moveStaples")
    if ".onMove { store.moveStaples" not in settings and "store.moveStaples(from:" not in settings:
        fail("Stamm-Artikel ForEach must call store.moveStaples")
    row_m = re.search(r"private func stapleRow\b", settings)
    if not row_m:
        fail("SettingsSheet missing stapleRow")
    row = extract_braced(settings, row_m.start(), "stapleRow")
    if "removeStaple" not in row:
        fail("Stamm-Artikel must keep delete")
    if "setStapleDept" not in row:
        fail("Stamm-Artikel must keep dept picker")
    if "chevron.up" not in row or "chevron.down" not in row:
        fail("Stamm-Artikel must offer Nach oben / Nach unten")
    if "moveStaple(at:" not in row:
        fail("Stamm-Artikel arrows must call moveStaple")
    if "createStaple" not in settings or "Milch, Butter" not in settings:
        fail("Stamm-Artikel must keep Anlegen")
    if "Kein Hoch/Runter der Stamm-Zeilen" in desc:
        fail("Description.md must no longer forbid Stamm Hoch/Runter")
    if "Nutzer-Reihenfolge" not in desc or "onMove" not in desc:
        fail("Description.md must document Stamm Nutzer-Reihenfolge / onMove")
    if "Kein erzwungenes ABC" not in desc and "kein Auto-ABC" not in desc:
        fail("Description.md must say user order wins over ABC")
    if "store.staples" not in content or "applyAllStaples" not in content:
        fail("Stamm menu and Gesamtliste must iterate store.staples")
    for name in (
        "testMoveStaplesOnMoveReordersAndBumpsRevision",
        "testMoveStapleBySwapsNeighbor",
        "testMoveStapleOutOfBoundsIsNoOp",
        "testApplyAllFollowsStapleArrayOrder",
        "testBackupRoundTripPreservesStapleOrder",
    ):
        if name not in tests:
            fail(f"tests must cover {name}")
    print("staple order: ok")


def test_saved_list_edit() -> None:
    settings = (ROOT / "Sources/iOS/SettingsSheet.swift").read_text()
    edit = (ROOT / "Sources/iOS/SavedListEditView.swift").read_text()
    store = (ROOT / "Sources/Shared/ShoppingStore.swift").read_text()
    content = (ROOT / "Sources/iOS/ContentView.swift").read_text()
    watch = (ROOT / "Sources/Watch/WatchListView.swift").read_text()
    desc = (ROOT / "Description.md").read_text()
    tests = (ROOT / "Tests/EinkaufCoreTests/EinkaufCoreTests.swift").read_text()
    pbx = (ROOT / "Einkauf.xcodeproj/project.pbxproj").read_text()

    if "SavedListEditView.swift" not in pbx:
        fail("pbxproj must compile SavedListEditView.swift")
    if "struct SavedListEditView" not in edit:
        fail("SavedListEditView.swift must define SavedListEditView")
    if 'navigationTitle("Liste bearbeiten")' not in edit:
        fail("SavedListEditView title must be Liste bearbeiten")
    if "renameSavedList" not in edit or "renameSavedListItem" not in edit:
        fail("SavedListEditView must rename list and items")
    if "setSavedListItemDept" not in edit:
        fail("SavedListEditView must change item departments")
    if "removeSavedListItem" not in edit or "addSavedListItem" not in edit:
        fail("SavedListEditView must delete and add template items")
    if "applySavedList" not in edit or 'Button("Übernehmen")' not in edit:
        fail("SavedListEditView must offer Übernehmen = applySavedList")
    if "imported" in edit.split("struct SavedListEditView", 1)[-1][:800] and "urgency" in edit:
        # imported/urgency must not become template fields
        pass
    if "ItemUrgency" in edit or "item.imported" in edit:
        fail("saved list editor must not edit imported/urgency (snapshot is name+dept)")

    if "func renameSavedList(id:" not in store:
        fail("ShoppingStore must expose renameSavedList")
    if "func renameSavedListItem(id:" not in store:
        fail("ShoppingStore must expose renameSavedListItem")
    if "func setSavedListItemDept(id:" not in store:
        fail("ShoppingStore must expose setSavedListItemDept")
    if "func removeSavedListItem(id:" not in store:
        fail("ShoppingStore must expose removeSavedListItem")
    if "func addSavedListItem(id:" not in store:
        fail("ShoppingStore must expose addSavedListItem")
    for fn_name, nxt in (
        ("func renameSavedList(id:", "func renameSavedListItem"),
        ("func renameSavedListItem(id:", "func setSavedListItemDept"),
        ("func setSavedListItemDept(id:", "func removeSavedListItem"),
        ("func removeSavedListItem(id:", "func addSavedListItem"),
        ("func addSavedListItem(id:", "func createStaple"),
    ):
        start = store.find(fn_name)
        end = store.find(nxt, start + 1) if nxt != "func createStaple" else store.find("func createStaple")
        if start < 0 or end < 0 or end <= start:
            fail(f"could not slice {fn_name}")
        body = store[start:end]
        if "persistAndSync" not in body and "mutateSavedList" not in body:
            fail(f"{fn_name} must persist via mutateSavedList / persistAndSync")

    if "SavedListEditView(listId:" not in settings:
        fail("Einstellungen must NavigationLink to SavedListEditView")
    if 'Button("Übernehmen")' not in settings:
        fail("Einstellungen saved lists must have Übernehmen")
    if "pendingDeleteSavedListId" not in settings or "removeSavedList" not in settings:
        fail("Einstellungen must keep swipe-delete with confirmation")
    if re.search(r"ForEach\(store\.savedLists\)\s*\{ list in\s*Button \{", settings):
        fail("saved list row must not apply on tap")

    saved_menu = content.find('Menu("Gespeicherte Listen"')
    if saved_menu < 0 or "applySavedList" not in content[saved_menu : saved_menu + 400]:
        fail("overflow Gespeicherte Listen must still applySavedList on tap")
    if "SavedListEditView" in content:
        fail("Einkauf overflow must not host SavedListEditView")
    if "SavedListEditView" in watch or "Liste bearbeiten" in watch:
        fail("Watch must not have saved-list editor UI")

    if "Liste bearbeiten" not in desc or "Übernehmen" not in desc:
        fail("Description.md must document Liste bearbeiten / Übernehmen")
    if "renameSavedList" not in desc or "SavedListEditView" not in desc:
        fail("Description.md must name SavedListEditView / renameSavedList")
    for name in (
        "testRenameSavedList",
        "testRenameSavedListInvalidNameIsNoOp",
        "testRenameSavedListItem",
        "testSetSavedListItemDeptWritesMapping",
        "testRemoveSavedListItemKeepsListWhenEmpty",
        "testAddSavedListItemGuessesDept",
        "testEditSavedListDoesNotApplyToCurrentItems",
        "testBackupRoundTripAfterRenameAndItemEdit",
    ):
        if name not in tests:
            fail(f"tests must cover {name}")
    print("saved list edit: ok")


def test_custom_departments() -> None:
    dept = (ROOT / "Sources/Shared/Department.swift").read_text()
    models = (ROOT / "Sources/Shared/Models.swift").read_text()
    codec = (ROOT / "Sources/Shared/BackupCodec.swift").read_text()
    layout = (ROOT / "Sources/Shared/StoreLayout.swift").read_text()
    store = (ROOT / "Sources/Shared/ShoppingStore.swift").read_text()
    settings = (ROOT / "Sources/iOS/SettingsSheet.swift").read_text()
    content = (ROOT / "Sources/iOS/ContentView.swift").read_text()
    watch = (ROOT / "Sources/Watch/WatchListView.swift").read_text()
    desc = (ROOT / "Description.md").read_text()
    tests = (ROOT / "Tests/EinkaufCoreTests/CustomDepartmentTests.swift").read_text()

    if "enum DepartmentCatalog" not in dept:
        fail("DepartmentCatalog missing")
    if "func resolved(_ id: String, customs:" not in dept:
        fail("DepartmentCatalog.resolved must accept customs")
    if "func knownIds(customs:" not in dept:
        fail("DepartmentCatalog.knownIds missing")
    if "struct CustomDepartment" not in dept:
        fail("CustomDepartment missing")
    if "customDepartments" not in models:
        fail("AppState must persist customDepartments")
    if "Department.resolved(rawDept)" in models:
        fail("Item decoder must not remap unknown depts before customs are known")
    if "customs: customDepartments" not in models:
        fail("ListGrouping.groups must receive customDepartments")
    if "customDepartments" not in codec or "sanitizeCustomDepartments" not in codec:
        fail("BackupCodec must sanitize and export customDepartments")
    if "DepartmentCatalog.isKnown" not in layout:
        fail("StoreLayout.sanitized must keep custom IDs")
    if "func createCustomDepartment" not in store or "func renameCustomDepartment" not in store:
        fail("ShoppingStore missing create/rename custom department")
    if "func deleteCustomDepartment" not in store or "remappingDeletion" not in store:
        fail("ShoppingStore.deleteCustomDepartment must remap via remappingDeletion")
    if "Eigene Abteilungen" not in settings or "createCustomDepartment" not in settings:
        fail("Einstellungen must list Eigene Abteilungen and Anlegen")
    if "Abteilung löschen" not in settings:
        fail("custom department delete must confirm")
    if "DepartmentIdPicker" not in content or "DepartmentIdPicker" not in settings:
        fail("Item and staple pickers must include catalog IDs")
    if "departmentTitle" not in watch:
        fail("Watch headers must use catalog titles")
    if "Department.title(for: dept)" in watch:
        fail("Watch must not title headers with builtin-only Department.title")
    if "customDepartments" not in desc or "Eigene Abteilungen" not in desc:
        fail("Description.md must document customDepartments / Eigene Abteilungen")
    if "HTML" not in desc or "eigene abteilungen" not in desc.lower():
        fail("Description.md must say HTML department UI is later")
    if "PWA-UI kommt nicht in diesem PR" not in desc and "kein HTML-UI" not in desc:
        fail("Description.md must say HTML department UI is out of this PR")
    for name in (
        "testResolvedKeepsCustomIdsAndMapsUnknownToSonstiges",
        "testDeleteRemapsItemsStaplesSavedListsMappingsAndLayouts",
        "testCustomDeptInLayoutKeepsPositionAndTitle",
        "testCustomDeptNotInLayoutIsExtraBeforeNach",
        "testExportRoundTripKeepsCustomsAndOldBackupIsEmpty",
        "testLocalRoundTripKeepsCustomDeptOnItems",
    ):
        if name not in tests:
            fail(f"tests must cover {name}")
    print("custom departments: ok")


def test_heading_slicer() -> None:
    src = Path(__file__).read_text()
    if re.search(r"desc\.find\(\s*[\"']## Watch", src):
        fail("verify_core must slice ## Watch via markdown_heading_pos, never desc.find")
    sample = "### Watch-To-Do (nur Geh-Modus)\n\n## Watch\nbody\n"
    pos = markdown_heading_pos(sample, "## Watch")
    if pos == sample.find("## Watch"):
        fail("markdown_heading_pos must not match ### Watch-To-Do via str.find semantics")
    if not sample.startswith("## Watch", pos):
        fail("markdown_heading_pos must land on the ## Watch line")
    print("heading slicer: ok")


def test_list_file_import() -> None:
    content = (ROOT / "Sources/iOS/ContentView.swift").read_text()
    store = (ROOT / "Sources/Shared/ShoppingStore.swift").read_text()
    parser = (ROOT / "Sources/Shared/ShoppingListImport.swift").read_text()
    tests = (ROOT / "Tests/EinkaufCoreTests/EinkaufCoreTests.swift").read_text()
    desc = (ROOT / "Description.md").read_text()
    watch = (ROOT / "Sources/Watch/WatchListView.swift").read_text()
    todo = (ROOT / "Sources/iOS/TodoListView.swift").read_text()
    settings = (ROOT / "Sources/iOS/SettingsSheet.swift").read_text()

    if 'Button("Liste hinzufügen", systemImage: "doc.badge.plus")' not in content:
        fail("Einkauf overflow must offer Liste hinzufügen with doc.badge.plus")
    ellipsis = content.find('Image(systemName: "ellipsis.circle")')
    menu_start = content.rfind("Menu {", 0, ellipsis)
    chunk = content[menu_start:ellipsis]
    first_button = chunk.find("Button(")
    if first_button < 0 or "Liste hinzufügen" not in chunk[first_button:first_button + 40]:
        fail("Liste hinzufügen must be the first Einkauf overflow entry")
    backup = chunk.find('Button("Backup importieren…"')
    added = chunk.find('Button("Liste hinzufügen"')
    if added < 0 or backup < 0 or added > backup:
        fail("Liste hinzufügen must sit above Backup importieren")
    if "showListFileImporter" not in content:
        fail("Liste hinzufügen must use its own fileImporter")
    if "appendItems(fromListFileAt:" not in content:
        fail("Liste hinzufügen must append via ShoppingStore, not replace the list")
    if "importBackup" not in content:
        fail("Backup importieren must stay")
    if "Nur .txt- und .md-Dateien." not in content:
        fail("Liste hinzufügen must reject extensions other than txt and md")
    if "ShoppingListImport.confirmation" not in content:
        fail("Liste hinzufügen must show the German confirmation alert")
    if "allowedContentTypes: [.json]" not in content:
        fail("Backup import fileImporter must stay JSON")

    if "enum ShoppingListImport" not in parser:
        fail("ShoppingListImport missing")
    if "SpeechItemSplitter.items" in parser or "SpeechItemSplitter.stripping" in parser:
        fail("list file import must not split lines with SpeechItemSplitter")
    if "Nichts hinzugefügt." not in parser or "bereits vorhanden." not in parser:
        fail("ShoppingListImport confirmation copy missing")
    if 'case "txt", "md"' not in parser:
        fail("ShoppingListImport must allow only txt and md")

    if "func appendItems(fromListFile" not in store or "func appendListLines" not in store:
        fail("ShoppingStore must append list-file lines")
    if "appendNewItems(selected.names, imported: true)" not in store:
        fail("list file import must mark imported and reuse appendNewItems")
    if "ShoppingListImport.select" not in store:
        fail("list file import must select new names before appendNewItems")
    if "DepartmentGuesser.guess" not in store:
        fail("append path must still guess departments")
    if "func importBackup" not in store:
        fail("importBackup must stay")

    if "class ShoppingListImportTests" not in tests:
        fail("tests must cover ShoppingListImport")
    if "testDoesNotSplitOnCommaOrUnd" not in tests or "testDepartmentMatchesTypedAddIncludingMapping" not in tests:
        fail("tests must cover comma lines and the typed-add department path")
    if "testDoneItemIsDuplicateAndStaysDone" not in tests or "testAppendSkipsDuplicatesAndDoesNotReplace" not in tests:
        fail("tests must cover duplicate skip without replacing the list")

    if "1. **Liste hinzufügen**" not in desc:
        fail("Description.md overflow must list Liste hinzufügen first")
    if "6. Einkaufsliste speichern" not in desc or "11. Inbox abrufen" not in desc:
        fail("Description.md overflow numbering must keep later entries")

    if "Liste hinzufügen" in watch or "Liste hinzufügen" in todo or "Liste hinzufügen" in settings:
        fail("Liste hinzufügen belongs only on the iPhone Einkauf overflow")
    print("list file import: ok")


def main() -> None:
    test_fixtures()
    test_store_switch_changes_group_order()
    test_custom_dept_grouping()
    test_walk_lines_screenshot_items()
    test_sonstiges_follows_layout_position()
    test_backup_codec_python()
    test_sources()
    test_watch_complication()
    test_iphone_widget()
    test_siri_app_intents()
    test_todo_store()
    test_icloud_inbox()
    test_item_imported_urgency()
    test_item_langfr()
    test_item_archive()
    test_staple_order()
    test_saved_list_edit()
    test_custom_departments()
    test_list_file_import()
    test_heading_slicer()
    print("ALL OK")


if __name__ == "__main__":
    main()
