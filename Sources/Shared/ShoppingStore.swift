import Foundation
import Combine

@MainActor
final class ShoppingStore: ObservableObject {
    @Published private(set) var state: AppState {
        didSet { rebuildDerived() }
    }
    @Published private(set) var groups: [DeptGroup] = []
    @Published var lastError: String?

#if os(iOS) || os(watchOS)
    private var sync: ConnectivitySync?
#endif
    private var saveTask: Task<Void, Never>?
    private var diskObserver: NSObjectProtocol?

    init(state: AppState? = nil, enableSync: Bool = true) {
        if let state {
            self.state = BackupCodec.normalized(state)
        } else {
            self.state = Persistence.load() ?? .seed
        }
        rebuildDerived()
#if os(iOS) || os(watchOS)
        if enableSync {
            let bridge = ConnectivitySync()
            bridge.store = self
            self.sync = bridge
            bridge.start()
        }
#else
        _ = enableSync
#endif
        diskObserver = NotificationCenter.default.addObserver(
            forName: .einkaufStateDidChangeOnDisk,
            object: nil,
            queue: .main
        ) { [weak self] _ in
            Task { @MainActor in
                self?.reloadFromPersistenceIfNewer()
            }
        }
    }

    deinit {
        if let diskObserver {
            NotificationCenter.default.removeObserver(diskObserver)
        }
    }

    /// iOS-Siri legt einen kurzlebigen Store an; die laufende App zieht neuere Disk-Stände nach.
    func reloadFromPersistenceIfNewer() {
        guard let loaded = Persistence.load() else { return }
        guard loaded.listRevision > state.listRevision else { return }
        state = BackupCodec.normalized(loaded)
#if os(iOS) || os(watchOS)
        sync?.broadcast(state)
#endif
    }

    /// Watch-Siri: Pending-Queue drainen, dann normal persist+sync auf dem live Store.
    func consumeSiriPendingAdds() {
        let pending = SiriPendingAdds.drain()
        for speech in pending {
            addItems(fromSpeech: speech)
        }
    }

    var editRows: [ItemEditing.Row] { editRows(langfr: .alle) }
    func editRows(langfr: LangfrFilter) -> [ItemEditing.Row] {
        ItemEditing.rows(from: ListGrouping.visibleGroups(groups, hidingCompleted: false, langfr: langfr))
    }
    var walkLines: [WalkLine] { ListGrouping.walkLines(groups: groups, storeId: state.currentStoreId) }
    var walkListRows: [WalkListRow] { ListGrouping.walkListRows(groups: groups, storeId: state.currentStoreId) }
    func walkListRows(hidingCompleted: Bool, langfr: LangfrFilter = .alle) -> [WalkListRow] {
        ListGrouping.walkListRows(
            groups: groups,
            storeId: state.currentStoreId,
            hidingCompleted: hidingCompleted,
            langfr: langfr
        )
    }
    var stores: [Store] { state.stores }
    var staples: [Staple] { state.staples }
    var savedLists: [SavedList] { state.savedLists }
    var customDepartments: [CustomDepartment] { state.customDepartments }
    var walkMode: Bool { state.walkMode }

    func departmentTitle(_ id: String) -> String {
        state.departmentTitle(id)
    }

    func setWalkMode(_ on: Bool) {
        guard state.walkMode != on else { return }
        state.walkMode = on
        persistAndSync()
    }

    func toggleWalkMode() {
        setWalkMode(!state.walkMode)
    }

    func toggle(_ id: String) {
        guard let idx = state.items.firstIndex(where: { $0.id == id }) else { return }
        state.items[idx].done.toggle()
        state.items[idx].doneChangedAt = Date.nowEpochMillis
        persistQuietly()
#if os(iOS) || os(watchOS)
        let item = state.items[idx]
        sync?.broadcastToggle(id: item.id, done: item.done, at: item.doneChangedAt ?? Date.nowEpochMillis, state: state)
#endif
    }

    func applyRemoteToggle(id: String, done: Bool, at: Double) {
        guard let idx = state.items.firstIndex(where: { $0.id == id }) else { return }
        let current = state.items[idx].doneChangedAt ?? 0
        guard at >= current else { return }
        state.items[idx].done = done
        state.items[idx].doneChangedAt = at
        persistQuietly()
        objectWillChange.send()
    }

    func addItem(_ rawName: String) {
        appendNewItems([rawName], imported: false)
    }

    /// Siri / gesprochene Listen: Splitter, dann derselbe Pfad wie getipptes Hinzufügen, ein Persist.
    /// `imported: true` nur Inbox-Abruf und expliziter Fremd-Datei-Import — nie Siri/Tippen/Stamm.
    @discardableResult
    func addItems(fromSpeech text: String, imported: Bool = false) -> Int {
        let names = SpeechItemSplitter.items(from: SpeechItemSplitter.strippingTriggerPrefix(text))
        appendNewItems(names, imported: imported)
        return names.count
    }

    /// Inbox / fremde Datei: dieselben Splitter wie Siri, aber `imported = true`.
    @discardableResult
    func addImportedItems(fromSpeech text: String) -> Int {
        addItems(fromSpeech: text, imported: true)
    }

    /// `.txt`/`.md` aus **Liste hinzufügen**: anhängen, nicht ersetzen.
    /// Name und Abteilung wie `addItem` (`normalizedItemName` + `DepartmentGuesser.guess`).
    /// Getipptes Hinzufügen prüft keine Duplikate; hier gilt derselbe normalisierte Name
    /// ohne Groß-/Kleinschreibung. `imported`, weil explizite Fremd-Datei.
    @discardableResult
    func appendItems(fromListFile data: Data) -> ShoppingListImport.Outcome {
        appendListLines(ShoppingListImport.lines(from: data))
    }

    @discardableResult
    func appendItems(fromListFileAt url: URL) throws -> ShoppingListImport.Outcome {
        let scoped = url.startAccessingSecurityScopedResource()
        defer { if scoped { url.stopAccessingSecurityScopedResource() } }
        let data = try Data(contentsOf: url)
        return appendItems(fromListFile: data)
    }

    @discardableResult
    func appendListLines(_ rawLines: [String]) -> ShoppingListImport.Outcome {
        let selected = ShoppingListImport.select(lines: rawLines, existingNames: state.items.map(\.name))
        if !selected.names.isEmpty {
            appendNewItems(selected.names, imported: true)
        }
        return ShoppingListImport.Outcome(added: selected.names.count, skippedDuplicates: selected.skippedDuplicates)
    }

    func cycleItemUrgency(_ id: String) {
        guard let idx = state.items.firstIndex(where: { $0.id == id }) else { return }
        state.items[idx].urgency = state.items[idx].urgency.next
        state.listRevision += 1
        persistAndSync()
    }

    func toggleItemLangfr(_ id: String) {
        guard let idx = state.items.firstIndex(where: { $0.id == id }) else { return }
        state.items[idx].langfr.toggle()
        state.listRevision += 1
        persistAndSync()
    }

    private static func normalizedItemName(_ rawName: String) -> String? {
        ShoppingListImport.normalizedName(rawName)
    }

    private func appendNewItems(_ rawNames: [String], imported: Bool) {
        let names = rawNames.compactMap(Self.normalizedItemName)
        guard !names.isEmpty else { return }
        let now = Date.nowEpochMillis
        var ord = nextOrd()
        for name in names {
            state.items.append(
                Item(
                    id: Item.makeID(),
                    name: name,
                    dept: DepartmentGuesser.guess(name, mappings: state.mappings, customs: state.customDepartments),
                    done: false,
                    added: now,
                    ord: ord,
                    doneChangedAt: now,
                    imported: imported
                )
            )
            ord += 1
        }
        state.listRevision += 1
        persistAndSync()
    }

    func renameItem(_ id: String, to rawName: String) {
        guard let idx = state.items.firstIndex(where: { $0.id == id }) else { return }
        guard let result = ItemEditing.rename(state.items[idx], to: rawName, mappings: state.mappings, customs: state.customDepartments) else { return }
        guard result.0 != state.items[idx] || result.1 != state.mappings else { return }
        state.items[idx] = result.0
        state.mappings = result.1
        state.listRevision += 1
        persistAndSync()
    }

    func setItemDept(_ id: String, dept: String) {
        guard let idx = state.items.firstIndex(where: { $0.id == id }) else { return }
        guard let result = ItemEditing.setDept(state.items[idx], dept: dept, mappings: state.mappings, customs: state.customDepartments) else { return }
        guard result.0 != state.items[idx] || result.1 != state.mappings else { return }
        state.items[idx] = result.0
        state.mappings = result.1
        state.listRevision += 1
        persistAndSync()
    }

    func deleteItems(in dept: String, at offsets: IndexSet) {
        let group = groups.first(where: { $0.dept == dept })?.items ?? []
        let ids = Set(offsets.compactMap { group.indices.contains($0) ? group[$0].id : nil })
        guard !ids.isEmpty else { return }
        archiveCompletedItems(state.items.filter { ids.contains($0.id) })
        state.items.removeAll { ids.contains($0.id) }
        state.listRevision += 1
        persistAndSync()
    }

    func deleteEditRows(at offsets: IndexSet, langfr: LangfrFilter = .alle) {
        let ids = Set(ItemEditing.itemIDs(in: editRows(langfr: langfr), at: offsets))
        guard !ids.isEmpty else { return }
        archiveCompletedItems(state.items.filter { ids.contains($0.id) })
        state.items.removeAll { ids.contains($0.id) }
        state.listRevision += 1
        persistAndSync()
    }

    func moveItems(in dept: String, from source: IndexSet, to destination: Int) {
        let next = ItemEditing.move(allItems: state.items, dept: dept, from: source, to: destination, customs: state.customDepartments)
        guard next != state.items else { return }
        state.items = next
        state.listRevision += 1
        persistAndSync()
    }

    /// Edit: Indizes beziehen sich auf die sichtbaren Zeilen des Stundenglas-Filters (`langfr`).
    /// Ausgeblendete Artikel behalten ihren `ord`-Wert und damit ihre Stelle in der gemeinsamen Reihenfolge.
    func moveEditRows(from source: IndexSet, to destination: Int, langfr: LangfrFilter = .alle) {
        let displayed: [ItemEditing.Row]? = langfr == .alle ? nil : editRows(langfr: langfr)
        applyRowMove(displayedRows: displayed, from: source, to: destination)
    }

    /// Geh-Modus: Indizes beziehen sich auf die sichtbaren Zeilen.
    /// `hidingCompleted` (Auge) und `langfr` (Stundenglas) lassen Artikel aus der Indexliste,
    /// nicht aus der Abteilung; sie behalten ihren `ord`-Wert.
    func moveWalkRows(
        from source: IndexSet,
        to destination: Int,
        hidingCompleted: Bool,
        langfr: LangfrFilter = .alle
    ) {
        let visible = ListGrouping.visibleGroups(groups, hidingCompleted: hidingCompleted, langfr: langfr)
        applyRowMove(
            displayedRows: ItemEditing.rows(from: visible),
            from: source,
            to: destination
        )
    }

    private func applyRowMove(displayedRows: [ItemEditing.Row]?, from source: IndexSet, to destination: Int) {
        guard let result = ItemEditing.moveRows(
            allItems: state.items,
            store: state.currentStore,
            from: source,
            to: destination,
            mappings: state.mappings,
            customs: state.customDepartments,
            displayedRows: displayedRows
        ) else { return }
        guard result.items != state.items || result.mappings != state.mappings else { return }
        state.items = result.items
        state.mappings = result.mappings
        state.listRevision += 1
        persistAndSync()
    }

    func addStaple(_ staple: Staple) {
        applyStaple(staple)
    }

    /// Wie HTML `applyStaple`: fehlend anlegen, erledigt wieder öffnen, sonst überspringen.
    @discardableResult
    func applyStaple(_ staple: Staple) -> StapleApply.Outcome {
        let result = StapleApply.apply(
            staple,
            items: state.items,
            mappings: state.mappings,
            nextOrd: nextOrd(),
            customs: state.customDepartments
        )
        guard result.didChange else { return result }
        state.items = result.items
        state.mappings = result.mappings
        state.listRevision += 1
        persistAndSync()
        return result
    }

    /// Wie HTML `applyAllStaples`: jeden Stamm-Artikel anlegen oder wieder öffnen.
    @discardableResult
    func applyAllStaples() -> StapleApply.Outcome {
        let result = StapleApply.applyAll(
            state.staples,
            items: state.items,
            mappings: state.mappings,
            nextOrd: nextOrd(),
            customs: state.customDepartments
        )
        guard result.didChange else { return result }
        state.items = result.items
        state.mappings = result.mappings
        state.listRevision += 1
        persistAndSync()
        return result
    }

    enum SaveListOutcome: Equatable {
        case saved
        case emptyList
        case invalidName
    }

    /// Snapshot der aktuellen Artikel (Name, Abteilung, `langfr`, ohne Häkchen). Leere Liste wird nicht gespeichert.
    @discardableResult
    func saveCurrentList(name: String) -> SaveListOutcome {
        guard let trimmed = SavedList.sanitizedName(name) else { return .invalidName }
        let snapshot = SavedList.snapshot(from: state.items, customs: state.customDepartments)
        guard !snapshot.isEmpty else { return .emptyList }
        state.savedLists.append(SavedList(id: SavedList.makeID(), name: trimmed, items: snapshot))
        state.listRevision += 1
        persistAndSync()
        return .saved
    }

    /// Wie Gesamtliste / `StapleApply`: fehlend anlegen, erledigt wieder öffnen, offen überspringen.
    /// `langfr` aus dem Snapshot wird auf neue, wieder geöffnete und schon offene Treffer geschrieben.
    /// Ersetzt die Liste nicht.
    @discardableResult
    func applySavedList(_ list: SavedList) -> StapleApply.Outcome {
        let result = StapleApply.applyAll(
            list.items,
            items: state.items,
            mappings: state.mappings,
            nextOrd: nextOrd(),
            customs: state.customDepartments,
            applyLangfr: true
        )
        guard result.didChange else { return result }
        state.items = result.items
        state.mappings = result.mappings
        state.listRevision += 1
        persistAndSync()
        return result
    }

    func removeSavedList(id: String) {
        let before = state.savedLists.count
        state.savedLists.removeAll { $0.id == id }
        guard state.savedLists.count != before else { return }
        state.listRevision += 1
        persistAndSync()
    }

    /// Name der Anlass-Liste. Leer/ungültig = no-op; Duplikat-Namen bleiben erlaubt.
    @discardableResult
    func renameSavedList(id: String, name: String) -> Bool {
        guard let trimmed = SavedList.sanitizedName(name) else { return false }
        return mutateSavedList(id: id) { list in
            guard list.name != trimmed else { return false }
            list.name = trimmed
            return true
        }
    }

    /// Artikelname in der Vorlage. Leer = keine Änderung (wie Rename auf der Einkaufsliste).
    @discardableResult
    func renameSavedListItem(id: String, at index: Int, to rawName: String) -> Bool {
        let name = rawName.replacingOccurrences(of: "\\s+", with: " ", options: .regularExpression)
            .trimmingCharacters(in: .whitespacesAndNewlines)
        guard !name.isEmpty else { return false }
        return mutateSavedList(id: id) { list in
            guard list.items.indices.contains(index) else { return false }
            guard list.items[index].name != name else { return false }
            list.items[index].name = name
            state.mappings[DepartmentGuesser.mappingKey(name)] = DepartmentCatalog.resolved(
                list.items[index].dept,
                customs: state.customDepartments
            )
            return true
        }
    }

    /// Abteilung eines Vorlagen-Artikels; schreibt `mappings` wie Stamm.
    @discardableResult
    func setSavedListItemDept(id: String, at index: Int, dept: String) -> Bool {
        guard DepartmentCatalog.isKnown(dept, customs: state.customDepartments) else { return false }
        return mutateSavedList(id: id) { list in
            guard list.items.indices.contains(index) else { return false }
            guard list.items[index].dept != dept else { return false }
            list.items[index].dept = dept
            state.mappings[DepartmentGuesser.mappingKey(list.items[index].name)] = dept
            return true
        }
    }

    @discardableResult
    func removeSavedListItem(id: String, at index: Int) -> Bool {
        mutateSavedList(id: id) { list in
            guard list.items.indices.contains(index) else { return false }
            list.items.remove(at: index)
            return true
        }
    }

    /// Neuen Vorlagen-Artikel anlegen. Abteilung per Guesser; leerer Name = no-op.
    @discardableResult
    func addSavedListItem(id: String, name rawName: String) -> Bool {
        let name = rawName.replacingOccurrences(of: "\\s+", with: " ", options: .regularExpression)
            .trimmingCharacters(in: .whitespacesAndNewlines)
        guard !name.isEmpty else { return false }
        let dept = DepartmentGuesser.guess(name, mappings: state.mappings, customs: state.customDepartments)
        return mutateSavedList(id: id) { list in
            list.items.append(Staple(name: name, dept: dept))
            return true
        }
    }

    /// Mutiert eine gespeicherte Liste; `false` = keine Persistenz.
    @discardableResult
    private func mutateSavedList(id: String, _ body: (inout SavedList) -> Bool) -> Bool {
        guard let idx = state.savedLists.firstIndex(where: { $0.id == id }) else { return false }
        var list = state.savedLists[idx]
        guard body(&list) else { return false }
        state.savedLists[idx] = list
        state.listRevision += 1
        persistAndSync()
        return true
    }

    func createStaple(_ rawName: String) {
        let name = rawName.replacingOccurrences(of: "\\s+", with: " ", options: .regularExpression)
            .trimmingCharacters(in: .whitespacesAndNewlines)
        guard !name.isEmpty else { return }
        let key = DepartmentGuesser.mappingKey(name)
        if state.staples.contains(where: { DepartmentGuesser.mappingKey($0.name) == key }) {
            return
        }
        let dept = DepartmentGuesser.guess(name, mappings: state.mappings, customs: state.customDepartments)
        state.staples.append(Staple(name: name, dept: dept))
        state.listRevision += 1
        persistAndSync()
    }

    func removeStaple(at index: Int) {
        guard state.staples.indices.contains(index) else { return }
        state.staples.remove(at: index)
        state.listRevision += 1
        persistAndSync()
    }

    func setStapleDept(at index: Int, dept: String) {
        guard state.staples.indices.contains(index), DepartmentCatalog.isKnown(dept, customs: state.customDepartments) else { return }
        state.staples[index].dept = dept
        state.mappings[DepartmentGuesser.mappingKey(state.staples[index].name)] = dept
        state.listRevision += 1
        persistAndSync()
    }

    /// SwiftUI-`onMove`: Nutzer-Reihenfolge im `staples`-Array, kein Auto-ABC.
    func moveStaples(from source: IndexSet, to destination: Int) {
        var staples = state.staples
        guard !source.isEmpty else { return }
        for idx in source {
            guard staples.indices.contains(idx) else { return }
        }
        staples.move(fromOffsets: source, toOffset: destination)
        guard staples != state.staples else { return }
        state.staples = staples
        state.listRevision += 1
        persistAndSync()
    }

    func moveStaple(at index: Int, by: Int) {
        guard state.staples.indices.contains(index) else { return }
        let j = index + by
        guard state.staples.indices.contains(j) else { return }
        state.staples.swapAt(index, j)
        state.listRevision += 1
        persistAndSync()
    }

    /// Schreibt `mappings[mappingKey(key)]` — dasselbe Backup-Feld wie die PWA, kein zweites Dictionary.
    func setMapping(_ key: String, dept: String) {
        let mapped = DepartmentGuesser.mappingKey(key)
        guard !mapped.isEmpty, DepartmentCatalog.isKnown(dept, customs: state.customDepartments) else { return }
        guard state.mappings[mapped] != dept else { return }
        state.mappings[mapped] = dept
        state.listRevision += 1
        persistAndSync()
    }

    func removeMapping(_ key: String) {
        guard state.mappings[key] != nil else { return }
        state.mappings.removeValue(forKey: key)
        state.listRevision += 1
        persistAndSync()
    }

    func moveLayoutDept(_ id: String, by: Int) {
        mutateCurrentStoreLayout { StoreLayout.move($0, id: id, by: by, customs: state.customDepartments) }
    }

    func moveLayoutDepts(from source: IndexSet, to destination: Int) {
        mutateCurrentStoreLayout { StoreLayout.moving($0, from: source, to: destination, customs: state.customDepartments) }
    }

    func addLayoutDept(_ id: String) {
        mutateCurrentStoreLayout { StoreLayout.adding(id, to: $0, customs: state.customDepartments) }
    }

    func removeLayoutDept(_ id: String) {
        mutateCurrentStoreLayout { StoreLayout.removing(id, from: $0, customs: state.customDepartments) }
    }

    func resetLayout() {
        mutateCurrentStoreLayout { StoreLayout.reset(storeId: state.currentStoreId, current: $0, customs: state.customDepartments) }
    }

    func createCustomDepartment(_ raw: String) {
        guard let created = DepartmentCatalog.create(title: raw, existing: state.customDepartments) else { return }
        state.customDepartments.append(created)
        state.listRevision += 1
        persistAndSync()
    }

    func renameCustomDepartment(id: String, title: String) {
        guard let next = DepartmentCatalog.rename(id: id, title: title, in: state.customDepartments) else { return }
        guard next != state.customDepartments else { return }
        state.customDepartments = next
        state.listRevision += 1
        persistAndSync()
    }

    func deleteCustomDepartment(id: String) {
        guard state.customDepartments.contains(where: { $0.id == id }) else { return }
        let remaining = state.customDepartments.filter { $0.id != id }
        let remapped = DepartmentCatalog.remappingDeletion(
            id,
            items: state.items,
            staples: state.staples,
            savedLists: state.savedLists,
            mappings: state.mappings,
            stores: state.stores,
            remainingCustoms: remaining
        )
        state.customDepartments = remaining
        state.items = remapped.items
        state.staples = remapped.staples
        state.savedLists = remapped.savedLists
        state.mappings = remapped.mappings
        state.stores = remapped.stores
        state.listRevision += 1
        persistAndSync()
    }

    func createStore(_ rawName: String) {
        guard let created = StoreCatalog.create(name: rawName, copying: state.currentStore, customs: state.customDepartments) else { return }
        state.stores.append(created)
        state.stores = BackupCodec.mergeBuiltinSeeds(state.stores)
        state.currentStoreId = created.id
        state.listRevision += 1
        persistAndSync()
    }

    func deleteStore(id: String) {
        guard let result = StoreCatalog.delete(id: id, stores: state.stores, currentId: state.currentStoreId) else { return }
        guard result.stores != state.stores || result.currentId != state.currentStoreId else { return }
        state.stores = result.stores
        state.currentStoreId = result.currentId
        state.listRevision += 1
        persistAndSync()
    }

    private func mutateCurrentStoreLayout(_ transform: ([String]) -> [String]) {
        guard let idx = state.stores.firstIndex(where: { $0.id == state.currentStoreId }) else { return }
        let next = transform(state.stores[idx].layout)
        guard next != state.stores[idx].layout else { return }
        state.stores[idx].layout = next
        state.listRevision += 1
        persistAndSync()
    }

    func setStore(_ id: String) {
        guard state.stores.contains(where: { $0.id == id }) else { return }
        var next = state
        next.currentStoreId = id
        next.listRevision += 1
        state = next
        persistAndSync()
    }

    func clearDone() {
        let done = state.items.filter(\.done)
        guard !done.isEmpty else { return }
        archiveCompletedItems(done)
        state.items.removeAll { $0.done }
        state.listRevision += 1
        persistAndSync()
    }

    /// Ersetzt den Stand. `imported` / `urgency` / `langfr` bleiben wie im JSON (fehlend = false / normal / false).
    /// Kein Nachstempeln — eigener Backup-Roundtrip und PDF der eigenen Liste markieren nicht.
    func importBackup(_ data: Data) throws {
        var imported = try BackupCodec.decode(data)
        imported.listRevision = max(state.listRevision, imported.listRevision) + 1
        state = imported
        lastError = nil
        persistAndSync()
    }

    func importBackup(from url: URL) throws {
        let scoped = url.startAccessingSecurityScopedResource()
        defer { if scoped { url.stopAccessingSecurityScopedResource() } }
        let data = try Data(contentsOf: url)
        try importBackup(data)
    }

    func exportBackup() throws -> Data {
        try BackupCodec.encodeExport(state)
    }

    func exportArchive() throws -> Data {
        try CompletedItemArchive.encodeEinkauf()
    }

    /// Offene Kopie auf die Live-Liste. Neue `id`; Archiv bleibt unangetastet.
    @discardableResult
    func restoreFromArchive(_ snapshot: Item) -> String? {
        let name = snapshot.name.replacingOccurrences(of: "\\s+", with: " ", options: .regularExpression)
            .trimmingCharacters(in: .whitespacesAndNewlines)
        guard !name.isEmpty else { return nil }
        let now = Date.nowEpochMillis
        let used = Set(state.items.map(\.id))
        var newId = Item.makeID()
        while used.contains(newId) { newId = Item.makeID() }
        state.items.append(
            Item(
                id: newId,
                name: name,
                dept: DepartmentCatalog.resolved(snapshot.dept, customs: state.customDepartments),
                done: false,
                added: now,
                ord: nextOrd(),
                doneChangedAt: now,
                imported: false,
                urgency: snapshot.urgency,
                langfr: snapshot.langfr
            )
        )
        state.listRevision += 1
        persistAndSync()
        return newId
    }

    func applyRemoteSnapshot(_ incoming: AppState) {
        let merged = StateMerge.merge(local: state, remote: incoming)
        guard merged != state else { return }
        state = merged
        persistQuietly()
#if os(iOS) || os(watchOS)
        if merged.listRevision > incoming.listRevision || hasNewerDones(local: merged, remote: incoming) {
            sync?.broadcast(merged)
        }
#endif
    }

    func snapshotForPeer() -> AppState { state }

#if os(iOS) || os(watchOS)
    private func hasNewerDones(local: AppState, remote: AppState) -> Bool {
        let remoteById = Dictionary(uniqueKeysWithValues: remote.items.map { ($0.id, $0) })
        for item in local.items {
            let localAt = item.doneChangedAt ?? 0
            let remoteAt = remoteById[item.id]?.doneChangedAt ?? 0
            if localAt > remoteAt { return true }
        }
        return false
    }
#endif

    private func archiveCompletedItems(_ items: [Item]) {
        CompletedItemArchive.appendEinkauf(items)
    }

    private func nextOrd() -> Double {
        (state.items.map(\.sortOrd).max() ?? 0) + 1
    }

    private func persistAndSync() {
        persistQuietly()
        NotificationCenter.default.post(name: .einkaufStateDidChangeOnDisk, object: nil)
#if os(iOS) || os(watchOS)
        sync?.broadcast(state)
#endif
    }

    private func rebuildDerived() {
        groups = state.grouped()
    }

    private func persistQuietly() {
        rebuildDerived()
        saveTask?.cancel()
        let snapshot = state
        saveTask = Task {
            try? await Task.sleep(nanoseconds: 80_000_000)
            guard !Task.isCancelled else { return }
            Persistence.save(snapshot)
#if os(watchOS)
            WatchComplicationReload.timelines()
#endif
        }
        Persistence.save(state)
#if os(watchOS)
        WatchComplicationReload.timelines()
#endif
#if os(iOS)
        // Ein Request; HomeWidgetReload coalesct sofort+80ms und Store-übergreifende Bursts.
        HomeWidgetReload.timelines()
#endif
    }
}
