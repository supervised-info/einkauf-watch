import Foundation

enum ItemEditing {
    /// Zeile in der iPhone-Bearbeiten-Liste: Abteilungsüberschrift oder Artikel.
    enum Row: Identifiable, Equatable {
        case header(storeId: String, dept: String)
        case item(storeId: String, Item)

        var id: String {
            switch self {
            case .header(let storeId, let dept): return "\(storeId)|h:\(dept)"
            case .item(let storeId, let item): return "\(storeId)|i:\(item.id)"
            }
        }

        var isHeader: Bool {
            if case .header = self { return true }
            return false
        }
    }

    /// Leerer Name: keine Änderung (wie HTML, Abbrechen/leeres Feld).
    static func rename(
        _ item: Item,
        to raw: String,
        mappings: [String: String],
        customs: [CustomDepartment] = []
    ) -> (Item, [String: String])? {
        let name = raw.replacingOccurrences(of: "\\s+", with: " ", options: .regularExpression)
            .trimmingCharacters(in: .whitespacesAndNewlines)
        guard !name.isEmpty else { return nil }
        var item = item
        let oldKey = DepartmentGuesser.mappingKey(item.name)
        item.name = name
        let newKey = DepartmentGuesser.mappingKey(item.name)
        if newKey != oldKey {
            item.dept = DepartmentGuesser.guess(name, mappings: mappings, customs: customs)
        }
        var mappings = mappings
        mappings[newKey] = item.dept
        return (item, mappings)
    }

    static func setDept(_ item: Item, dept: String, mappings: [String: String], customs: [CustomDepartment] = []) -> (Item, [String: String])? {
        guard DepartmentCatalog.isKnown(dept, customs: customs) else { return nil }
        var item = item
        item.dept = dept
        var mappings = mappings
        mappings[DepartmentGuesser.mappingKey(item.name)] = dept
        return (item, mappings)
    }

    static func rows(from groups: [DeptGroup]) -> [Row] {
        var rows: [Row] = []
        for group in groups {
            rows.append(.header(storeId: group.storeId, dept: group.dept))
            for item in group.items {
                rows.append(.item(storeId: group.storeId, item))
            }
        }
        return rows
    }

    static func rows(items: [Item], store: Store, customs: [CustomDepartment] = []) -> [Row] {
        rows(from: ListGrouping.groups(items: items, store: store, customs: customs))
    }

    static func itemIDs(in rows: [Row], at offsets: IndexSet) -> [String] {
        offsets.sorted().compactMap { idx in
            guard rows.indices.contains(idx), case .item(_, let item) = rows[idx] else { return nil }
            return item.id
        }
    }

    /// Reorder nur innerhalb einer Abteilung (ältere API, Tests).
    static func move(
        allItems: [Item],
        dept: String,
        from source: IndexSet,
        to destination: Int,
        customs: [CustomDepartment] = []
    ) -> [Item] {
        var group = allItems.filter { DepartmentCatalog.resolved($0.dept, customs: customs) == dept }
        group.sort(by: ListGrouping.sortItems)
        guard !source.isEmpty, source.allSatisfy({ group.indices.contains($0) }) else { return allItems }
        let dest = max(0, min(destination, group.count))
        group.move(fromOffsets: source, toOffset: dest)
        var byId = Dictionary(uniqueKeysWithValues: allItems.map { ($0.id, $0) })
        for (i, item) in group.enumerated() {
            var updated = item
            updated.ord = Double(i + 1)
            byId[item.id] = updated
        }
        return allItems.map { byId[$0.id]! }
    }

    /// SwiftUI-`onMove` auf der flachen Liste (Überschriften nicht mitziehen).
    /// `destination` ist der Index **nach** Entfernen der Quelle.
    /// `displayedRows` ist die sichtbare Liste (Geh-Modus, Auge blendet Erledigte aus).
    /// Ohne sie gilt die volle Ladenliste. Drop in eine andere Abteilung setzt `dept` + Mapping.
    /// `vor`/`nach` sind gültige Ziele; die Gruppenreihenfolge kommt weiter vom Laden-Layout.
    /// Bleibt die Abteilungsstruktur gleich (offener Artikel zwischen Erledigten schnappt
    /// an die Grenze zurück), ist das ein No-Op — `ord` bleibt, damit Abhaken seine Stelle behält.
    static func moveRows(
        allItems: [Item],
        store: Store,
        from source: IndexSet,
        to destination: Int,
        mappings: [String: String],
        customs: [CustomDepartment] = [],
        displayedRows: [Row]? = nil
    ) -> (items: [Item], mappings: [String: String])? {
        let rows = displayedRows ?? rows(items: allItems, store: store, customs: customs)
        let moving = source.sorted().compactMap { idx -> Item? in
            guard rows.indices.contains(idx), case .item(_, let item) = rows[idx] else { return nil }
            return item
        }
        guard !moving.isEmpty else { return nil }

        let remaining: [Row] = rows.enumerated().compactMap { idx, row in
            if source.contains(idx), case .item = row { return nil }
            return row
        }
        let dest = max(0, min(destination, remaining.count))
        guard let slot = dropSlot(remaining: remaining, destination: dest, customs: customs) else { return nil }
        guard DepartmentCatalog.isKnown(slot.dept, customs: customs) else { return nil }

        if isNoOp(moving: moving, destDept: slot.dept, beforeId: slot.beforeId, allItems: allItems, store: store, customs: customs) {
            return nil
        }

        let updated = applyDrop(
            allItems: allItems,
            moving: moving,
            destDept: slot.dept,
            beforeId: slot.beforeId,
            mappings: mappings,
            store: store,
            customs: customs
        )
        let before = displayStructure(items: allItems, store: store, customs: customs)
        let after = displayStructure(items: updated.items, store: store, customs: customs)
        if before == after && updated.mappings == mappings {
            return nil
        }
        return updated
    }

    /// Drop-Ziel nach Entfernen der Quelle, analog `Array.move` / SwiftUI `onMove`.
    /// Einfügen vor einer Überschrift = ans Ende der vorherigen Abteilung;
    /// Einfügen vor einem Artikel = diese Abteilung, vor diesem Artikel.
    static func dropSlot(remaining: [Row], destination: Int, customs: [CustomDepartment] = []) -> (dept: String, beforeId: String?)? {
        guard !remaining.isEmpty else { return nil }
        let dest = max(0, min(destination, remaining.count))

        func header(before index: Int) -> String? {
            var i = index - 1
            while i >= 0 {
                if case .header(_, let dept) = remaining[i] { return dept }
                i -= 1
            }
            return nil
        }

        func firstItemID(afterHeaderAt headerIndex: Int) -> String? {
            let next = headerIndex + 1
            guard next < remaining.count, case .item(_, let item) = remaining[next] else { return nil }
            return item.id
        }

        if dest == remaining.count {
            guard let dept = header(before: dest) else { return nil }
            return (dept, nil)
        }

        switch remaining[dest] {
        case .header(_, let dept):
            if let prev = header(before: dest) {
                return (prev, nil)
            }
            return (dept, firstItemID(afterHeaderAt: dest))
        case .item(_, let item):
            let dept = header(before: dest) ?? DepartmentCatalog.resolved(item.dept, customs: customs)
            return (dept, item.id)
        }
    }

    private static func isNoOp(
        moving: [Item],
        destDept: String,
        beforeId: String?,
        allItems: [Item],
        store: Store,
        customs: [CustomDepartment] = []
    ) -> Bool {
        guard moving.count == 1, let item = moving.first else { return false }
        guard DepartmentCatalog.resolved(item.dept, customs: customs) == destDept else { return false }
        let group = ListGrouping.groups(items: allItems, store: store, customs: customs).first { $0.dept == destDept }
        guard let ids = group?.items.map(\.id), let idx = ids.firstIndex(of: item.id) else { return false }
        if let beforeId {
            if beforeId == item.id { return true }
            return ids.indices.contains(idx + 1) && ids[idx + 1] == beforeId
        }
        return idx == ids.count - 1
    }

    private static func applyDrop(
        allItems: [Item],
        moving: [Item],
        destDept: String,
        beforeId: String?,
        mappings: [String: String],
        store: Store,
        customs: [CustomDepartment] = []
    ) -> (items: [Item], mappings: [String: String]) {
        var mappings = mappings
        let movingIDs = Set(moving.map(\.id))
        let placed = moving.map { item -> Item in
            var item = item
            if DepartmentCatalog.resolved(item.dept, customs: customs) != destDept {
                item.dept = destDept
                mappings[DepartmentGuesser.mappingKey(item.name)] = destDept
            } else {
                item.dept = destDept
            }
            return item
        }

        var byId = Dictionary(uniqueKeysWithValues: allItems.map { ($0.id, $0) })
        for item in placed {
            byId[item.id] = item
        }

        let othersDest = allItems
            .filter { !movingIDs.contains($0.id) && DepartmentCatalog.resolved($0.dept, customs: customs) == destDept }
            .sorted(by: ListGrouping.sortItems)

        var destList: [Item] = []
        var didPlace = false
        if let beforeId {
            for item in othersDest {
                if !didPlace && item.id == beforeId {
                    destList.append(contentsOf: placed)
                    didPlace = true
                }
                destList.append(item)
            }
            if !didPlace {
                destList.append(contentsOf: placed)
            }
        } else {
            destList = othersDest + placed
        }

        for (i, item) in destList.enumerated() {
            var updated = item
            updated.ord = Double(i + 1)
            byId[item.id] = updated
        }

        var result = allItems.map { byId[$0.id]! }
        let groups = ListGrouping.groups(items: result, store: store, customs: customs)
        var n = 0.0
        for group in groups {
            for item in group.items {
                n += 1
                byId[item.id]?.ord = n
            }
        }
        result = allItems.map { byId[$0.id]! }
        return (result, mappings)
    }

    /// Abteilung plus Artikel-IDs in Anzeige-Reihenfolge. Ein flaches ID-Array reicht nicht:
    /// der letzte Artikel einer Abteilung und der erste der nächsten haben dieselbe Folge.
    static func displayStructure(
        items: [Item],
        store: Store,
        customs: [CustomDepartment] = []
    ) -> [DeptIDs] {
        ListGrouping.groups(items: items, store: store, customs: customs).map {
            DeptIDs(dept: $0.dept, ids: $0.items.map(\.id))
        }
    }

    /// Anzeige-Struktur einer Abteilung; `Equatable`, damit Vorher/Nachher verglichen werden kann
    /// (Arrays aus Tupeln sind in Swift nicht mit `==` vergleichbar).
    struct DeptIDs: Equatable {
        let dept: String
        let ids: [String]
    }
}
