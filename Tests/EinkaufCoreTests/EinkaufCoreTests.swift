import XCTest
@testable import EinkaufCore

final class BackupCodecTests: XCTestCase {
    func testFixtureIsBackupAndKeepsItems() throws {
        let data = try loadFixture("einkauf-backup.json")
        let state = try BackupCodec.decode(data)
        XCTAssertEqual(state.currentStoreId, "edeka")
        XCTAssertEqual(state.items.count, 14)
        XCTAssertEqual(state.staples.count, 3)
        XCTAssertTrue(state.savedLists.isEmpty)
        XCTAssertTrue(state.stores.contains(where: { $0.id == "rewe" }))
        XCTAssertEqual(state.items.first(where: { $0.id == "i014unk" })?.dept, "sonstiges")
    }

    func testMissingStaplesIsFine() throws {
        let data = try loadFixture("einkauf-backup-ohne-staples.json")
        let state = try BackupCodec.decode(data)
        XCTAssertTrue(state.staples.isEmpty)
        XCTAssertTrue(state.savedLists.isEmpty)
        XCTAssertEqual(state.currentStoreId, "aldi")
        XCTAssertEqual(state.items.count, 3)
        XCTAssertEqual(state.walkMode, false)
    }

    func testUnknownFieldsIgnored() throws {
        let json = """
        {"kind":"einkauf-backup","v":1,"currentStoreId":"edeka","future":{"x":1},"stores":[],"items":[{"id":"a","name":"Milch","dept":"kuehlung","done":false,"added":1,"ord":1,"nope":true}]}
        """
        let state = try BackupCodec.decode(Data(json.utf8))
        XCTAssertEqual(state.items.count, 1)
        XCTAssertEqual(state.items[0].name, "Milch")
        XCTAssertFalse(state.items[0].imported)
        XCTAssertEqual(state.items[0].urgency, .normal)
        XCTAssertFalse(state.items[0].langfr)
    }

    func testMissingImportedAndUrgencyDefault() throws {
        let json = """
        {"kind":"einkauf-backup","v":1,"currentStoreId":"edeka","stores":[],"items":[{"id":"a","name":"Milch","dept":"kuehlung","done":false,"added":1,"ord":1}]}
        """
        let state = try BackupCodec.decode(Data(json.utf8))
        XCTAssertEqual(state.items.count, 1)
        XCTAssertFalse(state.items[0].imported)
        XCTAssertEqual(state.items[0].urgency, .normal)
        XCTAssertFalse(state.items[0].langfr)
    }

    func testUnknownUrgencyIsNormal() throws {
        let json = """
        {"kind":"einkauf-backup","v":1,"currentStoreId":"edeka","stores":[],"items":[{"id":"a","name":"Milch","dept":"kuehlung","done":false,"added":1,"ord":1,"imported":true,"urgency":"soon"}]}
        """
        let state = try BackupCodec.decode(Data(json.utf8))
        XCTAssertTrue(state.items[0].imported)
        XCTAssertEqual(state.items[0].urgency, .normal)
    }

    func testExportRoundTripPreservesImportedAndUrgency() throws {
        var original = AppState.seed
        original.items = [
            Item(id: "i1", name: "Milch", dept: "kuehlung", done: false, added: 1, ord: 1, imported: true, urgency: .urgent, langfr: true),
            Item(id: "i2", name: "Äpfel", dept: "obst", done: false, added: 2, ord: 2, imported: false, urgency: .later, langfr: false)
        ]
        let exported = try BackupCodec.encodeExport(original)
        let obj = try JSONSerialization.jsonObject(with: exported) as! [String: Any]
        let rawItems = obj["items"] as! [[String: Any]]
        XCTAssertEqual(rawItems[0]["imported"] as? Bool, true)
        XCTAssertEqual(rawItems[0]["urgency"] as? String, "urgent")
        XCTAssertEqual(rawItems[0]["langfr"] as? Bool, true)
        XCTAssertEqual(rawItems[1]["imported"] as? Bool, false)
        XCTAssertEqual(rawItems[1]["urgency"] as? String, "later")
        XCTAssertEqual(rawItems[1]["langfr"] as? Bool, false)
        XCTAssertNil(rawItems[0]["doneChangedAt"])
        let again = try BackupCodec.decode(exported)
        XCTAssertEqual(again.items.map(\.imported), [true, false])
        XCTAssertEqual(again.items.map(\.urgency), [.urgent, .later])
        XCTAssertEqual(again.items.map(\.langfr), [true, false])
    }

    func testLocalEncodeWritesImportedAndUrgency() throws {
        var state = AppState.seed
        state.items = [
            Item(id: "i1", name: "Butter", dept: "kuehlung", done: false, added: 1, ord: 1, imported: true, urgency: .later, langfr: true)
        ]
        let data = try BackupCodec.encodeLocal(state)
        let again = try BackupCodec.decodeLocal(data)
        XCTAssertEqual(again.items[0].imported, true)
        XCTAssertEqual(again.items[0].urgency, .later)
        XCTAssertTrue(again.items[0].langfr)
        let obj = try JSONSerialization.jsonObject(with: data) as! [String: Any]
        let nested = obj["state"] as! [String: Any]
        let items = nested["items"] as! [[String: Any]]
        XCTAssertEqual(items[0]["imported"] as? Bool, true)
        XCTAssertEqual(items[0]["urgency"] as? String, "later")
        XCTAssertEqual(items[0]["langfr"] as? Bool, true)
    }

    func testExportRoundTrip() throws {
        let original = try BackupCodec.decode(try loadFixture("einkauf-backup.json"))
        let exported = try BackupCodec.encodeExport(original)
        let again = try BackupCodec.decode(exported)
        XCTAssertEqual(again.currentStoreId, original.currentStoreId)
        XCTAssertEqual(again.items.map(\.id), original.items.map(\.id))
        XCTAssertEqual(again.items.map(\.done), original.items.map(\.done))
        XCTAssertEqual(again.walkMode, true)
        XCTAssertEqual(again.savedLists, original.savedLists)
        let obj = try JSONSerialization.jsonObject(with: exported) as! [String: Any]
        XCTAssertEqual(obj["kind"] as? String, "einkauf-backup")
        XCTAssertEqual(obj["walkMode"] as? Bool, true)
        XCTAssertNil(obj["listRevision"])
        XCTAssertNotNil(obj["savedLists"])
        XCTAssertNotNil(obj["mappings"])
        XCTAssertNil(obj["learnedMappings"])
        XCTAssertNil(obj["userMappings"])
        XCTAssertNil(obj["meineZuordnungen"])
    }

    func testFixtureKeepsMappingsAndExportUsesSameField() throws {
        let data = try loadFixture("einkauf-backup.json")
        let state = try BackupCodec.decode(data)
        XCTAssertEqual(state.mappings["milch"], "kuehlung")
        XCTAssertEqual(state.mappings["klopapier"], "drogerie")
        let exported = try BackupCodec.encodeExport(state)
        let obj = try JSONSerialization.jsonObject(with: exported) as! [String: Any]
        let maps = obj["mappings"] as? [String: String]
        XCTAssertEqual(maps?["milch"], "kuehlung")
        XCTAssertEqual(maps?["klopapier"], "drogerie")
        XCTAssertEqual(Set(obj.keys.filter { $0.lowercased().contains("map") }), ["mappings"])
        XCTAssertNil(obj["learnedMappings"])
        XCTAssertNil(obj["userMappings"])
        XCTAssertNil(obj["meineZuordnungen"])
        let again = try BackupCodec.decode(exported)
        XCTAssertEqual(again.mappings, state.mappings)
    }

    func testNotABackupRejected() {
        let json = Data("{\"kind\":\"einkauf-laeden\",\"stores\":[]}".utf8)
        XCTAssertThrowsError(try BackupCodec.decode(json))
    }

    private func loadFixture(_ name: String) throws -> Data {
        let url = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .appendingPathComponent("Fixtures")
            .appendingPathComponent(name)
        return try Data(contentsOf: url)
    }
}

final class PersistenceLoadGuardTests: XCTestCase {
    func testEmptyOrGarbageJSONLoadsNil() throws {
        let url = Persistence.fileURL
        let previous = try? Data(contentsOf: url)
        defer {
            if let previous {
                try? previous.write(to: url, options: .atomic)
            } else {
                try? FileManager.default.removeItem(at: url)
            }
        }
        try Data().write(to: url, options: .atomic)
        XCTAssertNil(Persistence.load())
        try Data("{not-json".utf8).write(to: url, options: .atomic)
        XCTAssertNil(Persistence.load())
        try Data(#"{"kind":"todo-local"}"#.utf8).write(to: url, options: .atomic)
        XCTAssertNil(Persistence.load())
    }
}

final class GroupingTests: XCTestCase {
    func testVorFirstNachLast() throws {
        let state = try BackupCodec.decode(try loadFixture("einkauf-backup.json"))
        let groups = state.grouped()
        XCTAssertEqual(groups.map(\.dept).first, "vor")
        XCTAssertEqual(groups.map(\.dept).last, "nach")
        XCTAssertEqual(groups.map(\.dept), ["vor", "obst", "bedienung", "brot", "kuehlung", "tiefkuehl", "trocken", "suess", "getraenke", "drogerie", "sonstiges", "nach"])
        XCTAssertEqual(groups.map(\.id), groups.map { "edeka|\($0.dept)" })
    }

    func testSortByOrdInsideDept() {
        let items = [
            Item(id: "b", name: "B", dept: "obst", done: false, added: 2, ord: 20),
            Item(id: "a", name: "A", dept: "obst", done: false, added: 1, ord: 10)
        ]
        let store = Store.seeds.first { $0.id == "edeka" }!
        let groups = ListGrouping.groups(items: items, store: store)
        XCTAssertEqual(groups.first { $0.dept == "obst" }?.items.map(\.id), ["a", "b"])
        XCTAssertEqual(groups.first { $0.dept == "obst" }?.id, "edeka|obst")
    }

    /// Erledigte stehen unter den offenen, auch wenn ihr `ord` kleiner ist. Unter sich weiter nach `ord`.
    func testCompletedItemsSortBelowOpenInsideDept() {
        let items = [
            Item(id: "done-low", name: "Milch", dept: "obst", done: true, added: 1, ord: 1),
            Item(id: "open-late", name: "Birne", dept: "obst", done: false, added: 9, ord: 50),
            Item(id: "open-early", name: "Apfel", dept: "obst", done: false, added: 3, ord: 10),
            Item(id: "done-high", name: "Käse", dept: "obst", done: true, added: 2, ord: 20)
        ]
        let store = Store.seeds.first { $0.id == "edeka" }!
        let ids = ListGrouping.groups(items: items, store: store).first { $0.dept == "obst" }?.items.map(\.id)
        XCTAssertEqual(ids, ["open-early", "open-late", "done-low", "done-high"])
    }

    func testToggleDoneDoesNotChangeOrdAndUncheckRestoresSlot() {
        var state = AppState.seed
        state.items = [
            Item(id: "a", name: "Apfel", dept: "obst", done: false, added: 1, ord: 1),
            Item(id: "c", name: "Milch", dept: "obst", done: false, added: 2, ord: 2),
            Item(id: "b", name: "Birne", dept: "obst", done: false, added: 3, ord: 3)
        ]
        let store = ShoppingStore(state: state, enableSync: false)
        store.toggle("c")
        XCTAssertEqual(store.state.items.first { $0.id == "c" }?.ord, 2)
        XCTAssertEqual(store.state.items.first { $0.id == "c" }?.done, true)
        XCTAssertEqual(store.groups.first { $0.dept == "obst" }?.items.map(\.id), ["a", "b", "c"])
        store.toggle("c")
        XCTAssertEqual(store.state.items.first { $0.id == "c" }?.ord, 2)
        XCTAssertEqual(store.state.items.first { $0.id == "c" }?.done, false)
        XCTAssertEqual(store.groups.first { $0.dept == "obst" }?.items.map(\.id), ["a", "c", "b"])
    }

    /// `nextOrd` bleibt das globale Maximum + 1. Offen sortiert der neue Artikel hinter die anderen offenen, vor Erledigte.
    func testNewOpenItemKeepsNextOrdAndSortsAboveCompleted() {
        var state = AppState.seed
        state.items = [
            Item(id: "a", name: "Apfel", dept: "obst", done: false, added: 1, ord: 1),
            Item(id: "d", name: "Alt", dept: "obst", done: true, added: 2, ord: 2)
        ]
        let store = ShoppingStore(state: state, enableSync: false)
        store.addItem("Birne")
        let birne = store.state.items.first { $0.name == "Birne" }
        XCTAssertEqual(birne?.ord, 3)
        XCTAssertEqual(birne?.dept, "obst")
        XCTAssertEqual(birne?.done, false)
        XCTAssertEqual(store.groups.first { $0.dept == "obst" }?.items.map(\.id), ["a", birne?.id, "d"])
    }

    func testAldiPutsBedienungAfterLayout() {
        let items = [
            Item(id: "1", name: "Gouda", dept: "bedienung", done: false, added: 1, ord: 1),
            Item(id: "2", name: "Äpfel", dept: "obst", done: false, added: 1, ord: 1),
            Item(id: "3", name: "Nachher", dept: "nach", done: false, added: 1, ord: 1)
        ]
        let store = Store.seeds.first { $0.id == "aldi" }!
        let ids = ListGrouping.groups(items: items, store: store).map(\.dept)
        XCTAssertEqual(ids.first, "obst")
        XCTAssertEqual(ids.last, "nach")
        XCTAssertEqual(ids, ["obst", "bedienung", "nach"])
        XCTAssertEqual(items.first { $0.id == "1" }?.dept, "bedienung")
    }

    func testSonstigesFollowsStoreLayoutPosition() {
        let items = [
            Item(id: "s", name: "AXE", dept: "sonstiges", done: false, added: 1, ord: 1),
            Item(id: "o", name: "Äpfel", dept: "obst", done: false, added: 2, ord: 1)
        ]
        let storeA = Store(id: "markt-a", name: "Markt A", layout: ["vor", "sonstiges", "obst", "nach"], builtin: false)
        let storeB = Store(id: "markt-b", name: "Markt B", layout: ["vor", "obst", "sonstiges", "nach"], builtin: false)

        let groupsA = ListGrouping.groups(items: items, store: storeA)
        XCTAssertEqual(groupsA.map(\.dept), ["sonstiges", "obst"])
        XCTAssertEqual(groupsA.first { $0.dept == "sonstiges" }?.items.map(\.id), ["s"])
        XCTAssertEqual(groupsA.first { $0.dept == "sonstiges" }?.items.map(\.dept), ["sonstiges"])
        XCTAssertEqual(groupsA.first { $0.dept == "obst" }?.items.map(\.id), ["o"])

        let groupsB = ListGrouping.groups(items: items, store: storeB)
        XCTAssertEqual(groupsB.map(\.dept), ["obst", "sonstiges"])
        XCTAssertEqual(groupsB.first { $0.dept == "sonstiges" }?.items.map(\.id), ["s"])
        XCTAssertEqual(groupsB.first { $0.dept == "sonstiges" }?.items.map(\.name), ["AXE"])
        XCTAssertEqual(groupsA.first { $0.dept == "sonstiges" }?.items, groupsB.first { $0.dept == "sonstiges" }?.items)
        XCTAssertEqual(items.first { $0.id == "s" }?.dept, "sonstiges")
        XCTAssertEqual(items.first { $0.id == "o" }?.dept, "obst")
    }

    func testDmSeedKeepsSonstigesBeforeNach() {
        let dm = Store.seeds.first { $0.id == "dm" }!
        XCTAssertEqual(dm.layout.dropLast().last, "sonstiges")
        XCTAssertEqual(StoreLayout.sanitized(dm.layout).dropLast().last, "sonstiges")
        let items = [
            Item(id: "t", name: "Toilettenpapier", dept: "drogerie", done: false, added: 1, ord: 1),
            Item(id: "a", name: "AXE", dept: "sonstiges", done: false, added: 2, ord: 1)
        ]
        XCTAssertEqual(ListGrouping.groups(items: items, store: dm).map(\.dept), ["drogerie", "sonstiges"])
    }

    func testWalkLinesEdekaSuessThenDrogerieDmReversed() {
        let items = [
            Item(id: "k", name: "Kinderschokolade", dept: "suess", done: false, added: 1, ord: 1),
            Item(id: "t", name: "Toilettenpapier", dept: "drogerie", done: false, added: 2, ord: 1),
            Item(id: "a", name: "AXE", dept: "sonstiges", done: false, added: 3, ord: 1)
        ]
        let edeka = Store.seeds.first { $0.id == "edeka" }!
        let dm = Store.seeds.first { $0.id == "dm" }!

        let edekaGroups = ListGrouping.groups(items: items, store: edeka)
        XCTAssertEqual(edekaGroups.map(\.dept), ["suess", "drogerie", "sonstiges"])
        let edekaLines = ListGrouping.walkLines(groups: edekaGroups, storeId: "edeka")
        XCTAssertEqual(edekaLines.compactMap(\.headerDept), ["suess", "drogerie", "sonstiges"])
        XCTAssertEqual(edekaLines.map(\.id), [
            "edeka|h:suess", "edeka|i:k",
            "edeka|h:drogerie", "edeka|i:t",
            "edeka|h:sonstiges", "edeka|i:a"
        ])

        let dmGroups = ListGrouping.groups(items: items, store: dm)
        XCTAssertEqual(dmGroups.map(\.dept), ["drogerie", "sonstiges", "suess"])
        XCTAssertEqual(dmGroups.first { $0.dept == "sonstiges" }?.items.map(\.id), ["a"])
        XCTAssertEqual(dmGroups.first { $0.dept == "suess" }?.items.map(\.id), ["k"])
        XCTAssertEqual(dmGroups.flatMap(\.items).first { $0.id == "k" }?.dept, "suess")
        let dmLines = ListGrouping.walkLines(groups: dmGroups, storeId: "dm")
        XCTAssertEqual(dmLines.compactMap(\.headerDept), ["drogerie", "sonstiges", "suess"])
        XCTAssertEqual(dmLines.map(\.id), [
            "dm|h:drogerie", "dm|i:t",
            "dm|h:sonstiges", "dm|i:a",
            "dm|h:suess", "dm|i:k"
        ])

        let dmRows = ListGrouping.walkListRows(groups: dmGroups, storeId: "dm")
        XCTAssertEqual(dmRows.map(\.id), [
            "dm|0|dm|h:drogerie", "dm|1|dm|i:t",
            "dm|2|dm|h:sonstiges", "dm|3|dm|i:a",
            "dm|4|dm|h:suess", "dm|5|dm|i:k"
        ])
        XCTAssertNotEqual(edekaLines.compactMap(\.headerDept).prefix(2), dmLines.compactMap(\.headerDept).prefix(2))
        XCTAssertEqual(items.first { $0.id == "k" }?.dept, "suess")
    }

    func testWalkListRowsHidingCompletedDropsDoneItemsAndEmptyHeaders() {
        let items = [
            Item(id: "k", name: "Kinderschokolade", dept: "suess", done: true, added: 1, ord: 1),
            Item(id: "t", name: "Toilettenpapier", dept: "drogerie", done: false, added: 2, ord: 1),
            Item(id: "a", name: "AXE", dept: "sonstiges", done: true, added: 3, ord: 1)
        ]
        let edeka = Store.seeds.first { $0.id == "edeka" }!
        let groups = ListGrouping.groups(items: items, store: edeka)
        XCTAssertEqual(groups.map(\.dept), ["suess", "drogerie", "sonstiges"])

        let allRows = ListGrouping.walkListRows(groups: groups, storeId: "edeka")
        XCTAssertEqual(allRows.compactMap(\.line.headerDept), ["suess", "drogerie", "sonstiges"])
        XCTAssertEqual(allRows.filter(\.line.isItem).count, 3)

        let hidden = ListGrouping.walkListRows(groups: groups, storeId: "edeka", hidingCompleted: true)
        XCTAssertEqual(hidden.compactMap(\.line.headerDept), ["drogerie"])
        XCTAssertEqual(hidden.compactMap(\.line.itemId), ["t"])
        XCTAssertEqual(groups.flatMap(\.items).filter(\.done).map(\.id), ["k", "a"])
        XCTAssertEqual(items.filter(\.done).map(\.id), ["k", "a"])
    }

    func testWalkListRowsHidingCompletedEmptyWhenAllDone() {
        let items = [
            Item(id: "k", name: "Kinderschokolade", dept: "suess", done: true, added: 1, ord: 1),
            Item(id: "t", name: "Toilettenpapier", dept: "drogerie", done: true, added: 2, ord: 1)
        ]
        let edeka = Store.seeds.first { $0.id == "edeka" }!
        let groups = ListGrouping.groups(items: items, store: edeka)
        XCTAssertFalse(groups.isEmpty)
        let hidden = ListGrouping.walkListRows(groups: groups, storeId: "edeka", hidingCompleted: true)
        XCTAssertTrue(hidden.isEmpty)
        XCTAssertEqual(ListGrouping.walkListRows(groups: groups, storeId: "edeka").filter(\.line.isItem).count, 2)
    }

    func testVisibleGroupsHidingCompletedDropsDoneItemsAndEmptyDepartments() {
        let items = [
            Item(id: "k", name: "Kinderschokolade", dept: "suess", done: true, added: 1, ord: 1),
            Item(id: "t", name: "Toilettenpapier", dept: "drogerie", done: false, added: 2, ord: 1),
            Item(id: "m", name: "Milch", dept: "kuehlung", done: false, added: 3, ord: 1),
            Item(id: "a", name: "AXE", dept: "sonstiges", done: true, added: 4, ord: 1)
        ]
        let edeka = Store.seeds.first { $0.id == "edeka" }!
        let groups = ListGrouping.groups(items: items, store: edeka)
        XCTAssertEqual(groups.map(\.dept), ["kuehlung", "suess", "drogerie", "sonstiges"])
        XCTAssertEqual(ListGrouping.visibleGroups(groups, hidingCompleted: false), groups)
        XCTAssertEqual(ListGrouping.progressLabel(groups: groups), "2/2/4")

        let hidden = ListGrouping.visibleGroups(groups, hidingCompleted: true)
        XCTAssertEqual(hidden.map(\.dept), ["kuehlung", "drogerie"])
        XCTAssertEqual(hidden.flatMap(\.items).map(\.id), ["m", "t"])
        XCTAssertTrue(hidden.flatMap(\.items).allSatisfy { !$0.done })
        XCTAssertEqual(ListGrouping.progressLabel(groups: hidden), "2/0/2")
    }

    func testVisibleGroupsHidingCompletedEmptyWhenAllDone() {
        let items = [
            Item(id: "k", name: "Kinderschokolade", dept: "suess", done: true, added: 1, ord: 1),
            Item(id: "t", name: "Toilettenpapier", dept: "drogerie", done: true, added: 2, ord: 1)
        ]
        let edeka = Store.seeds.first { $0.id == "edeka" }!
        let groups = ListGrouping.groups(items: items, store: edeka)
        XCTAssertFalse(groups.isEmpty)
        let hidden = ListGrouping.visibleGroups(groups, hidingCompleted: true)
        XCTAssertTrue(hidden.isEmpty)
        XCTAssertEqual(ListGrouping.progressLabel(groups: hidden), "0/0/0")
        XCTAssertEqual(ListGrouping.progressLabel(groups: groups), "0/2/2")
    }

    func testLangfrFilterKeepsItemsAndDropsEmptyDepartments() {
        let items = [
            Item(id: "m", name: "Milch", dept: "kuehlung", done: false, added: 1, ord: 1, langfr: true),
            Item(id: "b", name: "Brot", dept: "brot", done: true, added: 2, ord: 1, langfr: false),
            Item(id: "k", name: "Käse", dept: "kuehlung", done: false, added: 3, ord: 2, langfr: false)
        ]
        let edeka = Store.seeds.first { $0.id == "edeka" }!
        let groups = ListGrouping.groups(items: items, store: edeka)
        XCTAssertEqual(LangfrFilter.alle.next, .langfristig)
        XCTAssertEqual(LangfrFilter.langfristig.next, .kurzfristig)
        XCTAssertEqual(LangfrFilter.kurzfristig.next, .alle)
        XCTAssertEqual(LangfrFilter.alle.systemImage, "hourglass")
        XCTAssertEqual(LangfrFilter.langfristig.systemImage, "infinity")
        XCTAssertEqual(LangfrFilter.kurzfristig.systemImage, "hourglass.bottomhalf.filled")
        XCTAssertEqual(LangfrFilter.alle.symbolRotationDegrees, 90)
        XCTAssertEqual(LangfrFilter.langfristig.symbolRotationDegrees, 0)
        XCTAssertEqual(LangfrFilter.kurzfristig.symbolRotationDegrees, 0)
        XCTAssertEqual(LangfrFilter.alle.accessibilityLabel, "Alle")
        XCTAssertEqual(LangfrFilter.langfristig.accessibilityLabel, "langfristig")
        XCTAssertEqual(LangfrFilter.kurzfristig.accessibilityLabel, "kurzfristig")

        XCTAssertEqual(ListGrouping.visibleGroups(groups, hidingCompleted: false, langfr: .alle), groups)
        let long = ListGrouping.visibleGroups(groups, hidingCompleted: false, langfr: .langfristig)
        XCTAssertEqual(long.map(\.dept), ["kuehlung"])
        XCTAssertEqual(long.flatMap(\.items).map(\.id), ["m"])
        let short = ListGrouping.walkListRows(groups: groups, storeId: "edeka", hidingCompleted: true, langfr: .kurzfristig)
        XCTAssertEqual(short.compactMap(\.line.itemId), ["k"])
        XCTAssertEqual(groups.flatMap(\.items).map(\.id), ["b", "m", "k"])
    }

    /// „Liste teilen“ nutzt `visibleGroups` mit Auge und aktuellem `LangfrFilter`.
    func testShareVisibleGroupsFollowsLangfrAndEye() {
        let items = [
            Item(id: "long-open", name: "Reis", dept: "trocken", done: false, added: 1, ord: 1, langfr: true),
            Item(id: "long-done", name: "Öl", dept: "trocken", done: true, added: 2, ord: 2, langfr: true),
            Item(id: "short-open", name: "Milch", dept: "trocken", done: false, added: 3, ord: 3, langfr: false),
            Item(id: "short-done", name: "Brot", dept: "trocken", done: true, added: 4, ord: 4, langfr: false)
        ]
        let edeka = Store.seeds.first { $0.id == "edeka" }!
        let groups = ListGrouping.groups(items: items, store: edeka)

        XCTAssertEqual(
            ListGrouping.visibleGroups(groups, hidingCompleted: false, langfr: .alle).flatMap(\.items).map(\.id),
            ["long-open", "short-open", "long-done", "short-done"]
        )
        XCTAssertEqual(
            ListGrouping.visibleGroups(groups, hidingCompleted: true, langfr: .alle).flatMap(\.items).map(\.id),
            ["long-open", "short-open"]
        )
        XCTAssertEqual(
            ListGrouping.visibleGroups(groups, hidingCompleted: true, langfr: .langfristig).flatMap(\.items).map(\.id),
            ["long-open"]
        )
        XCTAssertEqual(
            ListGrouping.visibleGroups(groups, hidingCompleted: false, langfr: .langfristig).flatMap(\.items).map(\.id),
            ["long-open", "long-done"]
        )
        XCTAssertEqual(
            ListGrouping.visibleGroups(groups, hidingCompleted: true, langfr: .kurzfristig).flatMap(\.items).map(\.id),
            ["short-open"]
        )
        XCTAssertEqual(
            ListGrouping.visibleGroups(groups, hidingCompleted: false, langfr: .kurzfristig).flatMap(\.items).map(\.id),
            ["short-open", "short-done"]
        )
        XCTAssertEqual(groups.flatMap(\.items).map(\.id), ["long-open", "short-open", "long-done", "short-done"])
    }

    private func loadFixture(_ name: String) throws -> Data {
        let url = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .appendingPathComponent("Fixtures")
            .appendingPathComponent(name)
        return try Data(contentsOf: url)
    }
}

final class ListProgressTests: XCTestCase {
    func testEmptyIsZeroOverZero() {
        XCTAssertEqual(AppState.seed.openCount, 0)
        XCTAssertEqual(AppState.seed.doneCount, 0)
        XCTAssertEqual(AppState.seed.items.count, 0)
        XCTAssertEqual(AppState.seed.progressLabel, "0/0/0")
    }

    func testCountsDoneAcrossAllDepartmentsIncludingVorNach() {
        var state = AppState.seed
        state.items = [
            Item(id: "v", name: "Tasche", dept: "vor", done: true, added: 1, ord: 1),
            Item(id: "m", name: "Milch", dept: "kuehlung", done: false, added: 2, ord: 1),
            Item(id: "n", name: "Pfand", dept: "nach", done: true, added: 3, ord: 1)
        ]
        XCTAssertEqual(state.doneCount, 2)
        XCTAssertEqual(state.items.count, 3)
        XCTAssertEqual(state.progressLabel, "1/2/3")
        XCTAssertEqual(state.openCount, 1)
    }

    func testAllDone() {
        var state = AppState.seed
        state.items = [
            Item(id: "a", name: "A", dept: "obst", done: true, added: 1, ord: 1),
            Item(id: "b", name: "B", dept: "brot", done: true, added: 2, ord: 1)
        ]
        XCTAssertEqual(state.openCount, 0)
        XCTAssertEqual(state.doneCount, 2)
        XCTAssertEqual(state.progressLabel, "0/2/2")
    }
}

final class WatchTitleTests: XCTestCase {
    func testSeedShowsStoreAndProgress() {
        XCTAssertEqual(AppState.seed.watchTitle, "Edeka  Einkauf 0/0/0")
    }

    func testUpdatesWhenCurrentStoreChanges() {
        var state = AppState.seed
        state.currentStoreId = "rewe"
        XCTAssertEqual(state.watchTitle, "Rewe  Einkauf 0/0/0")
        state.currentStoreId = "aldi"
        XCTAssertEqual(state.watchTitle, "Aldi  Einkauf 0/0/0")
    }

    func testKeepsProgressLabelOnTheSameLine() {
        var state = AppState.seed
        state.items = [
            Item(id: "a", name: "A", dept: "obst", done: false, added: 1, ord: 1),
            Item(id: "b", name: "B", dept: "obst", done: false, added: 2, ord: 1),
            Item(id: "c", name: "C", dept: "obst", done: false, added: 3, ord: 1)
        ]
        XCTAssertEqual(state.watchTitle, "Edeka  Einkauf 3/0/3")
        state.items[0].done = true
        XCTAssertEqual(state.watchTitle, "Edeka  Einkauf 2/1/3")
    }

    func testTruncatesLongStoreNameSoProgressFits() {
        var state = AppState.seed
        state.stores.append(Store(id: "lang", name: "Wochenmarkt Neustadt", layout: ["vor", "sonstiges", "nach"], builtin: false))
        state.currentStoreId = "lang"
        state.items = [
            Item(id: "a", name: "A", dept: "obst", done: false, added: 1, ord: 1),
            Item(id: "b", name: "B", dept: "obst", done: false, added: 2, ord: 1),
            Item(id: "c", name: "C", dept: "obst", done: false, added: 3, ord: 1)
        ]
        XCTAssertEqual(state.watchTitle, "Woche…  Einkauf 3/0/3")
        XCTAssertTrue(state.watchTitle.hasSuffix("Einkauf \(state.progressLabel)"))
        XCTAssertLessThanOrEqual(AppState.clippedWatchStoreName(state.currentStore.name).count, AppState.watchStoreNameLimit)
    }

    func testBuiltinEigenesLayoutIsTruncated() {
        var state = AppState.seed
        state.currentStoreId = "eigenes"
        XCTAssertEqual(state.currentStore.name, "Eigenes Layout")
        XCTAssertEqual(state.watchTitle, "Eigen…  Einkauf 0/0/0")
    }

    func testRemoteSetStoreUpdatesTitleViaMerge() {
        var local = AppState.seed
        local.listRevision = 1
        local.currentStoreId = "edeka"
        var remote = AppState.seed
        remote.listRevision = 4
        remote.currentStoreId = "aldi"
        let merged = StateMerge.merge(local: local, remote: remote)
        XCTAssertEqual(merged.currentStoreId, "aldi")
        XCTAssertEqual(merged.watchTitle, "Aldi  Einkauf 0/0/0")
    }
}

final class IPhoneStoreLabelTests: XCTestCase {
    func testEmptyListIsEdekaZero() {
        XCTAssertEqual(AppState.seed.progressLabel, "0/0/0")
        for filter in LangfrFilter.allCases {
            XCTAssertEqual(AppState.seed.iphoneStoreLabel(langfr: filter), "Edeka (0/0/0)")
            XCTAssertEqual(
                AppState.seed.iphoneStoreAccessibilityValue(langfr: filter),
                "Edeka, 0 offen, 0 erledigt, 0 gesamt"
            )
        }
        XCTAssertEqual(AppState.seed.iphoneStoreLabel(langfr: .alle), "Edeka (0/0/0)")
    }

    func testEdekaSixOpenNoneDone() {
        var state = AppState.seed
        state.items = (1...6).map { n in
            Item(id: "\(n)", name: "Artikel \(n)", dept: "obst", done: false, added: Double(n), ord: Double(n))
        }
        XCTAssertEqual(state.progressLabel, "6/0/6")
        XCTAssertEqual(state.iphoneStoreLabel(langfr: .alle), "Edeka (6/0/6)")
        XCTAssertEqual(state.iphoneStoreLabel(langfr: .alle), "\(state.currentStore.name) (\(state.progressLabel))")
        XCTAssertEqual(
            state.iphoneStoreAccessibilityValue(langfr: .alle),
            "Edeka, 6 offen, 0 erledigt, 6 gesamt"
        )
        XCTAssertEqual(state.watchTitle, "Edeka  Einkauf 6/0/6")
    }

    func testCheckOffAndStoreSwitchUpdateTheSameField() {
        var state = AppState.seed
        state.items = (1...6).map { n in
            Item(id: "\(n)", name: "Artikel \(n)", dept: "obst", done: false, added: Double(n), ord: Double(n))
        }
        state.items[0].done = true
        XCTAssertEqual(state.iphoneStoreLabel(langfr: .alle), "Edeka (5/1/6)")
        state.currentStoreId = "rewe"
        XCTAssertEqual(state.iphoneStoreLabel(langfr: .alle), "Rewe (5/1/6)")
        XCTAssertEqual(
            state.iphoneStoreAccessibilityValue(langfr: .alle),
            "Rewe, 5 offen, 1 erledigt, 6 gesamt"
        )
        XCTAssertEqual(state.watchTitle, "Rewe  Einkauf 5/1/6")
        XCTAssertEqual(state.progressLabel, "5/1/6")
    }

    func testLongStoreNameStaysFullOnIPhone() {
        var state = AppState.seed
        state.stores.append(
            Store(id: "lang", name: "Wochenmarkt Neustadt", layout: ["vor", "sonstiges", "nach"], builtin: false)
        )
        state.currentStoreId = "lang"
        XCTAssertEqual(state.iphoneStoreLabel(langfr: .alle), "Wochenmarkt Neustadt (0/0/0)")
        XCTAssertEqual(state.watchTitle, "Woche…  Einkauf 0/0/0")
    }

    /// Alle = ganze Liste. Kurz nur `!langfr`, lang nur `langfr`. Erledigte zählen mit.
    func testLangfrFilterChangesStoreLabel() {
        var state = mixedLangfrState()
        XCTAssertEqual(state.progressLabel, "3/3/6")
        XCTAssertEqual(state.watchTitle, "Edeka  Einkauf 3/3/6")
        XCTAssertEqual(state.iphoneStoreLabel(langfr: .alle), "Edeka (3/3/6)")
        XCTAssertEqual(
            state.iphoneStoreAccessibilityValue(langfr: .alle),
            "Edeka, 3 offen, 3 erledigt, 6 gesamt"
        )
        XCTAssertEqual(state.iphoneStoreLabel(langfr: .kurzfristig), "Edeka (2/2/4)")
        XCTAssertEqual(
            state.iphoneStoreAccessibilityValue(langfr: .kurzfristig),
            "Edeka, 2 offen, 2 erledigt, 4 gesamt"
        )
        XCTAssertEqual(state.iphoneStoreLabel(langfr: .langfristig), "Edeka (1/1/2)")
        XCTAssertEqual(
            state.iphoneStoreAccessibilityValue(langfr: .langfristig),
            "Edeka, 1 offen, 1 erledigt, 2 gesamt"
        )
        XCTAssertEqual(state.langfrCountLabel, "2 (1)")
    }

    /// Leere Teilmenge behält den Ladennamen: `Name (0/0/0)`.
    func testEmptyLangfrSubsetKeepsStoreName() {
        var state = AppState.seed
        state.items = [
            Item(id: "l1", name: "Lang", dept: "obst", done: false, added: 1, ord: 1, langfr: true)
        ]
        XCTAssertEqual(state.iphoneStoreLabel(langfr: .kurzfristig), "Edeka (0/0/0)")
        XCTAssertEqual(
            state.iphoneStoreAccessibilityValue(langfr: .kurzfristig),
            "Edeka, 0 offen, 0 erledigt, 0 gesamt"
        )
        XCTAssertEqual(state.iphoneStoreLabel(langfr: .langfristig), "Edeka (1/0/1)")
        XCTAssertEqual(state.iphoneStoreLabel(langfr: .alle), "Edeka (1/0/1)")
        XCTAssertEqual(state.progressLabel, "1/0/1")
        XCTAssertEqual(state.watchTitle, "Edeka  Einkauf 1/0/1")
    }

    /// Das Auge blendet Erledigte nur in der Liste aus. Die Klammerzahlen bleiben:
    /// kurz weiter `2/2/4`, nicht die Augen-Sicht `2/0/2`.
    func testHideCompletedDoesNotChangeIPhoneStoreLabel() {
        let state = mixedLangfrState()
        let hideCompleted = true
        func eyeWouldShow(_ filter: LangfrFilter) -> String {
            let visible = state.items.filter { filter.matches($0) && !(hideCompleted && $0.done) }
            let done = visible.filter(\.done).count
            return "Edeka (\(visible.count - done)/\(done)/\(visible.count))"
        }
        XCTAssertEqual(eyeWouldShow(.kurzfristig), "Edeka (2/0/2)")
        XCTAssertEqual(state.iphoneStoreLabel(langfr: .kurzfristig), "Edeka (2/2/4)")
        XCTAssertNotEqual(state.iphoneStoreLabel(langfr: .kurzfristig), eyeWouldShow(.kurzfristig))
        XCTAssertEqual(
            state.iphoneStoreAccessibilityValue(langfr: .kurzfristig),
            "Edeka, 2 offen, 2 erledigt, 4 gesamt"
        )
        XCTAssertEqual(eyeWouldShow(.langfristig), "Edeka (1/0/1)")
        XCTAssertEqual(state.iphoneStoreLabel(langfr: .langfristig), "Edeka (1/1/2)")
        XCTAssertNotEqual(state.iphoneStoreLabel(langfr: .langfristig), eyeWouldShow(.langfristig))
        XCTAssertEqual(eyeWouldShow(.alle), "Edeka (3/0/3)")
        XCTAssertEqual(state.iphoneStoreLabel(langfr: .alle), "Edeka (3/3/6)")
        XCTAssertEqual(state.watchTitle, "Edeka  Einkauf 3/3/6")
        XCTAssertEqual(state.progressLabel, "3/3/6")
        XCTAssertEqual(state.langfrCountLabel, "2 (1)")
    }

    /// 4 kurz (2 offen, 2 erledigt) + 2 lang (1 offen, 1 erledigt).
    private func mixedLangfrState() -> AppState {
        var state = AppState.seed
        state.items = [
            Item(id: "k1", name: "Kurz offen 1", dept: "obst", done: false, added: 1, ord: 1, langfr: false),
            Item(id: "k2", name: "Kurz offen 2", dept: "obst", done: false, added: 2, ord: 2, langfr: false),
            Item(id: "k3", name: "Kurz erledigt 1", dept: "obst", done: true, added: 3, ord: 3, langfr: false),
            Item(id: "k4", name: "Kurz erledigt 2", dept: "obst", done: true, added: 4, ord: 4, langfr: false),
            Item(id: "l1", name: "Lang offen", dept: "obst", done: false, added: 5, ord: 5, langfr: true),
            Item(id: "l2", name: "Lang erledigt", dept: "obst", done: true, added: 6, ord: 6, langfr: true)
        ]
        return state
    }
}

final class ComplicationSnapshotTests: XCTestCase {
    func testEmptyListIsZeroOverZeroNotHidden() {
        let snap = ComplicationSnapshot.make(from: .seed)
        XCTAssertEqual(snap.progressLabel, "0/0/0")
        XCTAssertEqual(snap.storeName, ComplicationSnapshot.titleLabel)
        XCTAssertEqual(snap.storeName, "Einkauf")
        XCTAssertTrue(snap.isEmpty)
        XCTAssertEqual(snap.openCount, 0)
        XCTAssertEqual(snap.kurzfristigOpen, 0)
        XCTAssertEqual(snap.langfristigOpen, 0)
        XCTAssertEqual(snap.compactCountText, "0 (0)")
        XCTAssertEqual(snap.inlineText, "Einkauf  0 (0)")
        XCTAssertEqual(snap.accessibilityLabel, "Einkauf, 0 kurzfristig, 0 langfristig")
        XCTAssertEqual(snap.progress, 0, accuracy: 0.0001)
        XCTAssertEqual(snap.openText, "0")
        XCTAssertEqual(snap.doneText, "0")
        XCTAssertEqual(snap.totalText, "0")
    }

    func testGaugeProgressIsZeroWhenEmptyAndFractionOtherwise() {
        XCTAssertEqual(ComplicationSnapshot.make(from: .seed).progress, 0, accuracy: 0.0001)
        var state = AppState.seed
        state.items = [
            Item(id: "v", name: "Tasche", dept: "vor", done: true, added: 1, ord: 1),
            Item(id: "m", name: "Milch", dept: "kuehlung", done: false, added: 2, ord: 1),
            Item(id: "n", name: "Pfand", dept: "nach", done: true, added: 3, ord: 1)
        ]
        XCTAssertEqual(state.complicationSnapshot.progress, 2.0 / 3.0, accuracy: 0.0001)
        XCTAssertEqual(state.complicationSnapshot.openText, "1")
        XCTAssertEqual(state.complicationSnapshot.compactCountText, "1 (0)")
        XCTAssertEqual(state.complicationSnapshot.doneText, "2")
        XCTAssertEqual(state.complicationSnapshot.totalText, "3")
        state.items = [
            Item(id: "a", name: "A", dept: "obst", done: true, added: 1, ord: 1),
            Item(id: "b", name: "B", dept: "brot", done: true, added: 2, ord: 1)
        ]
        XCTAssertEqual(state.complicationSnapshot.progress, 1, accuracy: 0.0001)
        XCTAssertEqual(state.complicationSnapshot.progressLabel, "0/2/2")
        XCTAssertEqual(state.complicationSnapshot.openText, "0")
        XCTAssertEqual(state.complicationSnapshot.compactCountText, "0 (0)")
        XCTAssertEqual(state.complicationSnapshot.accessibilityLabel, "Einkauf, 0 kurzfristig, 0 langfristig")
        XCTAssertEqual(state.complicationSnapshot.doneText, "2")
        XCTAssertEqual(state.complicationSnapshot.totalText, "2")
    }

    func testProgressMatchesWatchTitleAndIncludesVorNach() {
        var state = AppState.seed
        state.items = [
            Item(id: "v", name: "Tasche", dept: "vor", done: true, added: 1, ord: 1),
            Item(id: "m", name: "Milch", dept: "kuehlung", done: false, added: 2, ord: 1),
            Item(id: "n", name: "Pfand", dept: "nach", done: true, added: 3, ord: 1)
        ]
        let snap = state.complicationSnapshot
        XCTAssertEqual(snap.progressLabel, state.progressLabel)
        XCTAssertEqual(snap.progressLabel, "1/2/3")
        XCTAssertEqual(snap.storeName, ComplicationSnapshot.titleLabel)
        XCTAssertFalse(snap.isEmpty)
        XCTAssertEqual(snap.openCount, 1)
        XCTAssertEqual(snap.compactCountText, "1 (0)")
        XCTAssertEqual(snap.inlineText, "Einkauf  1 (0)")
        XCTAssertEqual(snap.accessibilityLabel, "Einkauf, 1 kurzfristig, 0 langfristig")
        XCTAssertTrue(state.watchTitle.contains(snap.progressLabel))
        XCTAssertFalse(snap.inlineText.contains(snap.progressLabel))
    }

    func testStoreChangeDoesNotChangeComplicationTitle() {
        var state = AppState.seed
        state.currentStoreId = "rewe"
        XCTAssertEqual(ComplicationSnapshot.make(from: state).storeName, "Einkauf")
        state.currentStoreId = "eigenes"
        XCTAssertEqual(ComplicationSnapshot.make(from: state).storeName, "Einkauf")
        state.stores.append(Store(id: "lang", name: "Wochenmarkt Neustadt", layout: ["vor", "sonstiges", "nach"], builtin: false))
        state.currentStoreId = "lang"
        XCTAssertEqual(ComplicationSnapshot.make(from: state).storeName, ComplicationSnapshot.titleLabel)
        XCTAssertEqual(AppState.clippedWatchStoreName(state.currentStore.name), "Woche…")
    }

    func testPlaceholderSplitsThreeParts() {
        XCTAssertEqual(ComplicationSnapshot.placeholder.progressLabel, "5/2/7")
        XCTAssertEqual(ComplicationSnapshot.placeholder.openText, "5")
        XCTAssertEqual(ComplicationSnapshot.placeholder.compactCountText, "3 (2)")
        XCTAssertEqual(ComplicationSnapshot.placeholder.kurzfristigOpen, 3)
        XCTAssertEqual(ComplicationSnapshot.placeholder.langfristigOpen, 2)
        XCTAssertEqual(ComplicationSnapshot.placeholder.doneText, "2")
        XCTAssertEqual(ComplicationSnapshot.placeholder.totalText, "7")
        XCTAssertEqual(HomeWidgetSnapshot.placeholder.progressLabel, "5/2/7")
    }

    func testCompactCountIsOpenKurzOverLang() {
        var state = AppState.seed
        state.items = [
            Item(id: "a", name: "A", dept: "obst", done: false, added: 1, ord: 1, langfr: false),
            Item(id: "b", name: "B", dept: "obst", done: false, added: 2, ord: 1, langfr: false),
            Item(id: "c", name: "C", dept: "brot", done: false, added: 3, ord: 1, langfr: false),
            Item(id: "d", name: "D", dept: "kuehlung", done: false, added: 4, ord: 1, langfr: true),
            Item(id: "e", name: "E", dept: "kuehlung", done: false, added: 5, ord: 1, langfr: true),
            Item(id: "f", name: "F", dept: "nach", done: true, added: 6, ord: 1, langfr: false),
            Item(id: "g", name: "G", dept: "nach", done: true, added: 7, ord: 1, langfr: true)
        ]
        var snap = state.complicationSnapshot
        XCTAssertEqual(snap.progressLabel, "5/2/7")
        XCTAssertEqual(snap.compactCountText, "3 (2)")
        XCTAssertEqual(snap.inlineText, "Einkauf  3 (2)")
        XCTAssertEqual(snap.accessibilityLabel, "Einkauf, 3 kurzfristig, 2 langfristig")
        XCTAssertEqual(state.langfrCountLabel, "3 (2)")
        state.items[0].done = true
        snap = state.complicationSnapshot
        XCTAssertEqual(snap.progressLabel, "4/3/7")
        XCTAssertEqual(snap.compactCountText, "2 (2)")
        state.items[3].done = true
        snap = state.complicationSnapshot
        XCTAssertEqual(snap.compactCountText, "2 (1)")
        XCTAssertEqual(snap.inlineText, "Einkauf  2 (1)")
    }

    func testWidgetKindIsStable() {
        XCTAssertEqual(ComplicationSnapshot.widgetKind, "EinkaufProgress")
        XCTAssertEqual(ComplicationSnapshot.openURL.scheme, "einkauf")
    }
}

final class HomeWidgetSnapshotTests: XCTestCase {
    func testEmptyListsAreZeroOverZero() {
        let snap = HomeWidgetSnapshot.make(from: .seed, todo: .empty, currentListId: "")
        XCTAssertEqual(snap.einkauf.progressLabel, "0/0/0")
        XCTAssertEqual(snap.todo.progressLabel, "0/0/0")
        XCTAssertEqual(snap.progressLabel, "0/0/0")
        XCTAssertEqual(snap.todoListName, "Alle")
        XCTAssertEqual(snap.todoRowLabel, "To Do (Alle)")
        XCTAssertEqual(snap.einkaufLangfrLabel, "0 (0)")
        XCTAssertEqual(snap.compactEinkaufLine(short: false), "Einkaufsliste: 0 (0)")
        XCTAssertEqual(snap.compactEinkaufLine(short: true), "Einkauf: 0 (0)")
        XCTAssertEqual(snap.compactTodoLine, "To Do (Alle): 0/0/0")
        XCTAssertTrue(snap.accessibilityLabel.contains("leer"))
    }

    func testProgressMatchesWatchTitleAndIncludesVorNach() {
        var state = AppState.seed
        state.items = [
            Item(id: "v", name: "Tasche", dept: "vor", done: true, added: 1, ord: 1),
            Item(id: "m", name: "Milch", dept: "kuehlung", done: false, added: 2, ord: 1),
            Item(id: "n", name: "Pfand", dept: "nach", done: true, added: 3, ord: 1)
        ]
        let snap = HomeWidgetSnapshot.make(from: state)
        XCTAssertEqual(snap.progressLabel, state.progressLabel)
        XCTAssertEqual(snap.progressLabel, "1/2/3")
        XCTAssertEqual(snap.einkauf.open, 1)
        XCTAssertEqual(snap.einkauf.done, 2)
        XCTAssertEqual(snap.einkauf.total, 3)
        XCTAssertEqual(snap.einkaufLangfrLabel, "1 (0)")
        XCTAssertTrue(state.watchTitle.contains(snap.progressLabel))
        XCTAssertEqual(state.complicationSnapshot.progressLabel, snap.progressLabel)
    }

    func testSmallEinkaufCounterIsOpenKurzOverLang() {
        var state = AppState.seed
        state.items = [
            Item(id: "a", name: "A", dept: "obst", done: false, added: 1, ord: 1, langfr: false),
            Item(id: "b", name: "B", dept: "obst", done: false, added: 2, ord: 1, langfr: false),
            Item(id: "c", name: "C", dept: "brot", done: false, added: 3, ord: 1, langfr: false),
            Item(id: "d", name: "D", dept: "kuehlung", done: false, added: 4, ord: 1, langfr: true),
            Item(id: "e", name: "E", dept: "kuehlung", done: false, added: 5, ord: 1, langfr: true),
            Item(id: "f", name: "F", dept: "nach", done: true, added: 6, ord: 1, langfr: false),
            Item(id: "g", name: "G", dept: "nach", done: true, added: 7, ord: 1, langfr: true)
        ]
        let snap = HomeWidgetSnapshot.make(from: state)
        XCTAssertEqual(snap.einkaufLangfrLabel, "3 (2)")
        XCTAssertEqual(snap.compactEinkaufLine(short: true), "Einkauf: 3 (2)")
        XCTAssertEqual(snap.progressLabel, "5/2/7")
        XCTAssertEqual(snap.einkauf.open, 5)
        XCTAssertEqual(snap.einkauf.done, 2)
        XCTAssertEqual(snap.einkauf.total, 7)
        XCTAssertTrue(snap.accessibilityLabel.contains("3 kurzfristig, 2 langfristig"))
    }

    func testTodoCountsFollowCurrentListOnly() {
        let todo = TodoState(
            tasks: [
                TodoTask(uid: 1, text: "A", listId: "haus"),
                TodoTask(uid: 2, text: "B", completed: true, listId: "haus"),
                TodoTask(uid: 3, text: "C"),
                TodoTask(uid: 4, text: "D", completed: true, listId: "arbeit")
            ],
            nextUid: 5,
            lists: [
                TodoNamedList(id: "haus", name: "Haus"),
                TodoNamedList(id: "arbeit", name: "Arbeit")
            ]
        )
        let all = HomeWidgetSnapshot.make(from: .seed, todo: todo, currentListId: "")
        XCTAssertEqual(all.todo.progressLabel, "2/2/4")
        XCTAssertEqual(all.todoListName, "Alle")
        XCTAssertEqual(all.todoRowLabel, "To Do (Alle)")

        let haus = HomeWidgetSnapshot.make(from: .seed, todo: todo, currentListId: "haus")
        XCTAssertEqual(haus.todo.progressLabel, "1/1/2")
        XCTAssertEqual(haus.todoRowLabel, "To Do (Haus)")
        XCTAssertEqual(haus.compactTodoLine, "To Do (Haus): 1/1/2")

        let blank = HomeWidgetSnapshot.make(from: .seed, todo: todo, currentListId: "   ")
        XCTAssertEqual(blank.todoListName, "Alle")
        XCTAssertEqual(blank.todo.progressLabel, "2/2/4")

        let missing = HomeWidgetSnapshot.make(from: .seed, todo: todo, currentListId: "missing")
        XCTAssertEqual(missing.todo.progressLabel, "0/0/0")
        XCTAssertEqual(missing.todoListName, "Alle")
        XCTAssertEqual(missing.todoRowLabel, "To Do (Alle)")
    }

    func testWidgetKindUrlsAndColumnHeaders() {
        XCTAssertEqual(HomeWidgetSnapshot.widgetKind, "EinkaufHome")
        XCTAssertEqual(HomeWidgetSnapshot.openURL.scheme, "einkauf")
        XCTAssertEqual(HomeWidgetSnapshot.openURL, ComplicationSnapshot.openURL)
        XCTAssertEqual(HomeWidgetSnapshot.todoURL, TodoComplicationSnapshot.openURL)
        XCTAssertEqual(HomeWidgetSnapshot.todoURL.absoluteString, "einkauf://todo")
        XCTAssertEqual(HomeWidgetSnapshot.columnHeaders.0, "Offen")
        XCTAssertEqual(HomeWidgetSnapshot.columnHeaders.1, "Erledigt")
        XCTAssertEqual(HomeWidgetSnapshot.columnHeaders.2, "Gesamt")
        XCTAssertEqual(HomeWidgetSnapshot.placeholder.progressLabel, "5/2/7")
        XCTAssertEqual(HomeWidgetSnapshot.placeholder.einkaufLangfrLabel, "3 (2)")
        XCTAssertEqual(HomeWidgetSnapshot.placeholder.todoProgressLabel, "3/1/4")
        XCTAssertEqual(HomeWidgetSnapshot.placeholder.todoRowLabel, "To Do (Haus)")
    }
}

final class ListGroupingOpenItemTests: XCTestCase {
    func testOpenItemsFollowWalkOrderAndSkipDone() {
        var state = AppState.seed
        state.items = [
            Item(id: "d", name: "Seife", dept: "drogerie", done: false, added: 1, ord: 1),
            Item(id: "k", name: "Milch", dept: "kuehlung", done: false, added: 2, ord: 1),
            Item(id: "o", name: "Äpfel", dept: "obst", done: true, added: 3, ord: 1),
            Item(id: "v", name: "Tasche", dept: "vor", done: false, added: 4, ord: 1)
        ]
        let edeka = ListGrouping.openItemNames(items: state.items, store: state.currentStore, limit: 5)
        XCTAssertEqual(edeka, ["Tasche", "Milch", "Seife"])
        state.currentStoreId = "dm"
        let dm = ListGrouping.openItemNames(items: state.items, store: state.currentStore, limit: 5)
        XCTAssertEqual(dm, ["Tasche", "Seife", "Milch"])
    }

    func testOpenItemLimitAndFullStoreName() {
        var state = AppState.seed
        state.currentStoreId = "eigenes"
        state.items = (0..<8).map { i in
            Item(id: "i\(i)", name: "Artikel \(i)", dept: "sonstiges", done: false, added: Double(i), ord: Double(i))
        }
        XCTAssertEqual(state.currentStore.name, "Eigenes Layout")
        XCTAssertNotEqual(state.currentStore.name, AppState.clippedWatchStoreName(state.currentStore.name))
        let names = ListGrouping.openItemNames(items: state.items, store: state.currentStore, limit: 5)
        XCTAssertEqual(names.count, 5)
        XCTAssertEqual(names, (0..<5).map { "Artikel \($0)" })
    }
}

final class MergeTests: XCTestCase {
    func testNewerDoneWinsWithoutClobberingList() {
        var local = AppState.seed
        local.listRevision = 2
        local.items = [Item(id: "i1", name: "Milch", dept: "kuehlung", done: false, added: 1, ord: 1, doneChangedAt: 10)]
        var remote = AppState.seed
        remote.listRevision = 1
        remote.items = [Item(id: "i1", name: "Milch", dept: "kuehlung", done: true, added: 1, ord: 1, doneChangedAt: 50)]
        let merged = StateMerge.merge(local: local, remote: remote)
        XCTAssertEqual(merged.listRevision, 2)
        XCTAssertEqual(merged.items[0].done, true)
        XCTAssertEqual(merged.items[0].doneChangedAt, 50)
    }

    func testHigherListRevisionKeepsNewItems() {
        var local = AppState.seed
        local.listRevision = 1
        local.currentStoreId = "edeka"
        local.items = [Item(id: "old", name: "Alt", dept: "obst", done: false, added: 1, ord: 1)]
        var remote = AppState.seed
        remote.listRevision = 5
        remote.currentStoreId = "dm"
        remote.items = [Item(id: "new", name: "Neu", dept: "obst", done: false, added: 2, ord: 1)]
        let merged = StateMerge.merge(local: local, remote: remote)
        XCTAssertEqual(merged.items.map(\.id), ["new"])
        XCTAssertEqual(merged.currentStoreId, "dm")
        XCTAssertEqual(merged.listRevision, 5)
    }
}

final class StapleApplyTests: XCTestCase {
    func testAddsMissingStapleWithDepartment() {
        let staple = Staple(name: "Milch", dept: "kuehlung")
        let result = StapleApply.apply(staple, items: [], mappings: [:], nextOrd: 1, now: 10)
        XCTAssertEqual(result.added, 1)
        XCTAssertEqual(result.items[0].name, "Milch")
        XCTAssertEqual(result.items[0].dept, "kuehlung")
        XCTAssertEqual(result.mappings["milch"], "kuehlung")
    }

    func testReopensDoneStaple() {
        let items = [Item(id: "i1", name: "Milch", dept: "kuehlung", done: true, added: 1, ord: 1, doneChangedAt: 1)]
        let staple = Staple(name: "Milch", dept: "kuehlung")
        let result = StapleApply.apply(staple, items: items, mappings: [:], nextOrd: 2, now: 50)
        XCTAssertEqual(result.reopened, 1)
        XCTAssertEqual(result.added, 0)
        XCTAssertFalse(result.items[0].done)
        XCTAssertEqual(result.items[0].doneChangedAt, 50)
    }

    func testSkipsOpenDuplicate() {
        let items = [Item(id: "i1", name: "Milch", dept: "kuehlung", done: false, added: 1, ord: 1)]
        let result = StapleApply.apply(Staple(name: "Milch", dept: "kuehlung"), items: items, mappings: [:], nextOrd: 2)
        XCTAssertEqual(result.already, 1)
        XCTAssertEqual(result.items.count, 1)
    }

    func testApplyAllAddsAndReopens() {
        let items = [Item(id: "i1", name: "Butter", dept: "kuehlung", done: true, added: 1, ord: 1)]
        let staples = [
            Staple(name: "Butter", dept: "kuehlung"),
            Staple(name: "Klopapier", dept: "drogerie")
        ]
        let result = StapleApply.applyAll(staples, items: items, mappings: [:], nextOrd: 2, now: 9)
        XCTAssertEqual(result.reopened, 1)
        XCTAssertEqual(result.added, 1)
        XCTAssertEqual(result.items.count, 2)
        XCTAssertFalse(result.items[0].done)
        XCTAssertEqual(result.items[1].name, "Klopapier")
        XCTAssertEqual(result.items[1].dept, "drogerie")
    }
}

@MainActor
final class ShoppingStoreStapleOrderTests: XCTestCase {
    private func storeWithStaples() -> ShoppingStore {
        var seed = AppState.seed
        seed.staples = [
            Staple(name: "Milch", dept: "kuehlung"),
            Staple(name: "Butter", dept: "kuehlung"),
            Staple(name: "Klopapier", dept: "drogerie")
        ]
        return ShoppingStore(state: seed, enableSync: false)
    }

    func testMoveStaplesOnMoveReordersAndBumpsRevision() {
        let store = storeWithStaples()
        let rev = store.state.listRevision
        store.moveStaples(from: IndexSet(integer: 0), to: 3)
        XCTAssertEqual(store.staples.map(\.name), ["Butter", "Klopapier", "Milch"])
        XCTAssertEqual(store.state.listRevision, rev + 1)
    }

    func testMoveStapleBySwapsNeighbor() {
        let store = storeWithStaples()
        store.moveStaple(at: 1, by: -1)
        XCTAssertEqual(store.staples.map(\.name), ["Butter", "Milch", "Klopapier"])
        store.moveStaple(at: 1, by: 1)
        XCTAssertEqual(store.staples.map(\.name), ["Butter", "Klopapier", "Milch"])
    }

    func testMoveStapleOutOfBoundsIsNoOp() {
        let store = storeWithStaples()
        let before = store.state
        store.moveStaple(at: 0, by: -1)
        store.moveStaple(at: 2, by: 1)
        store.moveStaples(from: IndexSet(integer: 9), to: 0)
        store.moveStaples(from: IndexSet(), to: 0)
        XCTAssertEqual(store.state.staples, before.staples)
        XCTAssertEqual(store.state.listRevision, before.listRevision)
    }

    func testSameOrderMoveDoesNotBumpRevision() {
        let store = storeWithStaples()
        let rev = store.state.listRevision
        store.moveStaples(from: IndexSet(integer: 1), to: 1)
        XCTAssertEqual(store.staples.map(\.name), ["Milch", "Butter", "Klopapier"])
        XCTAssertEqual(store.state.listRevision, rev)
    }

    func testApplyAllFollowsStapleArrayOrder() {
        let store = storeWithStaples()
        store.moveStaples(from: IndexSet(integer: 2), to: 0)
        XCTAssertEqual(store.staples.map(\.name), ["Klopapier", "Milch", "Butter"])
        let result = store.applyAllStaples()
        XCTAssertEqual(result.added, 3)
        XCTAssertEqual(store.state.items.map(\.name), ["Klopapier", "Milch", "Butter"])
    }

    func testBackupRoundTripPreservesStapleOrder() throws {
        let store = storeWithStaples()
        store.moveStaples(from: IndexSet(integer: 0), to: 3)
        let data = try BackupCodec.encodeExport(store.state)
        let again = try BackupCodec.decode(data)
        XCTAssertEqual(again.staples.map(\.name), ["Butter", "Klopapier", "Milch"])
        XCTAssertEqual(again.staples.map(\.dept), ["kuehlung", "drogerie", "kuehlung"])
    }

    func testCreateStapleAppendsAtEnd() {
        let store = storeWithStaples()
        store.createStaple("Äpfel")
        XCTAssertEqual(store.staples.map(\.name), ["Milch", "Butter", "Klopapier", "Äpfel"])
    }

    func testRemoveStapleKeepsRemainingOrder() {
        let store = storeWithStaples()
        store.removeStaple(at: 1)
        XCTAssertEqual(store.staples.map(\.name), ["Milch", "Klopapier"])
    }
}

@MainActor
final class SavedListTests: XCTestCase {
    private func threeItemsOneDone() -> [Item] {
        [
            Item(id: "a", name: "Milch", dept: "kuehlung", done: false, added: 1, ord: 1),
            Item(id: "b", name: "Butter", dept: "kuehlung", done: true, added: 2, ord: 2, doneChangedAt: 2),
            Item(id: "c", name: "Grillkohle", dept: "sonstiges", done: false, added: 3, ord: 3)
        ]
    }

    func testSaveSnapshotOmitsDone() throws {
        var seed = AppState.seed
        seed.items = threeItemsOneDone()
        let store = ShoppingStore(state: seed, enableSync: false)
        XCTAssertEqual(store.saveCurrentList(name: "Grillen"), .saved)
        XCTAssertEqual(store.savedLists.count, 1)
        let list = store.savedLists[0]
        XCTAssertEqual(list.name, "Grillen")
        XCTAssertEqual(list.items.map(\.name), ["Milch", "Butter", "Grillkohle"])
        XCTAssertEqual(list.items.map(\.dept), ["kuehlung", "kuehlung", "sonstiges"])
        XCTAssertEqual(list.items.count, 3)

        let exported = try BackupCodec.encodeExport(store.state)
        let obj = try JSONSerialization.jsonObject(with: exported) as! [String: Any]
        let saved = obj["savedLists"] as! [[String: Any]]
        XCTAssertEqual(saved.count, 1)
        let items = saved[0]["items"] as! [[String: Any]]
        XCTAssertEqual(items.count, 3)
        XCTAssertTrue(items.allSatisfy { $0["done"] == nil })
        XCTAssertTrue(items.allSatisfy { $0["id"] == nil })
        XCTAssertEqual(items.map { $0["name"] as? String }, ["Milch", "Butter", "Grillkohle"])
    }

    func testApplyOnEmptyAddsAllOpen() {
        let list = SavedList(
            id: "l-grillen",
            name: "Grillen",
            items: SavedList.snapshot(from: threeItemsOneDone())
        )
        XCTAssertEqual(list.items.count, 3)
        let store = ShoppingStore(state: .seed, enableSync: false)
        XCTAssertTrue(store.state.items.isEmpty)
        let result = store.applySavedList(list)
        XCTAssertEqual(result.added, 3)
        XCTAssertEqual(result.reopened, 0)
        XCTAssertEqual(store.state.items.count, 3)
        XCTAssertTrue(store.state.items.allSatisfy { !$0.done })
        XCTAssertEqual(store.state.items.map(\.name), ["Milch", "Butter", "Grillkohle"])
    }

    func testApplyReopensDoneMatchingItem() {
        var seed = AppState.seed
        seed.items = [
            Item(id: "keep", name: "Äpfel", dept: "obst", done: false, added: 1, ord: 1),
            Item(id: "m", name: "Milch", dept: "kuehlung", done: true, added: 2, ord: 2, doneChangedAt: 2)
        ]
        let store = ShoppingStore(state: seed, enableSync: false)
        let list = SavedList(
            id: "l-grillen",
            name: "Grillen",
            items: [
                Staple(name: "Milch", dept: "kuehlung"),
                Staple(name: "Grillkohle", dept: "sonstiges")
            ]
        )
        let result = store.applySavedList(list)
        XCTAssertEqual(result.reopened, 1)
        XCTAssertEqual(result.added, 1)
        XCTAssertEqual(store.state.items.count, 3)
        XCTAssertEqual(store.state.items.first { $0.id == "keep" }?.name, "Äpfel")
        XCTAssertFalse(store.state.items.first { $0.id == "keep" }?.done ?? true)
        XCTAssertFalse(store.state.items.first { $0.id == "m" }?.done ?? true)
        XCTAssertEqual(store.state.items.first { $0.name == "Grillkohle" }?.dept, "sonstiges")
        XCTAssertFalse(store.state.items.first { $0.name == "Grillkohle" }?.done ?? true)
    }

    func testSaveThenApplyReopensDoneWithoutReplacing() {
        var seed = AppState.seed
        seed.items = threeItemsOneDone()
        let store = ShoppingStore(state: seed, enableSync: false)
        XCTAssertEqual(store.saveCurrentList(name: "Grillen"), .saved)
        let result = store.applySavedList(store.savedLists[0])
        XCTAssertEqual(result.reopened, 1)
        XCTAssertEqual(result.added, 0)
        XCTAssertEqual(result.already, 2)
        XCTAssertEqual(store.state.items.count, 3)
        XCTAssertFalse(store.state.items.first { $0.name == "Butter" }?.done ?? true)
        XCTAssertEqual(store.state.items.map(\.id), ["a", "b", "c"])
    }

    func testEmptyListDoesNotSave() {
        let store = ShoppingStore(state: .seed, enableSync: false)
        XCTAssertEqual(store.saveCurrentList(name: "Grillen"), .emptyList)
        XCTAssertTrue(store.savedLists.isEmpty)
        XCTAssertEqual(store.state.listRevision, 0)
        XCTAssertEqual(store.saveCurrentList(name: "   "), .invalidName)
    }

    func testDuplicateNamesAllowed() {
        var seed = AppState.seed
        seed.items = [Item(id: "a", name: "Milch", dept: "kuehlung", done: false, added: 1, ord: 1)]
        let store = ShoppingStore(state: seed, enableSync: false)
        XCTAssertEqual(store.saveCurrentList(name: "Grillen"), .saved)
        XCTAssertEqual(store.saveCurrentList(name: "Grillen"), .saved)
        XCTAssertEqual(store.savedLists.map(\.name), ["Grillen", "Grillen"])
        XCTAssertNotEqual(store.savedLists[0].id, store.savedLists[1].id)
    }

    func testBackupRoundTripSavedLists() throws {
        var state = AppState.seed
        state.items = threeItemsOneDone()
        state.savedLists = [
            SavedList(
                id: "l1",
                name: "Grillen",
                items: SavedList.snapshot(from: state.items)
            )
        ]
        state.staples = [Staple(name: "Milch", dept: "kuehlung")]
        let exported = try BackupCodec.encodeExport(state)
        let again = try BackupCodec.decode(exported)
        XCTAssertEqual(again.savedLists.count, 1)
        XCTAssertEqual(again.savedLists[0].id, "l1")
        XCTAssertEqual(again.savedLists[0].name, "Grillen")
        XCTAssertEqual(again.savedLists[0].items.map(\.name), ["Milch", "Butter", "Grillkohle"])
        XCTAssertEqual(again.savedLists[0].items.map(\.dept), ["kuehlung", "kuehlung", "sonstiges"])
        XCTAssertEqual(again.staples.map(\.name), ["Milch"])
        let obj = try JSONSerialization.jsonObject(with: exported) as! [String: Any]
        XCTAssertNotNil(obj["savedLists"])
        XCTAssertEqual(obj["kind"] as? String, "einkauf-backup")
    }

    func testLocalEncodeRoundTripSavedLists() throws {
        var state = AppState.seed
        state.savedLists = [
            SavedList(id: "l1", name: "Grillen", items: [Staple(name: "Milch", dept: "kuehlung")])
        ]
        state.listRevision = 4
        let data = try BackupCodec.encodeLocal(state)
        let again = try BackupCodec.decodeLocal(data)
        XCTAssertEqual(again.savedLists, state.savedLists)
        XCTAssertEqual(again.listRevision, 4)
        let json = try JSONSerialization.jsonObject(with: data) as! [String: Any]
        XCTAssertEqual(json["kind"] as? String, "einkauf-local")
        let encodedState = json["state"] as! [String: Any]
        XCTAssertNotNil(encodedState["savedLists"])
    }

    func testOldBackupHasEmptySavedLists() throws {
        let data = try loadFixture("einkauf-backup-ohne-staples.json")
        let state = try BackupCodec.decode(data)
        XCTAssertTrue(state.savedLists.isEmpty)
        XCTAssertTrue(state.staples.isEmpty)
        XCTAssertEqual(state.items.count, 3)
    }

    func testBuiltinStoresUntouchedAfterSavedListsRoundTrip() throws {
        var state = AppState.seed
        state.savedLists = [
            SavedList(id: "l1", name: "Drogerie", items: [Staple(name: "Klopapier", dept: "drogerie")])
        ]
        let exported = try BackupCodec.encodeExport(state)
        let again = try BackupCodec.decode(exported)
        XCTAssertEqual(Set(again.stores.map(\.id)), Set(Store.seeds.map(\.id)))
        XCTAssertTrue(again.stores.allSatisfy(\.builtin))
        XCTAssertEqual(again.stores.map(\.id), Store.seeds.map(\.id))
        XCTAssertEqual(again.savedLists.first?.name, "Drogerie")
        XCTAssertEqual(again.staples, [])
        XCTAssertEqual(again.currentStoreId, "edeka")
    }

    func testBackupIgnoresDoneOnSavedListItemsAndKeepsSeeds() throws {
        let json = """
        {"kind":"einkauf-backup","v":1,"currentStoreId":"edeka","stores":[],"items":[],"savedLists":[{"id":"l1","name":"Grillen","items":[{"name":"Milch","dept":"kuehlung","done":true}]}]}
        """
        let state = try BackupCodec.decode(Data(json.utf8))
        XCTAssertEqual(state.savedLists.count, 1)
        XCTAssertEqual(state.savedLists[0].name, "Grillen")
        XCTAssertEqual(state.savedLists[0].items.map(\.name), ["Milch"])
        XCTAssertEqual(state.savedLists[0].items.map(\.dept), ["kuehlung"])
        XCTAssertEqual(Set(state.stores.map(\.id)), Set(Store.seeds.map(\.id)))
        XCTAssertTrue(state.stores.allSatisfy(\.builtin))
        XCTAssertTrue(state.staples.isEmpty)
        XCTAssertEqual(state.savedLists[0].items.map(\.langfr), [false])
    }

    func testSaveSnapshotRoundTripsLangfrAndApplyWritesIt() throws {
        var seed = AppState.seed
        seed.items = [
            Item(id: "a", name: "Milch", dept: "kuehlung", done: false, added: 1, ord: 1, langfr: true),
            Item(id: "b", name: "Butter", dept: "kuehlung", done: true, added: 2, ord: 2, doneChangedAt: 2, langfr: false)
        ]
        let store = ShoppingStore(state: seed, enableSync: false)
        XCTAssertEqual(store.saveCurrentList(name: "Grillen"), .saved)
        XCTAssertEqual(store.savedLists[0].items.map(\.langfr), [true, false])

        let exported = try BackupCodec.encodeExport(store.state)
        let again = try BackupCodec.decode(exported)
        XCTAssertEqual(again.savedLists[0].items.map(\.langfr), [true, false])
        let obj = try JSONSerialization.jsonObject(with: exported) as! [String: Any]
        let saved = (obj["savedLists"] as! [[String: Any]])[0]["items"] as! [[String: Any]]
        XCTAssertEqual(saved.map { $0["langfr"] as? Bool }, [true, false])
        XCTAssertTrue(saved.allSatisfy { $0["done"] == nil })

        let empty = ShoppingStore(state: .seed, enableSync: false)
        let added = empty.applySavedList(again.savedLists[0])
        XCTAssertEqual(added.added, 2)
        XCTAssertEqual(empty.state.items.map(\.langfr), [true, false])
        XCTAssertTrue(empty.state.items.allSatisfy { !$0.done })

        empty.toggleItemLangfr(empty.state.items[0].id)
        XCTAssertFalse(empty.state.items[0].langfr)
        let updated = empty.applySavedList(again.savedLists[0])
        XCTAssertEqual(updated.langfrApplied, 1)
        XCTAssertEqual(updated.already, 1)
        XCTAssertTrue(empty.state.items[0].langfr)
        XCTAssertFalse(empty.state.items[1].langfr)
    }

    func testApplyStapleDoesNotOverwriteOpenLangfr() {
        var seed = AppState.seed
        seed.items = [Item(id: "a", name: "Milch", dept: "kuehlung", done: false, added: 1, ord: 1, langfr: true)]
        let store = ShoppingStore(state: seed, enableSync: false)
        let result = store.applyStaple(Staple(name: "Milch", dept: "kuehlung"))
        XCTAssertEqual(result.already, 1)
        XCTAssertFalse(result.didChange)
        XCTAssertTrue(store.state.items[0].langfr)
    }

    func testRemoveSavedList() {
        var seed = AppState.seed
        seed.items = [Item(id: "a", name: "Milch", dept: "kuehlung", done: false, added: 1, ord: 1)]
        let store = ShoppingStore(state: seed, enableSync: false)
        store.saveCurrentList(name: "Grillen")
        let id = store.savedLists[0].id
        store.removeSavedList(id: id)
        XCTAssertTrue(store.savedLists.isEmpty)
    }

    func testRenameSavedList() {
        let store = storeWithGrillList()
        let id = store.savedLists[0].id
        let revision = store.state.listRevision
        XCTAssertTrue(store.renameSavedList(id: id, name: "  Grillabend  "))
        XCTAssertEqual(store.savedLists[0].name, "Grillabend")
        XCTAssertEqual(store.state.listRevision, revision + 1)
        XCTAssertFalse(store.renameSavedList(id: id, name: "Grillabend"))
        XCTAssertEqual(store.state.listRevision, revision + 1)
    }

    func testRenameSavedListInvalidNameIsNoOp() {
        let store = storeWithGrillList()
        let id = store.savedLists[0].id
        let revision = store.state.listRevision
        XCTAssertFalse(store.renameSavedList(id: id, name: "   "))
        XCTAssertEqual(store.savedLists[0].name, "Grillen")
        XCTAssertEqual(store.state.listRevision, revision)
        XCTAssertFalse(store.renameSavedList(id: "missing", name: "Drogerie"))
        XCTAssertEqual(store.savedLists[0].name, "Grillen")
    }

    func testRenameSavedListTruncatesToNameMax() {
        let store = storeWithGrillList()
        let id = store.savedLists[0].id
        let long = String(repeating: "a", count: SavedList.nameMax + 8)
        XCTAssertTrue(store.renameSavedList(id: id, name: long))
        XCTAssertEqual(store.savedLists[0].name.count, SavedList.nameMax)
    }

    func testRenameSavedListItem() {
        let store = storeWithGrillList()
        let id = store.savedLists[0].id
        XCTAssertTrue(store.renameSavedListItem(id: id, at: 0, to: " Vollmilch "))
        XCTAssertEqual(store.savedLists[0].items[0].name, "Vollmilch")
        XCTAssertEqual(store.savedLists[0].items[0].dept, "kuehlung")
        XCTAssertFalse(store.renameSavedListItem(id: id, at: 0, to: "  "))
        XCTAssertEqual(store.savedLists[0].items[0].name, "Vollmilch")
        XCTAssertFalse(store.renameSavedListItem(id: id, at: 99, to: "Käse"))
        XCTAssertEqual(store.state.items.map(\.name), ["Milch", "Butter", "Grillkohle"])
    }

    func testSetSavedListItemDeptWritesMapping() {
        let store = storeWithGrillList()
        let id = store.savedLists[0].id
        XCTAssertTrue(store.setSavedListItemDept(id: id, at: 2, dept: "trocken"))
        XCTAssertEqual(store.savedLists[0].items[2].dept, "trocken")
        XCTAssertEqual(store.state.mappings[DepartmentGuesser.mappingKey("Grillkohle")], "trocken")
        XCTAssertFalse(store.setSavedListItemDept(id: id, at: 2, dept: "trocken"))
        XCTAssertFalse(store.setSavedListItemDept(id: id, at: 2, dept: "nope"))
        XCTAssertEqual(store.state.items.first { $0.name == "Grillkohle" }?.dept, "sonstiges")
    }

    func testRemoveSavedListItemKeepsListWhenEmpty() {
        let store = storeWithGrillList()
        let id = store.savedLists[0].id
        XCTAssertTrue(store.removeSavedListItem(id: id, at: 2))
        XCTAssertTrue(store.removeSavedListItem(id: id, at: 1))
        XCTAssertTrue(store.removeSavedListItem(id: id, at: 0))
        XCTAssertEqual(store.savedLists.count, 1)
        XCTAssertTrue(store.savedLists[0].items.isEmpty)
        XCTAssertFalse(store.removeSavedListItem(id: id, at: 0))
        XCTAssertEqual(store.state.items.count, 3)
    }

    func testAddSavedListItemGuessesDept() {
        let store = storeWithGrillList()
        let id = store.savedLists[0].id
        XCTAssertTrue(store.addSavedListItem(id: id, name: "  Klopapier  "))
        XCTAssertEqual(store.savedLists[0].items.last?.name, "Klopapier")
        XCTAssertEqual(store.savedLists[0].items.last?.dept, "drogerie")
        XCTAssertFalse(store.addSavedListItem(id: id, name: "  "))
        XCTAssertEqual(store.savedLists[0].items.count, 4)
        XCTAssertFalse(store.addSavedListItem(id: "missing", name: "Eier"))
    }

    func testEditSavedListDoesNotApplyToCurrentItems() {
        let store = storeWithGrillList()
        let id = store.savedLists[0].id
        let before = store.state.items
        store.renameSavedList(id: id, name: "Grillabend")
        store.renameSavedListItem(id: id, at: 0, to: "H-Milch")
        store.setSavedListItemDept(id: id, at: 1, dept: "obst")
        store.removeSavedListItem(id: id, at: 2)
        store.addSavedListItem(id: id, name: "Senf")
        XCTAssertEqual(store.state.items, before)
        XCTAssertEqual(store.savedLists[0].name, "Grillabend")
        XCTAssertEqual(store.savedLists[0].items.map(\.name), ["H-Milch", "Butter", "Senf"])
    }

    func testBackupRoundTripAfterRenameAndItemEdit() throws {
        let store = storeWithGrillList()
        let id = store.savedLists[0].id
        store.renameSavedList(id: id, name: "Grillabend")
        store.removeSavedListItem(id: id, at: 1)
        store.setSavedListItemDept(id: id, at: 1, dept: "trocken")
        let exported = try BackupCodec.encodeExport(store.state)
        let again = try BackupCodec.decode(exported)
        XCTAssertEqual(again.savedLists.count, 1)
        XCTAssertEqual(again.savedLists[0].name, "Grillabend")
        XCTAssertEqual(again.savedLists[0].items.map(\.name), ["Milch", "Grillkohle"])
        XCTAssertEqual(again.savedLists[0].items.map(\.dept), ["kuehlung", "trocken"])
    }

    private func storeWithGrillList() -> ShoppingStore {
        var seed = AppState.seed
        seed.items = threeItemsOneDone()
        let store = ShoppingStore(state: seed, enableSync: false)
        XCTAssertEqual(store.saveCurrentList(name: "Grillen"), .saved)
        return store
    }

    private func loadFixture(_ name: String) throws -> Data {
        let url = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .appendingPathComponent("Fixtures")
            .appendingPathComponent(name)
        return try Data(contentsOf: url)
    }
}

final class StoreLayoutTests: XCTestCase {
    func testVorFirstNachLastAfterSanitize() {
        let layout = StoreLayout.sanitized(["nach", "obst", "vor", "brot"])
        XCTAssertEqual(layout.first, "vor")
        XCTAssertEqual(layout.last, "nach")
        XCTAssertEqual(layout, ["vor", "obst", "brot", "nach"])
    }

    func testCannotMoveVorOrNach() {
        let start = ["vor", "obst", "brot", "nach"]
        XCTAssertEqual(StoreLayout.move(start, id: "vor", by: 1), start)
        XCTAssertEqual(StoreLayout.move(start, id: "nach", by: -1), start)
    }

    func testMoveMiddleDept() {
        let next = StoreLayout.move(["vor", "obst", "brot", "nach"], id: "brot", by: -1)
        XCTAssertEqual(next, ["vor", "brot", "obst", "nach"])
    }

    func testSonstigesIsNotLockedAndCanMove() {
        XCTAssertFalse(StoreLayout.isLocked("sonstiges"))
        let next = StoreLayout.move(["vor", "obst", "sonstiges", "nach"], id: "sonstiges", by: -1)
        XCTAssertEqual(next, ["vor", "sonstiges", "obst", "nach"])
    }

    func testAddInsertsBeforeNach() {
        let next = StoreLayout.adding("drogerie", to: ["vor", "obst", "nach"])
        XCTAssertEqual(next.last, "nach")
        XCTAssertEqual(next, ["vor", "obst", "drogerie", "nach"])
    }

    func testCannotRemoveVor() {
        let start = ["vor", "obst", "nach"]
        XCTAssertEqual(StoreLayout.removing("vor", from: start), StoreLayout.sanitized(start))
    }

    func testResetBuiltin() {
        XCTAssertEqual(
            StoreLayout.reset(storeId: "dm", current: ["vor", "obst", "nach"]),
            Store.seeds.first { $0.id == "dm" }!.layout
        )
    }

    func testResetCustomUsesEigenesDefault() {
        XCTAssertEqual(
            StoreLayout.reset(storeId: "s-custom", current: ["vor", "obst", "brot", "nach"]),
            ["vor", "sonstiges", "nach"]
        )
    }

    func testUnused() {
        let unused = StoreLayout.unused(in: ["vor", "sonstiges", "nach"])
        XCTAssertTrue(unused.contains("obst"))
        XCTAssertFalse(unused.contains("vor"))
    }

    func testMovingReordersMiddleAndKeepsVorNach() {
        let start = ["vor", "obst", "brot", "kuehlung", "nach"]
        let next = StoreLayout.moving(start, from: IndexSet(integer: 1), to: 3)
        XCTAssertEqual(next.first, "vor")
        XCTAssertEqual(next.last, "nach")
        XCTAssertEqual(next, ["vor", "brot", "obst", "kuehlung", "nach"])
    }

    func testMovingLockedIsNoOp() {
        let start = ["vor", "obst", "brot", "nach"]
        XCTAssertEqual(StoreLayout.moving(start, from: IndexSet(integer: 0), to: 2), StoreLayout.sanitized(start))
        XCTAssertEqual(StoreLayout.moving(start, from: IndexSet(integer: 3), to: 1), StoreLayout.sanitized(start))
    }

    func testMovingPastNachStillEndsWithNach() {
        let start = ["vor", "obst", "brot", "nach"]
        let next = StoreLayout.moving(start, from: IndexSet(integer: 1), to: 4)
        XCTAssertEqual(next.first, "vor")
        XCTAssertEqual(next.last, "nach")
        XCTAssertEqual(next, ["vor", "brot", "obst", "nach"])
    }
}

final class StoreCatalogTests: XCTestCase {
    func testCreateCopiesLayoutAndIsNotBuiltin() {
        let source = Store.seeds.first { $0.id == "dm" }!
        let created = StoreCatalog.create(name: "  Mein Markt  ", copying: source, id: "s-test")
        XCTAssertEqual(created?.id, "s-test")
        XCTAssertEqual(created?.name, "Mein Markt")
        XCTAssertEqual(created?.layout, source.layout)
        XCTAssertEqual(created?.builtin, false)
    }

    func testCreateRejectsEmptyAndTruncatesName() {
        let source = Store.seeds[0]
        XCTAssertNil(StoreCatalog.create(name: "   ", copying: source, id: "s1"))
        let long = String(repeating: "a", count: 80)
        XCTAssertEqual(StoreCatalog.create(name: long, copying: source, id: "s2")?.name.count, 60)
    }

    func testDeleteCustomFallsBackToEdeka() {
        let custom = Store(id: "s-x", name: "X", layout: ["vor", "nach"], builtin: false)
        let stores = Store.seeds + [custom]
        let result = StoreCatalog.delete(id: "s-x", stores: stores, currentId: "s-x")
        XCTAssertEqual(result?.currentId, "edeka")
        XCTAssertFalse(result?.stores.contains(where: { $0.id == "s-x" }) ?? true)
        XCTAssertTrue(Store.seeds.allSatisfy { seed in result?.stores.contains(where: { $0.id == seed.id }) ?? false })
    }

    func testCannotDeleteBuiltin() {
        for seed in Store.seeds {
            XCTAssertNil(StoreCatalog.delete(id: seed.id, stores: Store.seeds, currentId: seed.id), seed.id)
        }
    }

    func testEmptyStoresMergeSeeds() throws {
        let json = """
        {"kind":"einkauf-backup","v":1,"currentStoreId":"edeka","stores":[],"items":[]}
        """
        let state = try BackupCodec.decode(Data(json.utf8))
        XCTAssertEqual(Set(state.stores.map(\.id)), Set(Store.seeds.map(\.id)))
        XCTAssertTrue(state.stores.allSatisfy(\.builtin))
    }

    func testBackupRoundTripKeepsCustomStore() throws {
        var state = AppState.seed
        let custom = StoreCatalog.create(name: "Testmarkt", copying: state.currentStore, id: "s-round")!
        state.stores.append(custom)
        state.currentStoreId = custom.id
        let exported = try BackupCodec.encodeExport(state)
        let again = try BackupCodec.decode(exported)
        XCTAssertEqual(again.currentStoreId, "s-round")
        XCTAssertEqual(again.stores.first(where: { $0.id == "s-round" })?.name, "Testmarkt")
        XCTAssertTrue(Store.seeds.allSatisfy { seed in again.stores.contains(where: { $0.id == seed.id }) })
    }

    func testTwoCustomStoresIndependentLayoutsChangeGroupOrder() {
        var state = AppState.seed
        state.items = [
            Item(id: "o", name: "Äpfel", dept: "obst", done: false, added: 1, ord: 1),
            Item(id: "b", name: "Brot", dept: "brot", done: false, added: 2, ord: 1),
            Item(id: "k", name: "Milch", dept: "kuehlung", done: false, added: 3, ord: 1)
        ]
        let marktA = StoreCatalog.create(
            name: "Markt A",
            copying: Store(id: "src-a", name: "A", layout: ["vor", "obst", "brot", "kuehlung", "nach"], builtin: false),
            id: "s-a"
        )!
        let marktB = StoreCatalog.create(
            name: "Markt B",
            copying: Store(id: "src-b", name: "B", layout: ["vor", "kuehlung", "brot", "obst", "nach"], builtin: false),
            id: "s-b"
        )!
        XCTAssertEqual(marktA.layout, ["vor", "obst", "brot", "kuehlung", "nach"])
        XCTAssertEqual(marktB.layout, ["vor", "kuehlung", "brot", "obst", "nach"])
        XCTAssertNotEqual(marktA.layout, marktB.layout)

        state.stores.append(contentsOf: [marktA, marktB])
        state.currentStoreId = marktA.id
        XCTAssertEqual(state.grouped().map(\.dept), ["obst", "brot", "kuehlung"])
        XCTAssertEqual(state.grouped().map(\.id), ["s-a|obst", "s-a|brot", "s-a|kuehlung"])

        state.currentStoreId = marktB.id
        XCTAssertEqual(state.grouped().map(\.dept), ["kuehlung", "brot", "obst"])
        XCTAssertEqual(state.grouped().map(\.id), ["s-b|kuehlung", "s-b|brot", "s-b|obst"])
    }

    func testCreateCopiesSelectedStoreThenSwitchingKeepsBothLayouts() {
        var state = AppState.seed
        let rewe = Store.seeds.first { $0.id == "rewe" }!
        let dm = Store.seeds.first { $0.id == "dm" }!
        state.currentStoreId = "rewe"
        let reweKopie = StoreCatalog.create(name: "Rewe Kopie", copying: state.currentStore, id: "s-rewe-copy")!
        XCTAssertEqual(reweKopie.layout, rewe.layout)
        state.stores.append(reweKopie)

        state.currentStoreId = "dm"
        let dmKopie = StoreCatalog.create(name: "dm Kopie", copying: state.currentStore, id: "s-dm-copy")!
        XCTAssertEqual(dmKopie.layout, dm.layout)
        XCTAssertNotEqual(reweKopie.layout, dmKopie.layout)
        state.stores.append(dmKopie)

        state.items = [
            Item(id: "d", name: "Shampoo", dept: "drogerie", done: false, added: 1, ord: 1),
            Item(id: "o", name: "Äpfel", dept: "obst", done: false, added: 2, ord: 1)
        ]
        state.currentStoreId = reweKopie.id
        XCTAssertEqual(state.grouped().map(\.dept), ["obst", "drogerie"])
        state.currentStoreId = dmKopie.id
        XCTAssertEqual(state.grouped().map(\.dept), ["drogerie", "obst"])
    }
}

@MainActor
final class ShoppingStoreSetStoreTests: XCTestCase {
    /// `groups` ist @Published und folgt dem Layout nach `setStore` (enableSync: false).
    func testSetStoreRebuildsPublishedGroupsInLayoutOrder() {
        var seed = AppState.seed
        seed.items = [
            Item(id: "o", name: "Äpfel", dept: "obst", done: false, added: 1, ord: 1),
            Item(id: "k", name: "Milch", dept: "kuehlung", done: false, added: 2, ord: 1),
            Item(id: "d", name: "Seife", dept: "drogerie", done: false, added: 3, ord: 1)
        ]
        let store = ShoppingStore(state: seed, enableSync: false)
        XCTAssertEqual(store.state.currentStoreId, "edeka")
        XCTAssertEqual(store.groups.map(\.dept), ["obst", "kuehlung", "drogerie"])
        XCTAssertEqual(store.groups.map(\.id), ["edeka|obst", "edeka|kuehlung", "edeka|drogerie"])

        store.setStore("dm")
        XCTAssertEqual(store.state.currentStoreId, "dm")
        XCTAssertEqual(store.groups.map(\.dept), ["drogerie", "obst", "kuehlung"])
        XCTAssertNotEqual(store.groups.map(\.dept), ["obst", "kuehlung", "drogerie"])
        XCTAssertEqual(store.groups.map(\.id), ["dm|drogerie", "dm|obst", "dm|kuehlung"])
        XCTAssertEqual(store.walkLines.compactMap(\.headerDept), ["drogerie", "obst", "kuehlung"])
        XCTAssertEqual(store.editRows.filter(\.isHeader).map(\.id), ["dm|h:drogerie", "dm|h:obst", "dm|h:kuehlung"])
        XCTAssertGreaterThan(store.state.listRevision, seed.listRevision)

        store.setStore("edeka")
        XCTAssertEqual(store.state.currentStoreId, "edeka")
        XCTAssertEqual(store.groups.map(\.dept), ["obst", "kuehlung", "drogerie"])
        XCTAssertEqual(store.groups.map(\.id), ["edeka|obst", "edeka|kuehlung", "edeka|drogerie"])
        XCTAssertEqual(store.walkLines.compactMap(\.headerDept), ["obst", "kuehlung", "drogerie"])
        XCTAssertEqual(store.state.watchTitle, "Edeka  Einkauf 3/0/3")
        store.toggle("o")
        XCTAssertEqual(store.walkListRows.compactMap(\.line.itemId), ["o", "k", "d"])
        XCTAssertEqual(store.walkListRows(hidingCompleted: true).compactMap(\.line.itemId), ["k", "d"])
        XCTAssertEqual(store.state.watchTitle, "Edeka  Einkauf 2/1/3")
    }

    func testSetStoreWalkLinesScreenshotItemsReorder() {
        var seed = AppState.seed
        seed.items = [
            Item(id: "k", name: "Kinderschokolade", dept: "suess", done: false, added: 1, ord: 1),
            Item(id: "t", name: "Toilettenpapier", dept: "drogerie", done: false, added: 2, ord: 1),
            Item(id: "a", name: "AXE", dept: "sonstiges", done: false, added: 3, ord: 1)
        ]
        let store = ShoppingStore(state: seed, enableSync: false)
        XCTAssertEqual(store.walkLines.compactMap(\.headerDept), ["suess", "drogerie", "sonstiges"])
        store.setStore("dm")
        XCTAssertEqual(store.walkLines.compactMap(\.headerDept), ["drogerie", "sonstiges", "suess"])
        XCTAssertEqual(Array(store.walkListRows.map(\.id).prefix(2)), ["dm|0|dm|h:drogerie", "dm|1|dm|i:t"])
        XCTAssertEqual(store.groups.first { $0.dept == "sonstiges" }?.items.map(\.id), ["a"])
        XCTAssertEqual(store.state.items.first { $0.id == "k" }?.dept, "suess")
        store.setStore("edeka")
        XCTAssertEqual(store.walkLines.compactMap(\.headerDept), ["suess", "drogerie", "sonstiges"])
        XCTAssertEqual(store.groups.first { $0.dept == "suess" }?.items.map(\.id), ["k"])
        XCTAssertEqual(store.state.items.first { $0.id == "k" }?.dept, "suess")
    }

    func testSetStoreMovesSonstigesSectionWithLayoutPosition() {
        var seed = AppState.seed
        seed.stores.append(contentsOf: [
            Store(id: "markt-a", name: "Markt A", layout: ["vor", "sonstiges", "obst", "nach"], builtin: false),
            Store(id: "markt-b", name: "Markt B", layout: ["vor", "obst", "sonstiges", "nach"], builtin: false)
        ])
        seed.items = [
            Item(id: "s", name: "AXE", dept: "sonstiges", done: false, added: 1, ord: 1),
            Item(id: "o", name: "Äpfel", dept: "obst", done: false, added: 2, ord: 1)
        ]
        seed.currentStoreId = "markt-a"
        let store = ShoppingStore(state: seed, enableSync: false)
        XCTAssertEqual(store.walkLines.compactMap(\.headerDept), ["sonstiges", "obst"])
        XCTAssertEqual(store.groups.first { $0.dept == "sonstiges" }?.items.map(\.id), ["s"])
        store.setStore("markt-b")
        XCTAssertEqual(store.walkLines.compactMap(\.headerDept), ["obst", "sonstiges"])
        XCTAssertEqual(store.groups.first { $0.dept == "sonstiges" }?.items.map(\.id), ["s"])
        XCTAssertEqual(store.groups.first { $0.dept == "sonstiges" }?.items.map(\.dept), ["sonstiges"])
        XCTAssertEqual(store.state.items.first { $0.id == "s" }?.dept, "sonstiges")
        store.setStore("markt-a")
        XCTAssertEqual(store.walkLines.compactMap(\.headerDept), ["sonstiges", "obst"])
        XCTAssertEqual(store.state.items.first { $0.id == "s" }?.dept, "sonstiges")
    }
}

@MainActor
final class ShoppingStoreDeleteStoreTests: XCTestCase {
    func testDeleteCustomStoreFallsBackToEdekaAndRebuildsGroups() {
        var seed = AppState.seed
        seed.items = [
            Item(id: "o", name: "Äpfel", dept: "obst", done: false, added: 1, ord: 1),
            Item(id: "d", name: "Seife", dept: "drogerie", done: false, added: 2, ord: 1)
        ]
        let custom = Store(
            id: "s-custom",
            name: "Mein Markt",
            layout: ["vor", "drogerie", "obst", "nach"],
            builtin: false
        )
        seed.stores.append(custom)
        seed.currentStoreId = "s-custom"
        let store = ShoppingStore(state: seed, enableSync: false)
        XCTAssertEqual(store.groups.map(\.dept), ["drogerie", "obst"])
        XCTAssertEqual(
            store.state.watchTitle,
            "\(AppState.clippedWatchStoreName("Mein Markt"))  Einkauf 2/0/2"
        )

        store.deleteStore(id: "s-custom")
        XCTAssertEqual(store.state.currentStoreId, "edeka")
        XCTAssertFalse(store.stores.contains(where: { $0.id == "s-custom" }))
        XCTAssertTrue(store.stores.contains(where: { $0.id == "edeka" }))
        XCTAssertEqual(store.groups.map(\.dept), ["obst", "drogerie"])
        XCTAssertEqual(store.state.watchTitle, "Edeka  Einkauf 2/0/2")
        XCTAssertGreaterThan(store.state.listRevision, seed.listRevision)
    }

    func testDeleteNonCurrentCustomKeepsCurrentStore() {
        var seed = AppState.seed
        seed.stores.append(Store(id: "s-x", name: "X", layout: ["vor", "nach"], builtin: false))
        seed.currentStoreId = "rewe"
        let store = ShoppingStore(state: seed, enableSync: false)
        let revision = store.state.listRevision
        store.deleteStore(id: "s-x")
        XCTAssertEqual(store.state.currentStoreId, "rewe")
        XCTAssertFalse(store.stores.contains(where: { $0.id == "s-x" }))
        XCTAssertGreaterThan(store.state.listRevision, revision)
    }

    func testDeleteBuiltinIsNoOp() {
        var seed = AppState.seed
        seed.currentStoreId = "edeka"
        let store = ShoppingStore(state: seed, enableSync: false)
        let ids = store.stores.map(\.id)
        let revision = store.state.listRevision
        store.deleteStore(id: "edeka")
        store.deleteStore(id: "aldi")
        store.deleteStore(id: "rewe")
        store.deleteStore(id: "lidl")
        store.deleteStore(id: "dm")
        store.deleteStore(id: "eigenes")
        XCTAssertEqual(store.state.currentStoreId, "edeka")
        XCTAssertEqual(store.stores.map(\.id), ids)
        XCTAssertEqual(store.state.listRevision, revision)
        XCTAssertTrue(store.stores.contains(where: { $0.id == "edeka" && $0.builtin }))
    }
}

final class GuesserTests: XCTestCase {
    func testCommonItems() {
        XCTAssertEqual(DepartmentGuesser.guess("Milch"), "kuehlung")
        XCTAssertEqual(DepartmentGuesser.guess("Äpfel"), "obst")
        XCTAssertEqual(DepartmentGuesser.guess("TK-Pizza"), "tiefkuehl")
        XCTAssertEqual(DepartmentGuesser.guess("Eistee"), "getraenke")
        XCTAssertEqual(DepartmentGuesser.guess("Chips"), "suess")
        XCTAssertEqual(DepartmentGuesser.guess("Klopapier"), "drogerie")
        XCTAssertEqual(DepartmentGuesser.guess("xyzzy-unbekannt"), "sonstiges")
    }

    func testUserMappingBeatsKeyword() {
        let key = DepartmentGuesser.mappingKey("Milch")
        XCTAssertEqual(DepartmentGuesser.guess("Milch", mappings: [key: "trocken"]), "trocken")
        XCTAssertEqual(DepartmentGuesser.guess("2x Milch", mappings: [key: "getraenke"]), "getraenke")
    }

    func testUserMappingBeatsSpecialRules() {
        XCTAssertEqual(
            DepartmentGuesser.guess("TK-Pizza", mappings: [DepartmentGuesser.mappingKey("TK-Pizza"): "trocken"]),
            "trocken"
        )
        XCTAssertEqual(
            DepartmentGuesser.guess("Eistee", mappings: [DepartmentGuesser.mappingKey("Eistee"): "kuehlung"]),
            "kuehlung"
        )
        XCTAssertEqual(
            DepartmentGuesser.guess("Chips", mappings: [DepartmentGuesser.mappingKey("Chips"): "trocken"]),
            "trocken"
        )
        XCTAssertEqual(
            DepartmentGuesser.guess("Vanilleeis", mappings: [DepartmentGuesser.mappingKey("Vanilleeis"): "suess"]),
            "suess"
        )
    }

    func testUnknownMappingFallsThroughToKeyword() {
        XCTAssertEqual(DepartmentGuesser.guess("Milch", mappings: ["milch": "nope"]), "kuehlung")
    }

    func testUserMappingDoesNotChangeKeywordDictionary() {
        let before = KeywordDictionary.source["kuehlung"]
        _ = DepartmentGuesser.guess("Milch", mappings: ["milch": "trocken"])
        XCTAssertEqual(KeywordDictionary.source["kuehlung"], before)
    }
}

final class KeywordDictionaryBrowseTests: XCTestCase {
    private let german = Locale(identifier: "de")

    func testSpeziIsUnderGetraenkeTitle() {
        let groups = KeywordDictionary.groups(from: KeywordDictionary.source)
        let drinks = groups.first { $0.title == "Getränke" }
        XCTAssertEqual(drinks?.dept, "getraenke")
        XCTAssertTrue(drinks?.words.contains("spezi") == true)
    }

    func testGroupsUseDepartmentTitlesNotRawIds() {
        let titles = KeywordDictionary.groups(from: KeywordDictionary.source).map(\.title)
        XCTAssertTrue(titles.contains("Obst & Gemüse"))
        XCTAssertTrue(titles.contains("Getränke"))
        XCTAssertFalse(titles.contains("obst"))
        XCTAssertFalse(titles.contains("getraenke"))
        XCTAssertFalse(titles.contains("Vor dem Einkauf"))
        XCTAssertFalse(titles.contains("Sonstiges"))
    }

    func testDedupSkipEmptyAndGermanSort() {
        let source = [
            "getraenke": "spezi, wasser, ,spezi,Cola,  ",
            "obst": ""
        ]
        let groups = KeywordDictionary.groups(from: source)
        XCTAssertEqual(groups.map(\.title), ["Getränke"])
        XCTAssertEqual(groups[0].words, ["Cola", "spezi", "wasser"])
    }

    func testWordsSortedAndUniquePerDepartment() {
        for group in KeywordDictionary.groups(from: KeywordDictionary.source) {
            XCTAssertFalse(group.words.isEmpty)
            XCTAssertFalse(group.words.contains { $0.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty })
            let folded = group.words.map { $0.lowercased(with: german) }
            XCTAssertEqual(Set(folded).count, folded.count, group.title)
            let sorted = group.words.sorted { $0.compare($1, locale: german) == .orderedAscending }
            XCTAssertEqual(group.words, sorted, group.title)
        }
    }

    func testSearchKeepsMatchingWordsOnly() {
        let groups = KeywordDictionary.groups(from: KeywordDictionary.source, matching: "spezi")
        XCTAssertEqual(groups.map(\.title), ["Getränke"])
        XCTAssertEqual(groups[0].words, ["spezi"])
    }

    func testLearnedMappingsSearch() {
        let maps = ["milch": "kuehlung", "spezi": "getraenke", "apfel": "obst", "nope": "unknown"]
        let all = KeywordDictionary.learnedMappings(from: maps)
        XCTAssertEqual(all.map(\.key), ["apfel", "milch", "spezi"])
        XCTAssertEqual(all.map(\.dept), ["obst", "kuehlung", "getraenke"])
        let filtered = KeywordDictionary.learnedMappings(from: maps, matching: "SPEZI")
        XCTAssertEqual(filtered.map(\.key), ["spezi"])
        XCTAssertEqual(filtered.first?.dept, "getraenke")
        XCTAssertTrue(KeywordDictionary.learnedMappings(from: maps, matching: "xyz").isEmpty)
        XCTAssertTrue(KeywordDictionary.learnedMappings(from: [:]).isEmpty)
    }
}

@MainActor
final class ShoppingStoreMappingTests: XCTestCase {
    func testSetMappingWritesMappingKey() {
        let store = ShoppingStore(state: .seed, enableSync: false)
        store.setMapping("2x Milch", dept: "trocken")
        XCTAssertEqual(store.state.mappings["milch"], "trocken")
        XCTAssertNil(store.state.mappings["2x milch"])
        XCTAssertEqual(DepartmentGuesser.guess("Milch", mappings: store.state.mappings), "trocken")
        XCTAssertGreaterThan(store.state.listRevision, 0)
    }

    func testRemoveMappingDropsKey() {
        let store = ShoppingStore(state: .seed, enableSync: false)
        store.setMapping("Milch", dept: "trocken")
        XCTAssertEqual(store.state.mappings["milch"], "trocken")
        store.removeMapping("milch")
        XCTAssertNil(store.state.mappings["milch"])
        XCTAssertEqual(DepartmentGuesser.guess("Milch", mappings: store.state.mappings), "kuehlung")
    }

    func testSetMappingUnknownDeptAndEmptyAreNoOp() {
        let store = ShoppingStore(state: .seed, enableSync: false)
        store.setMapping("Milch", dept: "nope")
        store.setMapping("   ", dept: "kuehlung")
        XCTAssertTrue(store.state.mappings.isEmpty)
        XCTAssertEqual(store.state.listRevision, 0)
        store.setMapping("Milch", dept: "trocken")
        let rev = store.state.listRevision
        store.setMapping("Milch", dept: "trocken")
        XCTAssertEqual(store.state.listRevision, rev)
        store.removeMapping("missing")
        XCTAssertEqual(store.state.listRevision, rev)
        XCTAssertEqual(store.state.mappings["milch"], "trocken")
    }

    func testExportKeepsMappingsField() throws {
        let store = ShoppingStore(state: .seed, enableSync: false)
        store.setMapping("Äpfel", dept: "brot")
        let exported = try BackupCodec.encodeExport(store.state)
        let obj = try JSONSerialization.jsonObject(with: exported) as! [String: Any]
        let maps = obj["mappings"] as? [String: String]
        XCTAssertEqual(maps?[DepartmentGuesser.mappingKey("Äpfel")], "brot")
        XCTAssertNil(obj["learnedMappings"])
        XCTAssertNil(obj["userMappings"])
        XCTAssertEqual(obj["kind"] as? String, "einkauf-backup")
        let again = try BackupCodec.decode(exported)
        XCTAssertEqual(again.mappings[DepartmentGuesser.mappingKey("Äpfel")], "brot")
    }
}

final class ItemEditingTests: XCTestCase {
    func testEmptyRenameIsNoOp() {
        let item = Item(id: "i1", name: "Milch", dept: "kuehlung", done: false, added: 1, ord: 1)
        XCTAssertNil(ItemEditing.rename(item, to: "  ", mappings: [:]))
    }

    func testRenameKeepsDeptWhenSameKey() {
        let item = Item(id: "i1", name: "Milch", dept: "kuehlung", done: false, added: 1, ord: 1)
        let result = ItemEditing.rename(item, to: "Milch", mappings: [:])
        XCTAssertEqual(result?.0.dept, "kuehlung")
        XCTAssertEqual(result?.0.name, "Milch")
    }

    func testRenameGuessesDeptWhenKeyChanges() {
        let item = Item(id: "i1", name: "Milch", dept: "kuehlung", done: false, added: 1, ord: 1)
        let result = ItemEditing.rename(item, to: "Äpfel", mappings: [:])
        XCTAssertEqual(result?.0.name, "Äpfel")
        XCTAssertEqual(result?.0.dept, "obst")
        XCTAssertEqual(result?.1[DepartmentGuesser.mappingKey("Äpfel")], "obst")
    }

    func testSetDeptWritesMapping() {
        let item = Item(id: "i1", name: "Milch", dept: "kuehlung", done: false, added: 1, ord: 1)
        let result = ItemEditing.setDept(item, dept: "trocken", mappings: [:])
        XCTAssertEqual(result?.0.dept, "trocken")
        XCTAssertEqual(result?.1["milch"], "trocken")
    }

    func testMoveReordersWithinDeptOnly() {
        let items = [
            Item(id: "a", name: "A", dept: "obst", done: false, added: 1, ord: 1),
            Item(id: "b", name: "B", dept: "obst", done: false, added: 2, ord: 2),
            Item(id: "c", name: "C", dept: "brot", done: false, added: 3, ord: 1)
        ]
        let moved = ItemEditing.move(allItems: items, dept: "obst", from: IndexSet(integer: 1), to: 0)
        XCTAssertEqual(moved.filter { $0.dept == "obst" }.sorted(by: ListGrouping.sortItems).map(\.id), ["b", "a"])
        XCTAssertEqual(moved.first { $0.id == "c" }?.ord, 1)
    }

    func testFlattenedRowsHeadersThenItems() {
        let store = edeka
        let items = sampleItems
        let rows = ItemEditing.rows(items: items, store: store)
        XCTAssertEqual(rows.map(\.id), ["edeka|h:vor", "edeka|i:v", "edeka|h:obst", "edeka|i:a", "edeka|i:b", "edeka|h:brot", "edeka|i:br", "edeka|h:nach", "edeka|i:n"])
    }

    func testDropSlotBeforeItemIsThatDept() {
        let remaining: [ItemEditing.Row] = [
            .header(storeId: "edeka", dept: "obst"),
            .item(storeId: "edeka", Item(id: "a", name: "A", dept: "obst", done: false, added: 1, ord: 1)),
            .header(storeId: "edeka", dept: "brot"),
            .item(storeId: "edeka", Item(id: "br", name: "Brot", dept: "brot", done: false, added: 2, ord: 1))
        ]
        let slot = ItemEditing.dropSlot(remaining: remaining, destination: 3)
        XCTAssertEqual(slot?.dept, "brot")
        XCTAssertEqual(slot?.beforeId, "br")
    }

    func testDropSlotBeforeHeaderAppendsToPrevious() {
        let remaining: [ItemEditing.Row] = [
            .header(storeId: "edeka", dept: "obst"),
            .item(storeId: "edeka", Item(id: "a", name: "A", dept: "obst", done: false, added: 1, ord: 1)),
            .header(storeId: "edeka", dept: "brot"),
            .item(storeId: "edeka", Item(id: "br", name: "Brot", dept: "brot", done: false, added: 2, ord: 1))
        ]
        let slot = ItemEditing.dropSlot(remaining: remaining, destination: 2)
        XCTAssertEqual(slot?.dept, "obst")
        XCTAssertNil(slot?.beforeId)
    }

    func testDropSlotAtEndIsLastDept() {
        let remaining: [ItemEditing.Row] = [
            .header(storeId: "edeka", dept: "vor"),
            .item(storeId: "edeka", Item(id: "v", name: "Tasche", dept: "vor", done: false, added: 1, ord: 1)),
            .header(storeId: "edeka", dept: "nach"),
            .item(storeId: "edeka", Item(id: "n", name: "Pfand", dept: "nach", done: false, added: 2, ord: 1))
        ]
        let slot = ItemEditing.dropSlot(remaining: remaining, destination: 4)
        XCTAssertEqual(slot?.dept, "nach")
        XCTAssertNil(slot?.beforeId)
    }

    func testPostRemovalDestinationMatchesArrayMove() {
        XCTAssertEqual(ItemEditing.postRemovalDestination(from: IndexSet(integer: 4), to: 6), 5)
        XCTAssertEqual(ItemEditing.postRemovalDestination(from: IndexSet(integer: 3), to: 2), 2)
        XCTAssertEqual(ItemEditing.postRemovalDestination(from: IndexSet(integer: 3), to: 3), 3)
        // Ans Ende der Original-Liste: dest = count, nach Entfernen count - 1.
        XCTAssertEqual(ItemEditing.postRemovalDestination(from: IndexSet(integer: 1), to: 9), 8)
    }

    /// Toms Bug: Artikel aus einer früheren Abteilung ans Ende der nächsten ziehen.
    /// SwiftUI liefert dest = Index der **folgenden** Überschrift (vor Entfernen). Ohne
    /// Umrechnung zeigt derselbe Wert nach dem Entfernen auf den ersten Artikel der
    /// übernächsten Abteilung — der Artikel wechselt eine Rubrik zu weit.
    func testMoveDownToLastPlaceOfDeptDoesNotEnterNextDept() {
        let items = sampleItems
        let rows = ItemEditing.rows(items: items, store: edeka)
        XCTAssertEqual(rows.map(\.id), [
            "edeka|h:vor", "edeka|i:v",
            "edeka|h:obst", "edeka|i:a", "edeka|i:b",
            "edeka|h:brot", "edeka|i:br",
            "edeka|h:nach", "edeka|i:n"
        ])
        // Äpfel (idx 3) ans Ende von brot: Drop vor nach-Header (idx 7).
        XCTAssertEqual(rows[3].id, "edeka|i:a")
        XCTAssertEqual(rows[7].id, "edeka|h:nach")
        let result = ItemEditing.moveRows(
            allItems: items,
            store: edeka,
            from: IndexSet(integer: 3),
            to: 7,
            mappings: [:]
        )
        XCTAssertEqual(result?.items.first { $0.id == "a" }?.dept, "brot")
        XCTAssertEqual(result?.items.filter { $0.dept == "brot" }.sorted(by: ListGrouping.sortItems).map(\.id), ["br", "a"])
        XCTAssertEqual(result?.items.first { $0.id == "n" }?.dept, "nach")
        XCTAssertEqual(result?.mappings[DepartmentGuesser.mappingKey("Äpfel")], "brot")
    }

    func testMoveRowsAcrossDeptUpdatesDeptMappingAndOrder() {
        let items = sampleItems
        let rows = ItemEditing.rows(items: items, store: edeka)
        // Birne (idx 4) vor Brot (idx 6) — SwiftUI-`onMove` / Array.move: dest = 6 (vor Entfernen).
        XCTAssertEqual(rows[4].id, "edeka|i:b")
        XCTAssertEqual(rows[6].id, "edeka|i:br")
        let result = ItemEditing.moveRows(
            allItems: items,
            store: edeka,
            from: IndexSet(integer: 4),
            to: 6,
            mappings: [:]
        )
        XCTAssertEqual(result?.items.first { $0.id == "b" }?.dept, "brot")
        XCTAssertEqual(result?.mappings[DepartmentGuesser.mappingKey("Birne")], "brot")
        let brot = result!.items.filter { $0.dept == "brot" }.sorted(by: ListGrouping.sortItems).map(\.id)
        XCTAssertEqual(brot, ["b", "br"])
        XCTAssertEqual(result?.items.first { $0.id == "a" }?.dept, "obst")
    }

    func testMoveRowsIntoVorAndNach() {
        let items = sampleItems
        // Äpfel (idx 3) ans Ende von vor: vor obst-Header (idx 2); Quelle liegt danach, dest bleibt 2.
        let toVor = ItemEditing.moveRows(
            allItems: items,
            store: edeka,
            from: IndexSet(integer: 3),
            to: 2,
            mappings: [:]
        )
        XCTAssertEqual(toVor?.items.first { $0.id == "a" }?.dept, "vor")
        let vor = toVor!.items.filter { $0.dept == "vor" }.sorted(by: ListGrouping.sortItems).map(\.id)
        XCTAssertEqual(vor, ["v", "a"])

        // Tasche (idx 1) ans Ende von nach
        let rows = ItemEditing.rows(items: items, store: edeka)
        XCTAssertEqual(rows[1].id, "edeka|i:v")
        let toNach = ItemEditing.moveRows(
            allItems: items,
            store: edeka,
            from: IndexSet(integer: 1),
            to: rows.count,
            mappings: [:]
        )
        XCTAssertEqual(toNach?.items.first { $0.id == "v" }?.dept, "nach")
        let nach = toNach!.items.filter { $0.dept == "nach" }.sorted(by: ListGrouping.sortItems).map(\.id)
        XCTAssertEqual(nach, ["n", "v"])
    }

    func testMoveRowsSamePositionIsNoOp() {
        let items = sampleItems
        // Äpfel (idx 3) bleibt vor Birne (idx 4) — SwiftUI-dest vor Entfernen.
        let result = ItemEditing.moveRows(
            allItems: items,
            store: edeka,
            from: IndexSet(integer: 3),
            to: 4,
            mappings: ["äpfel": "obst"]
        )
        XCTAssertNil(result)
    }

    func testMoveRowsHeaderSourceIsNoOp() {
        let result = ItemEditing.moveRows(
            allItems: sampleItems,
            store: edeka,
            from: IndexSet(integer: 0),
            to: 4,
            mappings: [:]
        )
        XCTAssertNil(result)
    }

    func testMoveRowsWithinDeptViaFlattenedList() {
        let items = sampleItems
        // Birne (4) vor Äpfel (idx 3); nach oben, dest bleibt 3.
        let result = ItemEditing.moveRows(
            allItems: items,
            store: edeka,
            from: IndexSet(integer: 4),
            to: 3,
            mappings: [:]
        )
        let obst = result!.items.filter { $0.dept == "obst" }.sorted(by: ListGrouping.sortItems).map(\.id)
        XCTAssertEqual(obst, ["b", "a"])
        XCTAssertEqual(result?.items.first { $0.id == "b" }?.dept, "obst")
    }

    /// Offener Artikel zwischen Erledigten landet am Ende der offenen, nicht dazwischen.
    func testMoveRowsOpenItemDoesNotLandBetweenCompleted() {
        let items = [
            Item(id: "a", name: "Apfel", dept: "obst", done: false, added: 1, ord: 1),
            Item(id: "b", name: "Birne", dept: "obst", done: false, added: 2, ord: 2),
            Item(id: "m", name: "Milch", dept: "obst", done: true, added: 3, ord: 3),
            Item(id: "k", name: "Käse", dept: "obst", done: true, added: 4, ord: 4)
        ]
        let rows = ItemEditing.rows(items: items, store: edeka)
        XCTAssertEqual(rows.map(\.id), ["edeka|h:obst", "edeka|i:a", "edeka|i:b", "edeka|i:m", "edeka|i:k"])
        // Apfel (1) zwischen Milch und Käse: SwiftUI-dest = Käse (idx 4).
        let result = ItemEditing.moveRows(
            allItems: items,
            store: edeka,
            from: IndexSet(integer: 1),
            to: 4,
            mappings: [:]
        )
        XCTAssertEqual(
            ItemEditing.displayStructure(items: result!.items, store: edeka),
            [ItemEditing.DeptIDs(dept: "obst", ids: ["b", "a", "m", "k"])]
        )
        XCTAssertEqual(result?.items.first { $0.id == "a" }?.done, false)
        XCTAssertEqual(result?.items.first { $0.id == "m" }?.done, true)
    }

    /// Erledigten nach oben ziehen ändert die Anzeige nicht und lässt `ord` stehen.
    func testMoveRowsSnapBackPreservesOrd() {
        let items = [
            Item(id: "a", name: "Apfel", dept: "obst", done: false, added: 1, ord: 1),
            Item(id: "b", name: "Birne", dept: "obst", done: false, added: 3, ord: 3),
            Item(id: "m", name: "Milch", dept: "obst", done: true, added: 2, ord: 2)
        ]
        let rows = ItemEditing.rows(items: items, store: edeka)
        XCTAssertEqual(rows.compactMap { row -> String? in
            if case .item(_, let item) = row { return item.id }
            return nil
        }, ["a", "b", "m"])
        // Milch (Index 3) vor Apfel (idx 1); nach oben, dest bleibt 1.
        let result = ItemEditing.moveRows(
            allItems: items,
            store: edeka,
            from: IndexSet(integer: 3),
            to: 1,
            mappings: [:]
        )
        XCTAssertNil(result)
        XCTAssertEqual(items.first { $0.id == "m" }?.ord, 2)
    }

    func testMoveWalkRowsWithHiddenCompletedReordersVisibleOpens() {
        var state = AppState.seed
        state.items = walkMoveItems
        let store = ShoppingStore(state: state, enableSync: false)
        let visible = visibleLabels(store.walkListRows(hidingCompleted: true))
        XCTAssertEqual(visible, ["h:obst", "a", "b", "h:brot", "br"])
        // Birne (2) vor Apfel (idx 1); nach oben, dest bleibt 1. Milch/Käse sind nicht in der Indexliste.
        let revision = store.state.listRevision
        store.moveWalkRows(from: IndexSet(integer: 2), to: 1, hidingCompleted: true)
        XCTAssertEqual(store.groups.first { $0.dept == "obst" }?.items.map(\.id), ["b", "a", "m", "k"])
        XCTAssertEqual(store.groups.first { $0.dept == "brot" }?.items.map(\.id), ["br"])
        XCTAssertEqual(store.state.items.first { $0.id == "m" }?.done, true)
        XCTAssertEqual(store.state.items.first { $0.id == "k" }?.done, true)
        XCTAssertEqual(store.state.items.first { $0.id == "b" }?.dept, "obst")
        XCTAssertGreaterThan(store.state.listRevision, revision)
    }

    func testMoveWalkRowsWithHiddenCompletedCanChangeDept() {
        var state = AppState.seed
        state.items = walkMoveItems
        let store = ShoppingStore(state: state, enableSync: false)
        // Birne (2) vor Brot (sichtbar idx 4). SwiftUI-dest = 4, nicht 3 (nach Entfernen).
        // Dieselbe Zahl auf der vollen Liste (mit Milch/Käse) bliebe in obst.
        store.moveWalkRows(from: IndexSet(integer: 2), to: 4, hidingCompleted: true)
        XCTAssertEqual(store.state.items.first { $0.id == "b" }?.dept, "brot")
        XCTAssertEqual(store.state.mappings[DepartmentGuesser.mappingKey("Birne")], "brot")
        XCTAssertEqual(store.groups.first { $0.dept == "brot" }?.items.map(\.id), ["b", "br"])
        XCTAssertEqual(store.groups.first { $0.dept == "obst" }?.items.map(\.id), ["a", "m", "k"])
        XCTAssertEqual(store.state.items.first { $0.id == "m" }?.done, true)
    }

    func testMoveWalkRowsHeaderAndSameSpotAreNoOp() {
        var state = AppState.seed
        state.items = walkMoveItems
        let store = ShoppingStore(state: state, enableSync: false)
        let revision = store.state.listRevision
        let before = store.state.items
        store.moveWalkRows(from: IndexSet(integer: 0), to: 3, hidingCompleted: true)
        XCTAssertEqual(store.state.items, before)
        XCTAssertEqual(store.state.listRevision, revision)
    }

    func testItemIDsSkipsHeaders() {
        let rows = ItemEditing.rows(items: sampleItems, store: edeka)
        let ids = ItemEditing.itemIDs(in: rows, at: IndexSet([0, 1, 3]))
        XCTAssertEqual(ids, ["v", "a"])
    }

    // MARK: - Umsortieren in jeder Stundenglas-Ansicht (Build 92, gemeinsame Reihenfolge)

    private func item(_ id: String, _ dept: String = "obst", ord: Double, lang: Bool = false, done: Bool = false) -> Item {
        Item(id: id, name: id.uppercased(), dept: dept, done: done, added: ord, ord: ord, langfr: lang)
    }

    private func visibleRows(_ items: [Item], langfr: LangfrFilter, hidingCompleted: Bool = false) -> [ItemEditing.Row] {
        let groups = ListGrouping.groups(items: items, store: edeka)
        return ItemEditing.rows(from: ListGrouping.visibleGroups(groups, hidingCompleted: hidingCompleted, langfr: langfr))
    }

    private func order(_ items: [Item], dept: String = "obst") -> [String] {
        ListGrouping.groups(items: items, store: edeka).first { $0.dept == dept }?.items.map(\.id) ?? []
    }

    /// Dieselbe Endposition in der gefilterten Kurzfristig-Ansicht (Geh- und Edit-Pfad).
    func testMoveDownToLastPlaceInFilteredViewDoesNotEnterNextDept() {
        let items = [
            item("a", "obst", ord: 1),
            item("x", "obst", ord: 2, lang: true),
            item("p", "brot", ord: 3),
            item("q", "brot", ord: 4, lang: true),
            item("r", "nach", ord: 5)
        ]
        let rows = visibleRows(items, langfr: .kurzfristig)
        XCTAssertEqual(rows.map(\.id), [
            "edeka|h:obst", "edeka|i:a",
            "edeka|h:brot", "edeka|i:p",
            "edeka|h:nach", "edeka|i:r"
        ])
        // A (1) ans Ende von brot: vor nach-Header (idx 4).
        let result = ItemEditing.moveRows(
            allItems: items, store: edeka, from: IndexSet(integer: 1), to: 4, mappings: [:], displayedRows: rows
        )
        XCTAssertEqual(result?.items.first { $0.id == "a" }?.dept, "brot")
        XCTAssertEqual(order(result!.items, dept: "brot"), ["p", "a", "q"])
        XCTAssertEqual(order(result!.items, dept: "nach"), ["r"])
        XCTAssertEqual(order(result!.items, dept: "obst"), ["x"])
    }

    /// Geh-Modus inkl. ausgeblendeter Erledigter: letzte Stelle von obst, nicht erste von brot.
    func testMoveWalkRowsDownToLastVisibleDoesNotEnterNextDept() {
        var state = AppState.seed
        state.items = walkMoveItems
        let store = ShoppingStore(state: state, enableSync: false)
        // Sichtbar: h:obst, a, b, h:brot, br. Apfel (1) ans Ende von obst = vor brot-Header (idx 3).
        store.moveWalkRows(from: IndexSet(integer: 1), to: 3, hidingCompleted: true)
        XCTAssertEqual(store.state.items.first { $0.id == "a" }?.dept, "obst")
        XCTAssertEqual(store.groups.first { $0.dept == "obst" }?.items.map(\.id), ["b", "a", "m", "k"])
        XCTAssertEqual(store.groups.first { $0.dept == "brot" }?.items.map(\.id), ["br"])
    }

    /// Edit: letzter offener Artikel vor den Erledigten derselben Abteilung bleibt in der Abteilung,
    /// auch wenn der SwiftUI-Dest der Header der nächsten Rubrik ist (hier: Apfel ans Ende von obst).
    func testMoveEditRowsDownToLastPlaceDoesNotEnterNextDept() {
        var state = AppState.seed
        state.items = walkMoveItems
        let store = ShoppingStore(state: state, enableSync: false)
        let rows = store.editRows(langfr: .alle)
        // [h:obst, a, b, m, k, h:brot, br] — Käse (4) ist letzter obst, brot-Header idx 5.
        // Apfel (1) ans Ende von obst: dest = 5.
        XCTAssertEqual(rows.map(\.id), [
            "edeka|h:obst", "edeka|i:a", "edeka|i:b", "edeka|i:m", "edeka|i:k",
            "edeka|h:brot", "edeka|i:br"
        ])
        store.moveEditRows(from: IndexSet(integer: 1), to: 5, langfr: .alle)
        XCTAssertEqual(store.state.items.first { $0.id == "a" }?.dept, "obst")
        XCTAssertEqual(store.groups.first { $0.dept == "obst" }?.items.map(\.id), ["b", "a", "m", "k"])
        XCTAssertEqual(store.groups.first { $0.dept == "brot" }?.items.map(\.id), ["br"])
    }

    func testOrdIndexBetween() {
        XCTAssertEqual(OrdIndex.between(nil, nil), 1)
        XCTAssertEqual(OrdIndex.between(3, nil), 4)
        XCTAssertEqual(OrdIndex.between(nil, 3), 2)
        XCTAssertEqual(OrdIndex.between(1, 2), 1.5)
        XCTAssertEqual(OrdIndex.between(1.5, 2), 1.75)
        XCTAssertNil(OrdIndex.between(1, 1))
        XCTAssertNil(OrdIndex.between(2, 1))
        XCTAssertNil(OrdIndex.between(1, 1 + 1e-9))
    }

    func testOrdIndexRenumberedKeepsOrder() {
        let items = [item("a", ord: 0.25), item("b", ord: 7), item("c", ord: 7.5)]
        XCTAssertEqual(OrdIndex.renumbered(items).map(\.ord), [1, 2, 3])
        XCTAssertEqual(OrdIndex.renumbered(items).map(\.id), ["a", "b", "c"])
    }

    /// Kurzfristig-Ansicht: Artikel landet direkt hinter dem sichtbaren Vorgänger, vor dem
    /// ausgeblendeten langfristigen X. Alle anderen behalten ihren `ord`.
    func testMoveInKurzfristigViewLandsDirectlyBehindVisiblePredecessor() {
        let items = [item("a", ord: 1), item("x", ord: 2, lang: true), item("b", ord: 3), item("c", ord: 4)]
        let rows = visibleRows(items, langfr: .kurzfristig)
        XCTAssertEqual(rows.map(\.id), ["edeka|h:obst", "edeka|i:a", "edeka|i:b", "edeka|i:c"])
        // C (3) hinter A, vor B (idx 2); nach oben, dest bleibt 2.
        let result = ItemEditing.moveRows(
            allItems: items, store: edeka, from: IndexSet(integer: 3), to: 2, mappings: [:], displayedRows: rows
        )
        XCTAssertEqual(order(result!.items), ["a", "c", "x", "b"])
        XCTAssertEqual(result?.items.first { $0.id == "c" }?.ord, 1.5)
        for id in ["a", "x", "b"] {
            XCTAssertEqual(result?.items.first { $0.id == id }?.ord, items.first { $0.id == id }?.ord)
        }
        // In „Alle“ steht das Ergebnis der Teilansicht.
        XCTAssertEqual(order(result!.items).filter { $0 != "x" }, ["a", "c", "b"])
    }

    /// Ganz nach oben: direkt vor den sichtbaren Nachfolger, hinter ausgeblendete Artikel darüber.
    func testMoveToTopInFilteredViewLandsBeforeVisibleSuccessor() {
        let items = [item("z", ord: 0.5, lang: true), item("a", ord: 1), item("b", ord: 3), item("c", ord: 4)]
        let rows = visibleRows(items, langfr: .kurzfristig)
        let result = ItemEditing.moveRows(
            allItems: items, store: edeka, from: IndexSet(integer: 3), to: 1, mappings: [:], displayedRows: rows
        )
        XCTAssertEqual(order(result!.items), ["z", "c", "a", "b"])
        XCTAssertEqual(result?.items.first { $0.id == "c" }?.ord, 0.75)
        XCTAssertEqual(result?.items.first { $0.id == "z" }?.ord, 0.5)
    }

    /// Ans Ende: direkt hinter den letzten sichtbaren, vor dem ausgeblendeten Schluss-Artikel.
    func testMoveToEndInFilteredViewStaysBeforeTrailingHiddenItem() {
        let items = [item("a", ord: 1), item("x", ord: 2, lang: true), item("b", ord: 3), item("c", ord: 4), item("y", ord: 5, lang: true)]
        let rows = visibleRows(items, langfr: .kurzfristig)
        // A (1) ans Ende: SwiftUI-dest = rows.count (4), nicht 3 nach Entfernen.
        let result = ItemEditing.moveRows(
            allItems: items, store: edeka, from: IndexSet(integer: 1), to: rows.count, mappings: [:], displayedRows: rows
        )
        XCTAssertEqual(order(result!.items), ["x", "b", "c", "a", "y"])
        XCTAssertEqual(result?.items.first { $0.id == "a" }?.ord, 4.5)
    }

    /// Langfristig-Ansicht: ausgeblendete kurzfristige Artikel bleiben, wo sie sind.
    func testMoveInLangfristigViewKeepsHiddenKurzfristigInPlace() {
        let items = [
            item("a", ord: 1), item("l1", ord: 2, lang: true), item("b", ord: 3),
            item("l2", ord: 4, lang: true), item("l3", ord: 5, lang: true)
        ]
        let rows = visibleRows(items, langfr: .langfristig)
        XCTAssertEqual(rows.map(\.id), ["edeka|h:obst", "edeka|i:l1", "edeka|i:l2", "edeka|i:l3"])
        // L3 ganz nach oben (vor L1).
        let result = ItemEditing.moveRows(
            allItems: items, store: edeka, from: IndexSet(integer: 3), to: 1, mappings: [:], displayedRows: rows
        )
        XCTAssertEqual(order(result!.items), ["a", "l3", "l1", "b", "l2"])
        XCTAssertEqual(result?.items.first { $0.id == "a" }?.ord, 1)
        XCTAssertEqual(result?.items.first { $0.id == "b" }?.ord, 3)
        // Gleiche Reihenfolge der Langfristigen in der Ansicht „Alle“.
        XCTAssertEqual(order(result!.items).filter { ["l1", "l2", "l3"].contains($0) }, ["l3", "l1", "l2"])
    }

    /// Einziger sichtbarer Artikel: Ziehen ändert nichts, auch nicht die Stellung zu Ausgeblendeten.
    func testMoveOnlyVisibleItemIsNoOp() {
        let items = [item("a", ord: 1), item("l", ord: 2, lang: true), item("b", ord: 3)]
        let rows = visibleRows(items, langfr: .langfristig)
        XCTAssertEqual(rows.map(\.id), ["edeka|h:obst", "edeka|i:l"])
        XCTAssertNil(ItemEditing.moveRows(
            allItems: items, store: edeka, from: IndexSet(integer: 1), to: 1, mappings: [:], displayedRows: rows
        ))
        XCTAssertNil(ItemEditing.moveRows(
            allItems: items, store: edeka, from: IndexSet(integer: 1), to: 2, mappings: [:], displayedRows: rows
        ))
    }

    /// Dieselbe sichtbare Stelle (hinter dem Vorgänger, obwohl ein Ausgeblendeter dazwischen steht): No-Op.
    func testDropOnSameVisibleSpotIsNoOpDespiteHiddenBetween() {
        let items = [item("a", ord: 1), item("x", ord: 2, lang: true), item("b", ord: 3)]
        let rows = visibleRows(items, langfr: .kurzfristig)
        // B (2) hinter A: SwiftUI-dest = rows.count (3) = Ende der sichtbaren Liste.
        XCTAssertNil(ItemEditing.moveRows(
            allItems: items, store: edeka, from: IndexSet(integer: 2), to: rows.count, mappings: [:], displayedRows: rows
        ))
    }

    /// Abteilungswechsel in der gefilterten Ansicht: hinter dem sichtbaren Vorgänger der Zielabteilung.
    func testMoveAcrossDeptInFilteredViewBehindVisiblePredecessor() {
        let items = [
            item("a", "obst", ord: 1), item("x", "obst", ord: 2, lang: true),
            item("p", "brot", ord: 3), item("q", "brot", ord: 4, lang: true), item("r", "brot", ord: 5)
        ]
        let rows = visibleRows(items, langfr: .kurzfristig)
        XCTAssertEqual(rows.map(\.id), ["edeka|h:obst", "edeka|i:a", "edeka|h:brot", "edeka|i:p", "edeka|i:r"])
        // A zwischen P und R (idx 4): SwiftUI-dest = 4.
        let result = ItemEditing.moveRows(
            allItems: items, store: edeka, from: IndexSet(integer: 1), to: 4, mappings: [:], displayedRows: rows
        )
        XCTAssertEqual(result?.items.first { $0.id == "a" }?.dept, "brot")
        XCTAssertEqual(result?.mappings[DepartmentGuesser.mappingKey("A")], "brot")
        XCTAssertEqual(order(result!.items, dept: "brot"), ["p", "a", "q", "r"])
        XCTAssertEqual(result?.items.first { $0.id == "a" }?.ord, 3.5)
        XCTAssertEqual(order(result!.items, dept: "obst"), ["x"])
    }

    /// Lücke zu klein: Abteilung wird 1, 2, 3 … neu normalisiert, die Reihenfolge (auch zu Ausgeblendeten) bleibt.
    func testMoveNormalizesWhenGapIsExhausted() {
        let items = [
            item("a", ord: 1), item("b", ord: 1 + 1e-9), item("c", ord: 5),
            item("e", ord: 5.5, lang: true), item("d", ord: 6)
        ]
        let rows = visibleRows(items, langfr: .kurzfristig)
        XCTAssertEqual(rows.map(\.id), ["edeka|h:obst", "edeka|i:a", "edeka|i:b", "edeka|i:c", "edeka|i:d"])
        // D (4) zwischen A und B (idx 2); nach oben, dest bleibt 2.
        let result = ItemEditing.moveRows(
            allItems: items, store: edeka, from: IndexSet(integer: 4), to: 2, mappings: [:], displayedRows: rows
        )
        XCTAssertEqual(order(result!.items), ["a", "d", "b", "c", "e"])
        let ords = order(result!.items).map { id in result!.items.first { $0.id == id }!.ord }
        XCTAssertEqual(ords, [1, 2, 3, 4, 5])
    }

    /// Erledigte Artikel bleiben unten; ein offener Artikel klemmt vor die Erledigten, `ord` der Erledigten bleibt.
    func testMoveInFilteredViewKeepsCompletedBlockAndOrd() {
        let items = [
            item("a", ord: 1), item("l", ord: 2, lang: true), item("b", ord: 3),
            item("m", ord: 4, done: true), item("n", ord: 5, lang: true, done: true)
        ]
        // Kurzfristig, Erledigte sichtbar: [h, A, B, M]. A hinter M ziehen: SwiftUI-dest = rows.count (4).
        let rows = visibleRows(items, langfr: .kurzfristig)
        XCTAssertEqual(rows.map(\.id), ["edeka|h:obst", "edeka|i:a", "edeka|i:b", "edeka|i:m"])
        let result = ItemEditing.moveRows(
            allItems: items, store: edeka, from: IndexSet(integer: 1), to: rows.count, mappings: [:], displayedRows: rows
        )
        XCTAssertEqual(order(result!.items), ["l", "b", "a", "m", "n"])
        XCTAssertEqual(result?.items.first { $0.id == "m" }?.ord, 4)
        XCTAssertEqual(result?.items.first { $0.id == "n" }?.ord, 5)
        XCTAssertEqual(result?.items.first { $0.id == "m" }?.done, true)
    }

    /// Abhaken und Zurücksetzen ändern `ord` nicht: der Artikel kehrt an seine Stelle in der gemeinsamen Reihenfolge zurück.
    func testToggleAfterFractionalMoveKeepsOrdAndPlace() {
        var state = AppState.seed
        state.items = [item("a", ord: 1), item("x", ord: 2, lang: true), item("b", ord: 3), item("c", ord: 4)]
        let store = ShoppingStore(state: state, enableSync: false)
        store.moveWalkRows(from: IndexSet(integer: 3), to: 2, hidingCompleted: false, langfr: .kurzfristig)
        XCTAssertEqual(store.groups.first { $0.dept == "obst" }?.items.map(\.id), ["a", "c", "x", "b"])
        store.toggle("c")
        XCTAssertEqual(store.state.items.first { $0.id == "c" }?.ord, 1.5)
        store.toggle("c")
        XCTAssertEqual(store.groups.first { $0.dept == "obst" }?.items.map(\.id), ["a", "c", "x", "b"])
    }

    /// Geh-Modus: Auge (Erledigte aus) und Stundenglas (kurz) zusammen; Ausgeblendete bleiben unangetastet.
    func testMoveWalkRowsWithEyeAndLangfrFilter() {
        var state = AppState.seed
        state.items = [
            item("a", ord: 1), item("l", ord: 2, lang: true), item("b", ord: 3),
            item("m", ord: 4, done: true), item("n", ord: 5, lang: true, done: true)
        ]
        let store = ShoppingStore(state: state, enableSync: false)
        let revision = store.state.listRevision
        XCTAssertEqual(
            visibleLabels(store.walkListRows(hidingCompleted: true, langfr: .kurzfristig)),
            ["h:obst", "a", "b"]
        )
        // B (2) vor A (idx 1); nach oben, dest bleibt 1.
        store.moveWalkRows(from: IndexSet(integer: 2), to: 1, hidingCompleted: true, langfr: .kurzfristig)
        XCTAssertEqual(store.groups.first { $0.dept == "obst" }?.items.map(\.id), ["b", "a", "l", "m", "n"])
        XCTAssertEqual(store.state.items.first { $0.id == "l" }?.ord, 2)
        XCTAssertEqual(store.state.items.first { $0.id == "m" }?.done, true)
        XCTAssertEqual(store.state.items.first { $0.id == "n" }?.done, true)
        XCTAssertEqual(store.state.listRevision, revision + 1)
    }

    /// Edit-Modus: gleiche Logik über `moveEditRows(langfr:)`.
    func testMoveEditRowsWithLangfrFilter() {
        var state = AppState.seed
        state.items = [item("a", ord: 1), item("l", ord: 2, lang: true), item("b", ord: 3)]
        let store = ShoppingStore(state: state, enableSync: false)
        // Langfristig-Ansicht: einziger Artikel, No-Op ohne Revisionssprung.
        let revision = store.state.listRevision
        store.moveEditRows(from: IndexSet(integer: 1), to: 1, langfr: .langfristig)
        XCTAssertEqual(store.state.listRevision, revision)
        XCTAssertEqual(store.groups.first { $0.dept == "obst" }?.items.map(\.id), ["a", "l", "b"])
        // Kurzfristig-Ansicht: B vor A.
        store.moveEditRows(from: IndexSet(integer: 2), to: 1, langfr: .kurzfristig)
        XCTAssertEqual(store.groups.first { $0.dept == "obst" }?.items.map(\.id), ["b", "a", "l"])
        XCTAssertEqual(store.state.listRevision, revision + 1)
    }

    /// Backup: gebrochene `ord`-Werte überstehen Export und Import; alte Integer-Backups bleiben lesbar.
    func testBackupRoundTripKeepsFractionalOrd() throws {
        var state = AppState.seed
        state.items = [item("a", ord: 1), item("c", ord: 1.5), item("x", ord: 2, lang: true), item("b", ord: 0.375)]
        let data = try BackupCodec.encodeExport(state)
        let back = try BackupCodec.decode(data)
        XCTAssertEqual(back.items.map(\.ord), [1, 1.5, 2, 0.375])
        XCTAssertEqual(order(back.items), ["b", "a", "c", "x"])
        // Lokale Datei (Watch-Sync / Persistenz) ebenso.
        let local = try BackupCodec.decodeLocal(BackupCodec.encodeLocal(state))
        XCTAssertEqual(local.items.map(\.ord), [1, 1.5, 2, 0.375])
        // Altes Backup mit ganzzahligem `ord`.
        let legacy = Data(#"{"kind":"einkauf-backup","v":1,"stores":[],"items":[{"id":"i1","name":"Milch","dept":"kuehlung","done":false,"added":5,"ord":3}]}"#.utf8)
        XCTAssertEqual(try BackupCodec.decode(legacy).items.first?.ord, 3)
    }

    private var edeka: Store { Store.seeds.first { $0.id == "edeka" }! }

    private var walkMoveItems: [Item] {
        [
            Item(id: "a", name: "Apfel", dept: "obst", done: false, added: 1, ord: 1),
            Item(id: "b", name: "Birne", dept: "obst", done: false, added: 2, ord: 2),
            Item(id: "m", name: "Milch", dept: "obst", done: true, added: 3, ord: 3),
            Item(id: "k", name: "Käse", dept: "obst", done: true, added: 4, ord: 4),
            Item(id: "br", name: "Brot", dept: "brot", done: false, added: 5, ord: 5)
        ]
    }

    private func visibleLabels(_ rows: [WalkListRow]) -> [String] {
        rows.map { row in
            if let id = row.line.itemId { return id }
            if let dept = row.line.headerDept { return "h:\(dept)" }
            return "?"
        }
    }

    private var sampleItems: [Item] {
        [
            Item(id: "v", name: "Tasche", dept: "vor", done: false, added: 1, ord: 1),
            Item(id: "a", name: "Äpfel", dept: "obst", done: false, added: 2, ord: 1),
            Item(id: "b", name: "Birne", dept: "obst", done: false, added: 3, ord: 2),
            Item(id: "br", name: "Brot", dept: "brot", done: false, added: 4, ord: 1),
            Item(id: "n", name: "Pfand", dept: "nach", done: false, added: 5, ord: 1)
        ]
    }
}

final class BackupShareTests: XCTestCase {
    func testStampedFilenameMatchesHTML() {
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = TimeZone(secondsFromGMT: 0)!
        let date = calendar.date(from: DateComponents(year: 2026, month: 9, day: 1, hour: 19, minute: 7))!
        XCTAssertEqual(
            BackupShare.stampedFilename(date: date, timeZone: TimeZone(secondsFromGMT: 0)!),
            "20260901_1907-einkauf-backup.json"
        )
        XCTAssertEqual(
            BackupShare.stampedFilename(stem: BackupShare.todoStem, date: date, timeZone: TimeZone(secondsFromGMT: 0)!),
            "20260901_1907-todo-liste.json"
        )
        XCTAssertEqual(
            BackupShare.stampedFilename(
                stem: BackupShare.todoStem,
                ext: "md",
                date: date,
                timeZone: TimeZone(secondsFromGMT: 0)!
            ),
            "20260901_1907-todo-liste.md"
        )
        XCTAssertEqual(
            BackupShare.stampedFilename(
                stem: BackupShare.todoStem,
                ext: "csv",
                date: date,
                timeZone: TimeZone(secondsFromGMT: 0)!
            ),
            "20260901_1907-todo-liste.csv"
        )
        XCTAssertEqual(
            BackupShare.stampedFilename(
                stem: BackupShare.einkaufArchiveStem,
                date: date,
                timeZone: TimeZone(secondsFromGMT: 0)!
            ),
            "20260901_1907-einkauf-archiv.json"
        )
        XCTAssertEqual(
            BackupShare.stampedFilename(
                stem: BackupShare.todoArchiveStem,
                date: date,
                timeZone: TimeZone(secondsFromGMT: 0)!
            ),
            "20260901_1907-todo-archiv.json"
        )
    }
}

final class ListShareTests: XCTestCase {
    private var utc: TimeZone { TimeZone(secondsFromGMT: 0)! }

    private func date(_ y: Int, _ m: Int, _ d: Int, _ h: Int, _ min: Int) -> Date {
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = utc
        return calendar.date(from: DateComponents(year: y, month: m, day: d, hour: h, minute: min))!
    }

    func testPdfTitleFollowsLangfrFilter() {
        XCTAssertEqual(ListShare.pdfDocumentTitle(storeName: "Edeka", langfr: .alle), "Einkaufsliste Edeka")
        XCTAssertEqual(ListShare.pdfPageTitle(storeName: "Edeka", langfr: .alle), "Einkaufsliste  Edeka")
        XCTAssertFalse(ListShare.pdfDocumentTitle(storeName: "Edeka", langfr: .alle).contains("("))
        XCTAssertFalse(ListShare.pdfPageTitle(storeName: "Edeka", langfr: .alle).contains("("))

        XCTAssertEqual(
            ListShare.pdfDocumentTitle(storeName: "Edeka", langfr: .langfristig),
            "Einkaufsliste (langfristig) Edeka"
        )
        XCTAssertEqual(
            ListShare.pdfPageTitle(storeName: "Edeka", langfr: .langfristig),
            "Einkaufsliste (langfristig) Edeka"
        )
        XCTAssertEqual(
            ListShare.pdfDocumentTitle(storeName: "Edeka", langfr: .kurzfristig),
            "Einkaufsliste (kurzfristig) Edeka"
        )
        XCTAssertEqual(
            ListShare.pdfPageTitle(storeName: "Edeka", langfr: .kurzfristig),
            "Einkaufsliste (kurzfristig) Edeka"
        )
        for filter in [LangfrFilter.langfristig, .kurzfristig] {
            let title = ListShare.pdfDocumentTitle(storeName: "Edeka", langfr: filter)
            XCTAssertFalse(title.contains("/"))
            XCTAssertFalse(title.contains("langfristig/kurzfristig"))
        }
    }

    func testStampedFilenameUsesStoreSlug() {
        XCTAssertEqual(
            ListShare.stampedFilename(storeName: "Edeka", date: date(2026, 9, 2, 16, 39), timeZone: utc),
            "20260902_1639-einkauf-edeka.pdf"
        )
        XCTAssertEqual(
            ListShare.stampedFilename(storeName: "Eigenes Layout", date: date(2026, 9, 2, 16, 39), timeZone: utc),
            "20260902_1639-einkauf-eigenes-layout.pdf"
        )
    }

    func testGermanStoreSlug() {
        XCTAssertEqual(ListShare.storeSlug("Edeka"), "edeka")
        XCTAssertEqual(ListShare.storeSlug("dm"), "dm")
        XCTAssertEqual(ListShare.storeSlug("Eigenes Layout"), "eigenes-layout")
        XCTAssertEqual(ListShare.storeSlug("Müller Süd"), "mueller-sued")
        XCTAssertEqual(ListShare.storeSlug("  "), "laden")
        XCTAssertEqual(ListShare.storeSlug("Aldi!!!"), "aldi")
    }

    func testWriteTempFileUsesSlug() throws {
        let data = Data("%PDF-1.4\n".utf8)
        let url = try ListShare.writeTempFile(
            data: data,
            storeName: "Edeka",
            date: date(2026, 9, 2, 16, 41),
            timeZone: utc
        )
        defer { try? FileManager.default.removeItem(at: url) }
        XCTAssertEqual(url.lastPathComponent, "20260902_1641-einkauf-edeka.pdf")
        XCTAssertEqual(try Data(contentsOf: url), data)
    }

    func testTodoFilenameIsTodoListeStem() {
        XCTAssertEqual(ListShare.todoStem, "todo-liste")
        XCTAssertEqual(
            ListShare.stampedTodoFilename(date: date(2026, 9, 4, 15, 39), timeZone: utc),
            "20260904_1539-todo-liste.pdf"
        )
    }

    func testWriteTodoTempFile() throws {
        let data = Data("%PDF-1.4-todo\n".utf8)
        let url = try ListShare.writeTodoTempFile(
            data: data,
            date: date(2026, 9, 4, 15, 40),
            timeZone: utc
        )
        defer { try? FileManager.default.removeItem(at: url) }
        XCTAssertEqual(url.lastPathComponent, "20260904_1540-todo-liste.pdf")
        XCTAssertEqual(try Data(contentsOf: url), data)
    }
}

final class ThemeTokenTests: XCTestCase {
    func testVintageLight() {
        let t = ThemeRGB.tokens(palette: .vintage, dark: false)
        XCTAssertEqual(t.paper, 0xF3EEE4)
        XCTAssertEqual(t.ink, 0x1C1814)
        XCTAssertEqual(t.oxide, 0x9C3424)
        XCTAssertEqual(t.slate, 0x2A5564)
        XCTAssertEqual(t.rule, 0xD2C8B8)
    }

    func testVintageDark() {
        let t = ThemeRGB.tokens(palette: .vintage, dark: true)
        XCTAssertEqual(t.paper, 0x14110E)
        XCTAssertEqual(t.ink, 0xF3EEE4)
        XCTAssertEqual(t.oxide, 0xE07060)
        XCTAssertEqual(t.slate, 0x8EB8C8)
        XCTAssertEqual(t.rule, 0x3D362C)
    }

    func testNavyLightAndDark() {
        let light = ThemeRGB.tokens(palette: .navy, dark: false)
        XCTAssertEqual(light.paper, 0xF0F4FF)
        XCTAssertEqual(light.ink, 0x08102A)
        XCTAssertEqual(light.oxide, 0x2060DF)
        XCTAssertEqual(light.slate, 0x2060DF)
        let dark = ThemeRGB.tokens(palette: .navy, dark: true)
        XCTAssertEqual(dark.paper, 0x060C1A)
        XCTAssertEqual(dark.oxide, 0x4A94FF)
        XCTAssertEqual(dark.slate, 0x4A94FF)
        XCTAssertEqual(dark.ink, 0xEDF2FF)
    }

    func testThemePreferenceMapsColorScheme() {
        XCTAssertEqual(AppThemePreference.parse(nil), .system)
        XCTAssertEqual(AppThemePreference.parse("system"), .system)
        XCTAssertEqual(AppThemePreference.parse("light"), .light)
        XCTAssertEqual(AppThemePreference.parse("dark"), .dark)
        XCTAssertNil(AppThemePreference.system.preferredColorScheme)
        XCTAssertEqual(AppThemePreference.light.preferredColorScheme, .light)
        XCTAssertEqual(AppThemePreference.dark.preferredColorScheme, .dark)
    }
}

final class SpeechItemSplitterTests: XCTestCase {
    func testCommaUndUndKeepsQuantity() {
        XCTAssertEqual(
            SpeechItemSplitter.items(from: "Milch, Butter und zwei Eier"),
            ["Milch", "Butter", "zwei Eier"]
        )
    }

    func testSemicolonSowieAndNewlines() {
        XCTAssertEqual(
            SpeechItemSplitter.items(from: "Milch; Butter sowie Brot"),
            ["Milch", "Butter", "Brot"]
        )
        XCTAssertEqual(
            SpeechItemSplitter.items(from: "Milch\nButter\nzwei Eier"),
            ["Milch", "Butter", "zwei Eier"]
        )
    }

    func testTrimCollapseDropEmpty() {
        XCTAssertEqual(
            SpeechItemSplitter.items(from: "  Milch ,  , Butter  und   zwei   Eier  "),
            ["Milch", "Butter", "zwei Eier"]
        )
        XCTAssertEqual(SpeechItemSplitter.items(from: "  "), [])
        XCTAssertEqual(SpeechItemSplitter.items(from: ", und ;"), [])
    }

    func testDoesNotSplitHundertOrGlueUnd() {
        XCTAssertEqual(SpeechItemSplitter.items(from: "hundert"), ["hundert"])
        XCTAssertEqual(SpeechItemSplitter.items(from: "MilchundButter"), ["MilchundButter"])
    }

    func testCaseInsensitiveUnd() {
        XCTAssertEqual(
            SpeechItemSplitter.items(from: "Milch UND Butter"),
            ["Milch", "Butter"]
        )
        XCTAssertEqual(
            SpeechItemSplitter.items(from: "Milch Sowie Butter"),
            ["Milch", "Butter"]
        )
    }

    func testStripsLeadingEinkaufTrigger() {
        XCTAssertEqual(SpeechItemSplitter.strippingTriggerPrefix("Einkauf Milch, Butter"), "Milch, Butter")
        XCTAssertEqual(SpeechItemSplitter.strippingTriggerPrefix("Einkauf: Milch"), "Milch")
        XCTAssertEqual(SpeechItemSplitter.strippingTriggerPrefix("einkauf:Milch"), "Milch")
        XCTAssertEqual(SpeechItemSplitter.strippingTriggerPrefix("Einkauf"), "")
        XCTAssertEqual(SpeechItemSplitter.strippingTriggerPrefix("Einkaufen Milch"), "Einkaufen Milch")
        XCTAssertEqual(
            SpeechItemSplitter.items(from: SpeechItemSplitter.strippingTriggerPrefix("Einkauf: Milch, Butter und Eier")),
            ["Milch", "Butter", "Eier"]
        )
    }

    func testStripsLeadingBesorgenTrigger() {
        XCTAssertEqual(SpeechItemSplitter.strippingTriggerPrefix("Besorgen Milch, Butter"), "Milch, Butter")
        XCTAssertEqual(SpeechItemSplitter.strippingTriggerPrefix("Besorgen: Milch"), "Milch")
        XCTAssertEqual(SpeechItemSplitter.strippingTriggerPrefix("besorgen:Milch"), "Milch")
        XCTAssertEqual(SpeechItemSplitter.strippingTriggerPrefix("Besorgen"), "")
        XCTAssertEqual(SpeechItemSplitter.strippingTriggerPrefix("Besorgnis Milch"), "Besorgnis Milch")
        XCTAssertEqual(
            SpeechItemSplitter.items(from: SpeechItemSplitter.strippingTriggerPrefix("Besorgen: Milch, Butter und Eier")),
            ["Milch", "Butter", "Eier"]
        )
    }

    func testStripsLeadingTodoTriggerNotBesorgen() {
        XCTAssertEqual(SpeechItemSplitter.strippingTodoTriggerPrefix("To Do Steuer, Anruf"), "Steuer, Anruf")
        XCTAssertEqual(SpeechItemSplitter.strippingTodoTriggerPrefix("To Do: Milch"), "Milch")
        XCTAssertEqual(SpeechItemSplitter.strippingTodoTriggerPrefix("todo:Milch"), "Milch")
        XCTAssertEqual(SpeechItemSplitter.strippingTodoTriggerPrefix("To-Do Milch"), "Milch")
        XCTAssertEqual(SpeechItemSplitter.strippingTodoTriggerPrefix("Todo Rechnung bezahlen"), "Rechnung bezahlen")
        XCTAssertEqual(SpeechItemSplitter.strippingTodoTriggerPrefix("Aufgaben: Rechnung bezahlen"), "Rechnung bezahlen")
        XCTAssertEqual(SpeechItemSplitter.strippingTodoTriggerPrefix("Aufgaben Katze füttern"), "Katze füttern")
        XCTAssertEqual(SpeechItemSplitter.strippingTodoTriggerPrefix("To Do"), "")
        XCTAssertEqual(SpeechItemSplitter.strippingTodoTriggerPrefix("Aufgaben"), "")
        XCTAssertEqual(SpeechItemSplitter.strippingTodoTriggerPrefix("Today Milch"), "Today Milch")
        XCTAssertEqual(SpeechItemSplitter.strippingTodoTriggerPrefix("Besorgen Milch"), "Besorgen Milch")
        XCTAssertEqual(SpeechItemSplitter.strippingTodoTriggerPrefix("Aufgabenliste Milch"), "Aufgabenliste Milch")
        XCTAssertEqual(
            SpeechItemSplitter.items(from: SpeechItemSplitter.strippingTodoTriggerPrefix("To Do: Steuer und Anruf")),
            ["Steuer", "Anruf"]
        )
        XCTAssertEqual(
            SpeechItemSplitter.items(from: SpeechItemSplitter.strippingTodoTriggerPrefix("Rechnung bezahlen")),
            ["Rechnung bezahlen"]
        )
        XCTAssertEqual(
            SpeechItemSplitter.items(from: SpeechItemSplitter.strippingTodoTriggerPrefix("Katze füttern und Müll rausbringen")),
            ["Katze füttern", "Müll rausbringen"]
        )
        XCTAssertEqual(
            SpeechItemSplitter.items(from: SpeechItemSplitter.strippingTodoTriggerPrefix("Aufgaben: Rechnung bezahlen")),
            ["Rechnung bezahlen"]
        )
        XCTAssertEqual(
            SpeechItemSplitter.items(from: SpeechItemSplitter.strippingTodoTriggerPrefix("Todo Katze füttern und Müll rausbringen")),
            ["Katze füttern", "Müll rausbringen"]
        )
        XCTAssertEqual(SpeechItemSplitter.todoConfirmation(addedCount: 0), "Keine Aufgaben erkannt.")
        XCTAssertEqual(SpeechItemSplitter.todoConfirmation(addedCount: 1), "1 Aufgabe hinzugefügt.")
        XCTAssertEqual(SpeechItemSplitter.todoConfirmation(addedCount: 3), "3 Aufgaben hinzugefügt.")
    }

    func testConfirmationCopy() {
        XCTAssertEqual(SpeechItemSplitter.confirmation(addedCount: 0), "Keine Artikel erkannt.")
        XCTAssertEqual(SpeechItemSplitter.confirmation(addedCount: 1), "1 Artikel hinzugefügt.")
        XCTAssertEqual(SpeechItemSplitter.confirmation(addedCount: 3), "3 Artikel hinzugefügt.")
    }
}

@MainActor
final class SpeechAddItemsTests: XCTestCase {
    func testAddItemsFromSpeechSplitsAndGuesses() {
        let store = ShoppingStore(state: .seed, enableSync: false)
        XCTAssertEqual(store.addItems(fromSpeech: "Milch, Butter und zwei Eier"), 3)
        XCTAssertEqual(store.state.items.map(\.name), ["Milch", "Butter", "zwei Eier"])
        XCTAssertEqual(store.state.items.map(\.dept), ["kuehlung", "kuehlung", "kuehlung"])
        XCTAssertEqual(store.state.items.map(\.imported), [false, false, false])
        XCTAssertEqual(store.state.items.map(\.urgency), [.normal, .normal, .normal])
        XCTAssertEqual(store.state.items.map(\.langfr), [false, false, false])
        XCTAssertEqual(store.state.listRevision, 1)
    }

    func testAddImportedItemsMarksOnlyInboxPath() {
        let store = ShoppingStore(state: .seed, enableSync: false)
        XCTAssertEqual(store.addItems(fromSpeech: "Milch"), 1)
        XCTAssertFalse(store.state.items[0].imported)
        XCTAssertEqual(store.addItems(fromSpeech: "Butter", imported: true), 1)
        XCTAssertTrue(store.state.items[1].imported)
        XCTAssertEqual(store.addImportedItems(fromSpeech: "Eier"), 1)
        XCTAssertTrue(store.state.items[2].imported)
        XCTAssertEqual(store.state.items.map(\.urgency), [.normal, .normal, .normal])
    }

    func testCycleItemUrgencyUrgentNormalLater() {
        var seed = AppState.seed
        seed.items = [Item(id: "i1", name: "Milch", dept: "kuehlung", done: false, added: 1, ord: 1, imported: true)]
        let store = ShoppingStore(state: seed, enableSync: false)
        store.cycleItemUrgency("i1")
        XCTAssertEqual(store.state.items[0].urgency, .later)
        store.cycleItemUrgency("i1")
        XCTAssertEqual(store.state.items[0].urgency, .urgent)
        store.cycleItemUrgency("i1")
        XCTAssertEqual(store.state.items[0].urgency, .normal)
        XCTAssertTrue(store.state.items[0].imported)
        XCTAssertFalse(store.state.items[0].langfr)
        XCTAssertEqual(store.state.listRevision, 3)
    }

    func testToggleItemLangfr() {
        var seed = AppState.seed
        seed.items = [Item(id: "i1", name: "Milch", dept: "kuehlung", done: false, added: 1, ord: 1)]
        let store = ShoppingStore(state: seed, enableSync: false)
        store.toggleItemLangfr("i1")
        XCTAssertTrue(store.state.items[0].langfr)
        XCTAssertEqual(store.state.items[0].urgency, .normal)
        store.toggleItemLangfr("i1")
        XCTAssertFalse(store.state.items[0].langfr)
        XCTAssertEqual(store.state.listRevision, 2)
        store.toggleItemLangfr("missing")
        XCTAssertEqual(store.state.listRevision, 2)
    }

    func testUrgencyChipSymbols() {
        XCTAssertEqual(ItemUrgency.urgent.symbol, "⚡")
        XCTAssertEqual(ItemUrgency.normal.symbol, "\u{2194}")
        XCTAssertFalse(ItemUrgency.normal.symbol.isEmpty)
        XCTAssertNotEqual(ItemUrgency.normal.symbol, "<->")
        XCTAssertFalse(ItemUrgency.normal.symbol.contains(" "))
        XCTAssertFalse(ItemUrgency.normal.symbol.contains("○"))
        XCTAssertFalse(ItemUrgency.normal.symbol.contains("–"))
        XCTAssertEqual(ItemUrgency.later.symbol, "\u{2193}")
    }

    func testManualAddAndStaplesAreNotImported() {
        let store = ShoppingStore(state: .seed, enableSync: false)
        store.addItem("Milch")
        XCTAssertFalse(store.state.items[0].imported)
        XCTAssertEqual(store.state.items[0].urgency, .normal)
        _ = store.applyStaple(Staple(name: "Butter", dept: "kuehlung"))
        XCTAssertEqual(store.state.items.count, 2)
        XCTAssertTrue(store.state.items.allSatisfy { !$0.imported })
        XCTAssertTrue(store.state.items.allSatisfy { $0.urgency == .normal })
        XCTAssertTrue(store.state.items.allSatisfy { !$0.langfr })
    }

    func testImportBackupPreservesImportedAndUrgency() throws {
        var original = AppState.seed
        original.items = [
            Item(id: "i1", name: "Milch", dept: "kuehlung", done: false, added: 1, ord: 1, imported: true, urgency: .urgent),
            Item(id: "i2", name: "Brot", dept: "brot", done: false, added: 2, ord: 2, imported: false, urgency: .later)
        ]
        let data = try BackupCodec.encodeExport(original)
        let store = ShoppingStore(state: .seed, enableSync: false)
        try store.importBackup(data)
        XCTAssertEqual(store.state.items.map(\.imported), [true, false])
        XCTAssertEqual(store.state.items.map(\.urgency), [.urgent, .later])
    }

    func testAddItemsFromSpeechEmptyAddsNothing() {
        let store = ShoppingStore(state: .seed, enableSync: false)
        XCTAssertEqual(store.addItems(fromSpeech: "  "), 0)
        XCTAssertTrue(store.state.items.isEmpty)
        XCTAssertEqual(store.state.listRevision, 0)
        XCTAssertEqual(store.addItems(fromSpeech: "Einkauf"), 0)
        XCTAssertTrue(store.state.items.isEmpty)
    }

    func testAddItemsFromSpeechStripsTriggerAndPersistsOnce() {
        let store = ShoppingStore(state: .seed, enableSync: false)
        XCTAssertEqual(store.addItems(fromSpeech: "Einkauf: Milch, Butter und zwei Eier"), 3)
        XCTAssertEqual(store.state.items.map(\.name), ["Milch", "Butter", "zwei Eier"])
        XCTAssertEqual(store.state.listRevision, 1)
    }

    func testAddItemsFromSpeechStripsBesorgenTrigger() {
        let store = ShoppingStore(state: .seed, enableSync: false)
        XCTAssertEqual(store.addItems(fromSpeech: "Besorgen: Milch und Butter"), 2)
        XCTAssertEqual(store.state.items.map(\.name), ["Milch", "Butter"])
        XCTAssertEqual(store.state.listRevision, 1)
    }

}

final class SiriPendingAddsTests: XCTestCase {
    private func tempQueueURL() -> URL {
        FileManager.default.temporaryDirectory
            .appendingPathComponent("einkauf-siri-pending-\(UUID().uuidString).json")
    }

    func testEnqueueThenDrainPreservesOrder() {
        let url = tempQueueURL()
        defer { try? FileManager.default.removeItem(at: url) }
        SiriPendingAdds.enqueue("Milch, Butter", at: url)
        SiriPendingAdds.enqueue("Eier", at: url)
        XCTAssertEqual(SiriPendingAdds.drain(at: url), ["Milch, Butter", "Eier"])
        XCTAssertEqual(SiriPendingAdds.drain(at: url), [])
        XCTAssertFalse(FileManager.default.fileExists(atPath: url.path))
    }

    func testEnqueueStripsTriggerAndSkipsBlank() {
        let url = tempQueueURL()
        defer { try? FileManager.default.removeItem(at: url) }
        SiriPendingAdds.enqueue("  ", at: url)
        SiriPendingAdds.enqueue("Besorgen", at: url)
        SiriPendingAdds.enqueue("Besorgen: Milch und Butter", at: url)
        SiriPendingAdds.enqueue("Einkauf: Eier", at: url)
        XCTAssertEqual(SiriPendingAdds.drain(at: url), ["Milch und Butter", "Eier"])
    }

    func testConsumeSiriPendingAddsDrainsOntoLiveStore() {
        let url = tempQueueURL()
        defer { try? FileManager.default.removeItem(at: url) }
        SiriPendingAdds.enqueue("Besorgen: Milch, Butter und zwei Eier", at: url)
        let pending = SiriPendingAdds.drain(at: url)
        let store = ShoppingStore(state: .seed, enableSync: false)
        for speech in pending {
            store.addItems(fromSpeech: speech)
        }
        XCTAssertEqual(store.state.items.map(\.name), ["Milch", "Butter", "zwei Eier"])
        XCTAssertEqual(store.state.items.map(\.dept), ["kuehlung", "kuehlung", "kuehlung"])
        XCTAssertEqual(store.state.listRevision, 1)
        XCTAssertEqual(SiriPendingAdds.drain(at: url), [])
    }

    func testEnqueueThenDrainViaSuiteDefaults() {
        let suite = "group.net.tschelle.einkauf.test.\(UUID().uuidString)"
        guard let defaults = UserDefaults(suiteName: suite) else {
            XCTFail("UserDefaults(suiteName:) must accept a suite name")
            return
        }
        defer { defaults.removePersistentDomain(forName: suite) }
        SiriPendingAdds.enqueue("Milch, Butter", defaults: defaults)
        SiriPendingAdds.enqueue("Eier", defaults: defaults)
        XCTAssertEqual(SiriPendingAdds.drain(defaults: defaults), ["Milch, Butter", "Eier"])
        XCTAssertEqual(SiriPendingAdds.drain(defaults: defaults), [])
        XCTAssertNil(defaults.stringArray(forKey: SiriPendingAdds.defaultsKey))
    }

    func testSuiteDefaultsPreferredOverFileWhenBothPresent() {
        let suite = "group.net.tschelle.einkauf.test.\(UUID().uuidString)"
        let url = tempQueueURL()
        guard let defaults = UserDefaults(suiteName: suite) else {
            XCTFail("UserDefaults(suiteName:) must accept a suite name")
            return
        }
        defer {
            defaults.removePersistentDomain(forName: suite)
            try? FileManager.default.removeItem(at: url)
        }
        SiriPendingAdds.enqueue("Suite-Milch", defaults: defaults)
        SiriPendingAdds.enqueue("Datei-Butter", at: url)
        XCTAssertEqual(SiriPendingAdds.drain(defaults: defaults, at: url), ["Suite-Milch"])
        XCTAssertFalse(FileManager.default.fileExists(atPath: url.path))
    }
}

final class MakeIDTests: XCTestCase {
    /// watchOS arm64_32: `Int` is 32-bit; epoch millis (~1.7e12) overflow Int32.max.
    func testMakeIDDoesNotTrapOnEpochMillis() {
        let millis = Date().timeIntervalSince1970 * 1000
        XCTAssertGreaterThan(millis, Double(Int32.max))
        let t = Int64(millis)
        XCTAssertGreaterThan(t, Int64(Int32.max))
        XCTAssertFalse(String(t, radix: 36).isEmpty)

        let items = (0..<8).map { _ in Item.makeID() }
        let lists = (0..<8).map { _ in SavedList.makeID() }
        let stores = (0..<8).map { _ in StoreCatalog.makeID() }
        XCTAssertTrue(items.allSatisfy { $0.hasPrefix("i") && $0.count > 1 })
        XCTAssertTrue(lists.allSatisfy { $0.hasPrefix("l") && $0.count > 1 })
        XCTAssertTrue(stores.allSatisfy { $0.hasPrefix("s") && $0.count > 1 })
        XCTAssertEqual(Set(items).count, items.count)
        XCTAssertEqual(Set(lists).count, lists.count)
        XCTAssertEqual(Set(stores).count, stores.count)
    }
}

final class InboxParserTests: XCTestCase {
    func testEmpty() {
        XCTAssertEqual(InboxParser.items(from: ""), [])
        XCTAssertEqual(InboxParser.items(from: "   \n\n  \t  "), [])
        XCTAssertEqual(InboxParser.items(from: Data()), [])
        XCTAssertEqual(InboxParser.retrieveConfirmation(addedCount: 0), "Nichts abzuholen.")
    }

    func testCommentsAndBlanks() {
        let text = """
        # einkauf-inbox v1

        Milch

        # später
        Butter
        """
        XCTAssertEqual(InboxParser.items(from: text), ["Milch", "Butter"])
        XCTAssertEqual(InboxParser.items(from: "# nur Kommentar\n\n# noch einer"), [])
    }

    func testItemsTrimAndSkipEmpty() {
        let text = "  Milch  \n\nButter\r\n  zwei Eier  \n"
        XCTAssertEqual(InboxParser.items(from: text), ["Milch", "Butter", "zwei Eier"])
    }

    func testBOM() {
        let bomText = "\u{FEFF}Milch\nButter"
        XCTAssertEqual(InboxParser.items(from: bomText), ["Milch", "Butter"])
        var data = Data([0xEF, 0xBB, 0xBF])
        data.append(contentsOf: "Käse\nBrot".utf8)
        XCTAssertEqual(InboxParser.items(from: data), ["Käse", "Brot"])
    }

    func testSpeechTextJoinMatchesSplitter() {
        let items = InboxParser.items(from: "Milch\nButter und Eier")
        XCTAssertEqual(items, ["Milch", "Butter und Eier"])
        XCTAssertEqual(
            SpeechItemSplitter.items(from: InboxParser.speechText(from: items)),
            ["Milch", "Butter", "Eier"]
        )
        XCTAssertEqual(InboxParser.retrieveConfirmation(addedCount: 1), "1 Artikel übernommen.")
        XCTAssertEqual(InboxParser.retrieveConfirmation(addedCount: 3), "3 Artikel übernommen.")
    }

    func testPartitionSelectedVersusRemainder() {
        let items = ["Milch", "Butter", "Eier"]
        let all = InboxParser.partition(items: items, selectedOffsets: [0, 1, 2])
        XCTAssertEqual(all.selected, items)
        XCTAssertEqual(all.remainder, [])
        XCTAssertEqual(InboxParser.fileText(remainingItems: all.remainder), "")

        let none = InboxParser.partition(items: items, selectedOffsets: [])
        XCTAssertEqual(none.selected, [])
        XCTAssertEqual(none.remainder, items)
        XCTAssertEqual(InboxParser.fileText(remainingItems: none.remainder), "Milch\nButter\nEier\n")

        let some = InboxParser.partition(items: items, selectedOffsets: [0, 2])
        XCTAssertEqual(some.selected, ["Milch", "Eier"])
        XCTAssertEqual(some.remainder, ["Butter"])
        XCTAssertEqual(InboxParser.fileText(remainingItems: some.remainder), "Butter\n")
        XCTAssertEqual(InboxParser.speechText(from: some.selected), "Milch\nEier")
        XCTAssertEqual(InboxParser.noneSelectedMessage(), "Nichts ausgewählt.")
    }

    func testRemovingShiftsSelectionWithoutImport() {
        let items = ["Milch", "Butter", "Eier"]
        XCTAssertEqual(InboxParser.removing(items: items, at: [1]), ["Milch", "Eier"])
        XCTAssertEqual(InboxParser.fileText(remainingItems: InboxParser.removing(items: items, at: [1])), "Milch\nEier\n")
        XCTAssertEqual(InboxParser.shiftingSelection([0, 1, 2], removing: [1]), [0, 1])
        XCTAssertEqual(InboxParser.shiftingSelection([0, 2], removing: [1]), [0, 1])
        XCTAssertEqual(InboxParser.shiftingSelection([1], removing: [1]), [])
        XCTAssertEqual(InboxParser.removing(items: ["Milch"], at: [0]), [])
        XCTAssertEqual(InboxParser.fileText(remainingItems: []), "")
        XCTAssertEqual(InboxParser.shiftingSelection([0], removing: [0]), [])
    }
}

@MainActor
final class ShoppingListImportTests: XCTestCase {
    func testLinesSkipBlankKeepCommaAndMultiWord() {
        let text = "\n  Milch 1,5 %  \n\n\t\nButter und Eier\n  \nÄpfel\n"
        XCTAssertEqual(
            ShoppingListImport.lines(from: text),
            ["Milch 1,5 %", "Butter und Eier", "Äpfel"]
        )
        XCTAssertEqual(
            ShoppingListImport.lines(from: "  Milch  1,5 %  \n"),
            ["Milch  1,5 %"]
        )
    }

    func testKeepsHashAndMarkdownMarkers() {
        XCTAssertEqual(
            ShoppingListImport.lines(from: "# Milch\n- Butter\n"),
            ["# Milch", "- Butter"]
        )
    }

    func testBOMAndCRLF() {
        XCTAssertEqual(
            ShoppingListImport.lines(from: "\u{FEFF}Milch\r\n\r\nÄpfel\r\n"),
            ["Milch", "Äpfel"]
        )
        let data = Data([0xEF, 0xBB, 0xBF]) + Data("Käse\n\nBrot\n".utf8)
        XCTAssertEqual(ShoppingListImport.lines(from: data), ["Käse", "Brot"])
        XCTAssertEqual(ShoppingListImport.lines(from: Data()), [])
        XCTAssertEqual(ShoppingListImport.lines(from: "   \n\n  \t  "), [])
    }

    func testAllowedExtensions() {
        XCTAssertTrue(ShoppingListImport.allowedPathExtension("txt"))
        XCTAssertTrue(ShoppingListImport.allowedPathExtension("TXT"))
        XCTAssertTrue(ShoppingListImport.allowedPathExtension("md"))
        XCTAssertTrue(ShoppingListImport.allowedPathExtension("MD"))
        XCTAssertFalse(ShoppingListImport.allowedPathExtension("markdown"))
        XCTAssertFalse(ShoppingListImport.allowedPathExtension("json"))
        XCTAssertFalse(ShoppingListImport.allowedPathExtension(""))
    }

    func testConfirmationCopy() {
        XCTAssertEqual(ShoppingListImport.confirmation(added: 0, skippedDuplicates: 0), "Nichts hinzugefügt.")
        XCTAssertEqual(ShoppingListImport.confirmation(added: 1, skippedDuplicates: 0), "1 Artikel hinzugefügt.")
        XCTAssertEqual(ShoppingListImport.confirmation(added: 3, skippedDuplicates: 0), "3 Artikel hinzugefügt.")
        XCTAssertEqual(
            ShoppingListImport.confirmation(added: 1, skippedDuplicates: 1),
            "1 Artikel hinzugefügt. 1 bereits vorhanden."
        )
        XCTAssertEqual(
            ShoppingListImport.confirmation(added: 3, skippedDuplicates: 2),
            "3 Artikel hinzugefügt. 2 bereits vorhanden."
        )
        XCTAssertEqual(
            ShoppingListImport.confirmation(added: 0, skippedDuplicates: 2),
            "Nichts hinzugefügt. 2 bereits vorhanden."
        )
    }

    func testSelectSkipsCaseWhitespaceAndWithinFileDuplicates() {
        let selected = ShoppingListImport.select(
            lines: ["  milch  ", "", "   ", "Milch  1,5 %", "milch 1,5 %", "Butter und Eier"],
            existingNames: ["Milch"]
        )
        XCTAssertEqual(selected.names, ["Milch 1,5 %", "Butter und Eier"])
        XCTAssertEqual(selected.skippedDuplicates, 2)
        let done = ShoppingListImport.select(lines: ["MILCH"], existingNames: ["Milch"])
        XCTAssertEqual(done.names, [])
        XCTAssertEqual(done.skippedDuplicates, 1)
        let blanks = ShoppingListImport.select(lines: ["  ", "", "\t"], existingNames: [])
        XCTAssertEqual(blanks.names, [])
        XCTAssertEqual(blanks.skippedDuplicates, 0)
    }

    func testAppendSkipsDuplicatesAndDoesNotReplace() {
        let store = ShoppingStore(state: .seed, enableSync: false)
        store.addItem("Milch")
        let existingID = store.state.items[0].id
        let outcome = store.appendListLines([
            "  milch  ",
            "",
            "   ",
            "  Milch 1,5 %  ",
            "Milch",
            "Butter und Eier",
            "butter und eier"
        ])
        XCTAssertEqual(outcome.added, 2)
        XCTAssertEqual(outcome.skippedDuplicates, 2)
        XCTAssertEqual(store.state.items[0].id, existingID)
        XCTAssertEqual(store.state.items[0].name, "Milch")
        XCTAssertFalse(store.state.items[0].imported)
        XCTAssertEqual(
            store.state.items.map(\.name),
            ["Milch", "Milch 1,5 %", "Butter und Eier"]
        )
        XCTAssertEqual(store.state.items.dropFirst().map(\.imported), [true, true])
        XCTAssertEqual(store.state.items.map(\.urgency), [.normal, .normal, .normal])
        XCTAssertEqual(store.state.listRevision, 2)
    }

    func testDoesNotSplitOnCommaOrUnd() {
        let store = ShoppingStore(state: .seed, enableSync: false)
        let outcome = store.appendItems(fromListFile: Data("Milch 1,5 %\nButter und Eier\n".utf8))
        XCTAssertEqual(outcome.added, 2)
        XCTAssertEqual(outcome.skippedDuplicates, 0)
        XCTAssertEqual(store.state.items.map(\.name), ["Milch 1,5 %", "Butter und Eier"])
        XCTAssertEqual(store.state.listRevision, 1)
    }

    func testDepartmentMatchesTypedAddIncludingMapping() {
        let plainFile = ShoppingStore(state: .seed, enableSync: false)
        let plainTyped = ShoppingStore(state: .seed, enableSync: false)
        _ = plainFile.appendListLines(["Milch"])
        plainTyped.addItem("Milch")
        XCTAssertEqual(plainFile.state.items[0].dept, plainTyped.state.items[0].dept)
        XCTAssertEqual(plainFile.state.items[0].dept, "kuehlung")

        var state = AppState.seed
        let name = "Milch 1,5 %"
        state.mappings[DepartmentGuesser.mappingKey(name)] = "drogerie"
        let file = ShoppingStore(state: state, enableSync: false)
        let typed = ShoppingStore(state: state, enableSync: false)
        _ = file.appendListLines(["  \(name)  ", "  \t  "])
        typed.addItem("  \(name)  ")
        XCTAssertEqual(file.state.items.map(\.name), typed.state.items.map(\.name))
        XCTAssertEqual(file.state.items.map(\.name), ["Milch 1,5 %"])
        XCTAssertEqual(file.state.items.map(\.dept), typed.state.items.map(\.dept))
        XCTAssertEqual(file.state.items[0].dept, "drogerie")
        XCTAssertTrue(file.state.items[0].imported)
        XCTAssertFalse(typed.state.items[0].imported)
    }

    func testCollapsedWhitespaceIsDuplicate() {
        let store = ShoppingStore(state: .seed, enableSync: false)
        store.addItem("Milch  1,5 %")
        XCTAssertEqual(store.state.items[0].name, "Milch 1,5 %")
        let outcome = store.appendListLines(["milch 1,5 %"])
        XCTAssertEqual(outcome.added, 0)
        XCTAssertEqual(outcome.skippedDuplicates, 1)
        XCTAssertEqual(store.state.items.count, 1)
        XCTAssertEqual(store.state.listRevision, 1)
    }

    func testDoneItemIsDuplicateAndStaysDone() {
        var state = AppState.seed
        state.items = [
            Item(id: "i1", name: "Milch", dept: "kuehlung", done: true, added: 1, ord: 1)
        ]
        let store = ShoppingStore(state: state, enableSync: false)
        let outcome = store.appendListLines(["MILCH"])
        XCTAssertEqual(outcome.added, 0)
        XCTAssertEqual(outcome.skippedDuplicates, 1)
        XCTAssertEqual(store.state.items.count, 1)
        XCTAssertTrue(store.state.items[0].done)
        XCTAssertEqual(store.state.listRevision, 0)
    }

    func testEmptyFileDoesNotBumpRevision() {
        let store = ShoppingStore(state: .seed, enableSync: false)
        let outcome = store.appendListLines(["  ", "", "\t"])
        XCTAssertEqual(outcome.added, 0)
        XCTAssertEqual(outcome.skippedDuplicates, 0)
        XCTAssertTrue(store.state.items.isEmpty)
        XCTAssertEqual(store.state.listRevision, 0)
    }

    func testFileURLAppendsAndSkipsExisting() throws {
        let url = FileManager.default.temporaryDirectory
            .appendingPathComponent("einkauf-liste-\(UUID().uuidString).md")
        try Data("Milch\n\nmilch\nBrot\n".utf8).write(to: url)
        defer { try? FileManager.default.removeItem(at: url) }
        let store = ShoppingStore(state: .seed, enableSync: false)
        store.addItem("Brot")
        let outcome = try store.appendItems(fromListFileAt: url)
        XCTAssertEqual(outcome.added, 1)
        XCTAssertEqual(outcome.skippedDuplicates, 1)
        XCTAssertEqual(store.state.items.map(\.name), ["Brot", "Milch"])
        XCTAssertFalse(store.state.items[0].imported)
        XCTAssertTrue(store.state.items[1].imported)
        XCTAssertEqual(store.state.items[1].dept, "kuehlung")
    }
}

final class InboxCloudDownloadTests: XCTestCase {
    func testEnsureLocalSkipsNonUbiquitousWithoutPolling() async throws {
        let url = FileManager.default.temporaryDirectory
            .appendingPathComponent("inbox-\(UUID().uuidString).txt")
        try Data("Milch\n".utf8).write(to: url)
        defer { try? FileManager.default.removeItem(at: url) }
        let start = ContinuousClock.now
        await InboxCloudDownload.ensureLocal(at: url)
        let elapsed = ContinuousClock.now - start
        XCTAssertTrue(elapsed < .seconds(1), "non-ubiquitous URL must not wait for iCloud poll")
    }
}
