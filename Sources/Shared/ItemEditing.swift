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
    /// `destination` ist der Index in der sichtbaren Liste **vor** dem Entfernen der Quelle,
    /// genau wie `Array.move(fromOffsets:toOffset:)` und SwiftUI-`.onMove` (Einfügen vor der
    /// Zeile, die dort gerade steht; ans Ende = `rows.count`). Ein Ziel nach einer früheren
    /// Quelle wird intern auf den Index in der Restliste umgerechnet.
    /// `displayedRows` ist die sichtbare Liste (Geh-Modus, Auge blendet Erledigte aus).
    /// Ohne sie gilt die volle Ladenliste. Drop in eine andere Abteilung setzt `dept` + Mapping.
    /// `vor`/`nach` sind gültige Ziele; die Gruppenreihenfolge kommt weiter vom Laden-Layout.
    /// Gilt in jeder Stundenglas-Ansicht (Alle, kurz-, langfristig): `displayedRows` enthält dann nur
    /// die sichtbaren Zeilen. Nur der gezogene Artikel bekommt einen neuen `ord`-Wert (Bruchindex
    /// zwischen den Nachbarn, siehe `applyDrop`); ausgeblendete Artikel behalten ihren Platz.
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
        let dest = max(0, min(postRemovalDestination(from: source, to: destination), remaining.count))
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
            afterId: slot.afterId,
            mappings: mappings,
            store: store,
            customs: customs
        )
        // Vergleich nur über die **sichtbaren** Artikel: ändert der Zug an der Ansicht nichts
        // (Drop auf die eigene Stelle, einziger sichtbarer Artikel), bleibt alles unangetastet —
        // auch die Stellung zu ausgeblendeten Artikeln.
        let visibleIDs = Set(rows.compactMap { row -> String? in
            if case .item(_, let item) = row { return item.id }
            return nil
        })
        let before = displayStructure(items: allItems.filter { visibleIDs.contains($0.id) }, store: store, customs: customs)
        let after = displayStructure(items: updated.items.filter { visibleIDs.contains($0.id) }, store: store, customs: customs)
        if before == after && updated.mappings == mappings {
            return nil
        }
        return updated
    }

    /// SwiftUI-`.onMove` / `Array.move`: `destination` zählt in der Liste **mit** der Quelle.
    /// Zum Nachschlagen in der Restliste die Quellen davor abziehen (Ziehen nach unten sonst
    /// um 1 zu weit — typisch: letzte Stelle von Abteilung A wird zur ersten der nächsten).
    static func postRemovalDestination(from source: IndexSet, to destination: Int) -> Int {
        destination - source.filter { $0 < destination }.count
    }

    /// Drop-Ziel in der Restliste (Index bereits nach Entfernen der Quelle).
    /// Einfügen vor einer Überschrift = ans Ende der vorherigen Abteilung;
    /// Einfügen vor einem Artikel = diese Abteilung, vor diesem Artikel.
    /// `afterId` ist der **sichtbare** Vorgänger direkt über der Drop-Stelle (gleiche Abteilung),
    /// `beforeId` der sichtbare Nachfolger. Ausgeblendete Artikel (Stundenglas, Auge) kennt die
    /// sichtbare Liste nicht — `applyDrop` setzt den Artikel direkt hinter `afterId`, ganz oben vor `beforeId`.
    static func dropSlot(
        remaining: [Row],
        destination: Int,
        customs: [CustomDepartment] = []
    ) -> (dept: String, beforeId: String?, afterId: String?)? {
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

        /// Artikel direkt über `index`; eine Überschrift darüber heißt: kein Vorgänger in dieser Abteilung.
        func itemID(directlyBefore index: Int) -> String? {
            let prev = index - 1
            guard prev >= 0, case .item(_, let item) = remaining[prev] else { return nil }
            return item.id
        }

        if dest == remaining.count {
            guard let dept = header(before: dest) else { return nil }
            return (dept, nil, itemID(directlyBefore: dest))
        }

        switch remaining[dest] {
        case .header(_, let dept):
            if let prev = header(before: dest) {
                return (prev, nil, itemID(directlyBefore: dest))
            }
            return (dept, firstItemID(afterHeaderAt: dest), nil)
        case .item(_, let item):
            let dept = header(before: dest) ?? DepartmentCatalog.resolved(item.dept, customs: customs)
            return (dept, item.id, itemID(directlyBefore: dest))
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

    /// Setzt die gezogenen Artikel in `destDept` und vergibt **nur ihnen** einen neuen `ord`-Wert.
    /// Ziel ist die gemeinsame Reihenfolge der Abteilung (alle Artikel, auch ausgeblendete):
    /// direkt hinter dem sichtbaren Vorgänger (`afterId`), ganz oben direkt vor dem sichtbaren
    /// Nachfolger (`beforeId`). Offen und erledigt bleiben getrennte Blöcke (`sortItems`): ein
    /// Ziel im anderen Block klemmt an die Blockgrenze (offen ans Ende der offenen, erledigt an
    /// den Anfang der erledigten).
    private static func applyDrop(
        allItems: [Item],
        moving: [Item],
        destDept: String,
        beforeId: String?,
        afterId: String?,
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

        // Volle Abteilung in Anzeigereihenfolge ohne die gezogenen Artikel (inkl. Ausgeblendeter).
        var destList = allItems
            .filter { !movingIDs.contains($0.id) && DepartmentCatalog.resolved($0.dept, customs: customs) == destDept }
            .sorted(by: ListGrouping.sortItems)

        var anchor = afterId
        for var item in placed {
            // Mehrfach-Drop: weitere Artikel hängen sich hinter den vorherigen.
            var open = destList.filter { !$0.done }
            var done = destList.filter(\.done)
            var block = item.done ? done : open
            let index = insertionIndex(in: block, done: item.done, afterId: anchor, beforeId: beforeId)
            let prev = index > 0 ? block[index - 1].sortOrd : nil
            let next = index < block.count ? block[index].sortOrd : nil
            let fractional = OrdIndex.between(prev, next)
            if let fractional { item.ord = fractional }
            block.insert(item, at: index)
            if item.done { done = block } else { open = block }
            destList = open + done
            if fractional == nil {
                // Lücke aufgebraucht: Abteilung einmal auf 1, 2, 3 … normalisieren (Reihenfolge bleibt).
                destList = OrdIndex.renumbered(destList)
            }
            anchor = item.id
        }
        for item in destList { byId[item.id] = item }

        return (allItems.map { byId[$0.id]! }, mappings)
    }

    /// Einfügeposition im Block (offen oder erledigt) der Zielabteilung.
    private static func insertionIndex(in block: [Item], done: Bool, afterId: String?, beforeId: String?) -> Int {
        if let afterId, let i = block.firstIndex(where: { $0.id == afterId }) { return i + 1 }
        if let beforeId, let i = block.firstIndex(where: { $0.id == beforeId }) { return i }
        if afterId != nil || beforeId != nil {
            // Nachbar liegt im anderen Block: an die Blockgrenze klemmen.
            return done ? 0 : block.count
        }
        return block.count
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

/// Bruchindex für die gemeinsame Einkaufs-Reihenfolge (`Item.ord`, Double).
/// Ein Zug ändert nur den Wert des gezogenen Artikels; alle anderen behalten ihren `ord`.
enum OrdIndex {
    /// Kleinster Abstand, bei dem noch ein Mittelwert vergeben wird. Darunter: normalisieren.
    static let minGap = 1e-6

    /// Wert zwischen zwei Nachbarn. Ohne Vorgänger `next - 1`, ohne Nachfolger `prev + 1`,
    /// ohne beide `1`. `nil`, wenn kein Platz mehr ist (Abstand zu klein oder Nachbarn gleich/vertauscht).
    static func between(_ prev: Double?, _ next: Double?) -> Double? {
        switch (prev, next) {
        case (nil, nil): return 1
        case (let p?, nil): return p + 1
        case (nil, let n?): return n - 1
        case (let p?, let n?):
            guard n - p > minGap else { return nil }
            let mid = (p + n) / 2
            guard mid > p, mid < n else { return nil }
            return mid
        }
    }

    /// Neu-Normalisierung: Reihenfolge der Liste bleibt, `ord` wird 1, 2, 3 …
    static func renumbered(_ items: [Item]) -> [Item] {
        items.enumerated().map { index, item in
            var next = item
            next.ord = Double(index + 1)
            return next
        }
    }
}
