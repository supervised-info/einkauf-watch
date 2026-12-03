import SwiftUI
import UniformTypeIdentifiers

struct ContentView: View {
    @EnvironmentObject private var store: ShoppingStore
    @EnvironmentObject private var appearance: AppearanceSettings
    @Environment(\.einkaufTheme) private var theme
    @State private var draft = ""
    @State private var showImporter = false
    @State private var showListFileImporter = false
    @State private var showInboxImporter = false
    @State private var inboxDisplayName = InboxBookmarkStore.displayName
    @State private var inboxRetrieve: InboxRetrieveSession?
    @State private var showExporter = false
    @State private var exportDocument = BackupFileDocument(data: Data())
    @State private var shareItem: BackupShareItem?
    @State private var alertMessage: String?
    @State private var showSaveListPrompt = false
    @State private var saveListName = ""
    @State private var renamingID: String?
    @State private var renameDraft = ""
    @FocusState private var renameFocused: Bool
    /// Nur iPhone-UserDefaults — nicht im Backup, nicht zur Watch.
    @AppStorage("einkauf.iphone.hideCompleted") private var hideCompleted = false
    /// Drei-Zustands-Filter `langfr`. Nur iPhone-UserDefaults — nicht im Backup, nicht zur Watch.
    @AppStorage("einkauf.iphone.langfrFilter") private var langfrFilterRaw = LangfrFilter.alle.rawValue

    private var langfrFilter: LangfrFilter {
        LangfrFilter(rawValue: langfrFilterRaw) ?? .alle
    }

    private var visibleWalkRows: [WalkListRow] {
        store.walkListRows(hidingCompleted: hideCompleted, langfr: langfrFilter)
    }

    private var visibleEditRows: [ItemEditing.Row] {
        store.editRows(langfr: langfrFilter)
    }

    /// Auge blendet nur Erledigte aus, der Stundenglas-Filter lässt noch Zeilen übrig.
    private var walkEmptyBecauseCompleted: Bool {
        store.walkMode
            && hideCompleted
            && visibleWalkRows.isEmpty
            && !store.walkListRows(hidingCompleted: false, langfr: langfrFilter).isEmpty
    }

    var body: some View {
        NavigationStack {
            Group {
                if store.groups.isEmpty {
                    ContentUnavailableView("Noch nichts auf der Liste.", systemImage: "basket", description: Text("Artikel hinzufügen oder ein Backup importieren."))
                        .foregroundStyle(theme.ink)
                } else if store.walkMode && visibleWalkRows.isEmpty {
                    ContentUnavailableView(
                        walkEmptyBecauseCompleted ? "Erledigte ausgeblendet." : langfrFilter.emptyTitle,
                        systemImage: walkEmptyBecauseCompleted ? "eye.slash" : langfrFilter.systemImage
                    )
                    .foregroundStyle(theme.ink)
                } else if !store.walkMode && visibleEditRows.isEmpty {
                    ContentUnavailableView(langfrFilter.emptyTitle, systemImage: langfrFilter.systemImage)
                        .foregroundStyle(theme.ink)
                } else {
                    list
                }
            }
            .background(theme.paper)
            .navigationTitle("")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar { toolbar }
            .safeAreaInset(edge: .bottom, spacing: 0) { addBar }
            .fileImporter(isPresented: $showImporter, allowedContentTypes: [.json], allowsMultipleSelection: false) { result in
                handleImport(result)
            }
            .background {
                Color.clear
                    .fileImporter(
                        isPresented: $showInboxImporter,
                        allowedContentTypes: Self.inboxContentTypes,
                        allowsMultipleSelection: false
                    ) { result in
                        handleInboxConnect(result)
                    }
            }
            .background {
                Color.clear
                    .fileImporter(
                        isPresented: $showListFileImporter,
                        allowedContentTypes: Self.listFileContentTypes,
                        allowsMultipleSelection: false
                    ) { result in
                        handleListFileImport(result)
                    }
            }
            .fileExporter(isPresented: $showExporter, document: exportDocument, contentType: .json, defaultFilename: "einkauf-backup") { result in
                if case .failure(let error) = result {
                    alertMessage = error.localizedDescription
                }
            }
            .alert("Hinweis", isPresented: Binding(get: { alertMessage != nil }, set: { if !$0 { alertMessage = nil } })) {
                Button("OK", role: .cancel) { alertMessage = nil }
            } message: {
                Text(alertMessage ?? "")
            }
            .alert("Einkaufsliste speichern", isPresented: $showSaveListPrompt) {
                TextField("Name, z. B. Grillen", text: $saveListName)
                Button("Speichern") { commitSaveList() }
                Button("Abbrechen", role: .cancel) { saveListName = "" }
            } message: {
                Text("Die aktuellen Artikel werden unter diesem Namen gespeichert.")
            }
            .onChange(of: store.lastError) { _, new in
                if let new { alertMessage = new }
            }
            .onChange(of: saveListName) { _, value in
                if value.count > SavedList.nameMax {
                    saveListName = String(value.prefix(SavedList.nameMax))
                }
            }
            .sheet(item: $shareItem) { item in
                ShareSheet(url: item.url)
                    .ignoresSafeArea()
            }
            .sheet(item: $inboxRetrieve) { session in
                InboxRetrieveSheet(
                    items: session.items,
                    onConfirm: { selected in
                        confirmInboxRetrieve(session: session, selectedOffsets: selected)
                    },
                    onDeleteRemaining: { remaining in
                        rewriteInboxRetrieve(session: session, remainingItems: remaining)
                    }
                )
                .environment(\.einkaufTheme, theme)
                .preferredColorScheme(appearance.preferredColorScheme)
                .einkaufScreen(theme)
            }
        }
    }

    private var list: some View {
        Group {
            if store.walkMode {
                walkList
            } else {
                editList
            }
        }
        .id(store.walkMode ? "einkauf-walk" : "einkauf-edit")
    }

    /// Geh-Modus: Langdruck-Ziehen ohne Edit-Chrome (iOS 17, `.onMove` ohne `editMode` active).
    /// Indizes sind die sichtbare Liste: das Auge darf Erledigte ausblenden, das Stundenglas nicht.
    private var walkList: some View {
        List {
            ForEach(visibleWalkRows) { row in
                switch row.line {
                case .header(_, let dept):
                    walkHeader(dept)
                        .moveDisabled(true)
                        .deleteDisabled(true)
                        .swipeActions(edge: .trailing, allowsFullSwipe: false) {
                            EmptyView()
                        }
                case .item(_, let item):
                    walkRow(item)
                        .moveDisabled(langfrFilter != .alle)
                        .deleteDisabled(true)
                        .swipeActions(edge: .trailing, allowsFullSwipe: false) {
                            EmptyView()
                        }
                }
            }
            .onMove { source, destination in
                guard langfrFilter == .alle else { return }
                store.moveWalkRows(from: source, to: destination, hidingCompleted: hideCompleted)
            }
        }
        .listStyle(.insetGrouped)
        .einkaufListChrome()
        .id("walk|\(store.state.currentStoreId)|\(store.state.currentStore.layout.joined())")
    }

    /// Flache Liste: Überschriften sind nicht verschiebbar, Artikel können in jede sichtbare
    /// Abteilung (inkl. vor/nach). Per-Section-`onMove` kann das in SwiftUI nicht.
    private var editList: some View {
        List {
            ForEach(store.editRows(langfr: langfrFilter)) { row in
                switch row {
                case .header(_, let dept):
                    Text(store.departmentTitle(dept))
                        .font(.subheadline.weight(.semibold))
                        .foregroundStyle(theme.muted)
                        .textCase(.uppercase)
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .listRowInsets(EdgeInsets(top: 18, leading: 16, bottom: 6, trailing: 16))
                        .listRowBackground(Color.clear)
                        .listRowSeparator(.hidden)
                        .moveDisabled(true)
                        .deleteDisabled(true)
                        .accessibilityAddTraits(.isHeader)
                        .accessibilityLabel(store.departmentTitle(dept))
                case .item(_, let item):
                    editRow(item)
                        .moveDisabled(langfrFilter != .alle)
                }
            }
            .onMove { source, destination in
                guard langfrFilter == .alle else { return }
                store.moveEditRows(from: source, to: destination)
            }
            .onDelete { store.deleteEditRows(at: $0, langfr: langfrFilter) }
        }
        .listStyle(.insetGrouped)
        .einkaufListChrome()
        .environment(\.editMode, .constant(.active))
        .id("edit|\(store.state.currentStoreId)|\(store.state.currentStore.layout.joined())")
    }

    private func walkHeader(_ dept: String) -> some View {
        Text(store.departmentTitle(dept))
            .font(.subheadline.weight(.semibold))
            .foregroundStyle(theme.muted)
            .textCase(.uppercase)
            .frame(maxWidth: .infinity, alignment: .leading)
            .listRowInsets(EdgeInsets(top: 18, leading: 16, bottom: 6, trailing: 16))
            .listRowBackground(Color.clear)
            .listRowSeparator(.hidden)
            .deleteDisabled(true)
            .swipeActions(edge: .trailing, allowsFullSwipe: false) {
                EmptyView()
            }
            .accessibilityAddTraits(.isHeader)
            .accessibilityLabel(store.departmentTitle(dept))
    }

    private func walkRow(_ item: Item) -> some View {
        HStack(spacing: 10) {
            Button {
                store.toggle(item.id)
            } label: {
                Image(systemName: item.done ? "checkmark.circle.fill" : "circle")
                    .font(.title2)
                    .foregroundStyle(item.done ? theme.good : theme.muted)
            }
            .buttonStyle(.borderless)
            .accessibilityLabel(item.done ? "Erledigt: \(item.name)" : "Offen: \(item.name)")

            Text(item.name)
                .foregroundStyle(theme.ink)
                .strikethrough(item.done, color: theme.muted)
                .frame(maxWidth: .infinity, alignment: .leading)

            ItemLangfrChip(langfr: item.langfr, theme: theme) {
                store.toggleItemLangfr(item.id)
            }
            ItemUrgencyChip(urgency: item.urgency, theme: theme) {
                store.cycleItemUrgency(item.id)
            }
            ItemImportedMark(imported: item.imported, theme: theme)
        }
        .padding(.vertical, 4)
        .einkaufRowChrome()
        .deleteDisabled(true)
        .swipeActions(edge: .trailing, allowsFullSwipe: false) {
            EmptyView()
        }
    }

    private func editRow(_ item: Item) -> some View {
        HStack(spacing: 10) {
            Button {
                store.toggle(item.id)
            } label: {
                Image(systemName: item.done ? "checkmark.circle.fill" : "circle")
                    .font(.title2)
                    .foregroundStyle(item.done ? theme.good : theme.muted)
            }
            .buttonStyle(.borderless)
            .accessibilityLabel(item.done ? "Erledigt: \(item.name)" : "Offen: \(item.name)")

            VStack(alignment: .leading, spacing: 6) {
                if renamingID == item.id {
                    TextField("Name", text: $renameDraft)
                        .textFieldStyle(.plain)
                        .focused($renameFocused)
                        .submitLabel(.done)
                        .onSubmit(commitRename)
                        .onChange(of: renameFocused) { _, focused in
                            if !focused { commitRename() }
                        }
                        .strikethrough(item.done, color: theme.muted)
                        .frame(maxWidth: .infinity, alignment: .leading)
                } else {
                    Button {
                        beginRename(item)
                    } label: {
                        Text(item.name)
                            .foregroundStyle(theme.ink)
                            .strikethrough(item.done, color: theme.muted)
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .multilineTextAlignment(.leading)
                    }
                    .buttonStyle(.plain)
                    .accessibilityLabel("Umbenennen: \(item.name)")
                }

                DepartmentIdPicker(
                    label: "Abteilung",
                    selection: Binding(
                        get: { store.state.resolveDept(item.dept) },
                        set: { store.setItemDept(item.id, dept: $0) }
                    ),
                    customs: store.state.customDepartments
                )
                .labelsHidden()
                .frame(maxWidth: .infinity, alignment: .leading)
                .accessibilityLabel("Abteilung für \(item.name)")
            }
            .frame(maxWidth: .infinity, alignment: .leading)

            ItemLangfrChip(langfr: item.langfr, theme: theme) {
                store.toggleItemLangfr(item.id)
            }
            ItemUrgencyChip(urgency: item.urgency, theme: theme) {
                store.cycleItemUrgency(item.id)
            }
            ItemImportedMark(imported: item.imported, theme: theme)
        }
        .padding(.vertical, 2)
        .einkaufRowChrome()
    }

    private func beginRename(_ item: Item) {
        renamingID = item.id
        renameDraft = item.name
        renameFocused = true
    }

    private func commitRename() {
        guard let id = renamingID else { return }
        store.renameItem(id, to: renameDraft)
        renamingID = nil
        renameFocused = false
        renameDraft = ""
    }

    @ToolbarContentBuilder
    private var toolbar: some ToolbarContent {
        ToolbarItem(placement: .topBarLeading) {
            Menu {
                ForEach(store.stores) { s in
                    Button {
                        store.setStore(s.id)
                    } label: {
                        if s.id == store.state.currentStoreId {
                            Label(s.name, systemImage: "checkmark")
                        } else {
                            Text(s.name)
                        }
                    }
                }
            } label: {
                Text(store.state.iphoneStoreLabel(langfr: langfrFilter))
                    .einkaufToolbarChrome()
                    .lineLimit(1)
                    .minimumScaleFactor(0.65)
            }
            .layoutPriority(-1)
            .accessibilityLabel("Laden")
            .accessibilityValue(store.state.iphoneStoreAccessibilityValue(langfr: langfrFilter))
        }
        ToolbarItem(placement: .topBarTrailing) {
            Button {
                hideCompleted.toggle()
            } label: {
                Image(systemName: hideCompleted ? "eye.slash" : "eye")
                    .einkaufToolbarChrome()
            }
            .accessibilityLabel(hideCompleted ? "Erledigte einblenden" : "Erledigte ausblenden")
        }
        ToolbarItem(placement: .topBarTrailing) {
            Button {
                langfrFilterRaw = langfrFilter.next.rawValue
            } label: {
                Image(systemName: langfrFilter.systemImage)
                    .einkaufToolbarChrome()
                    .rotationEffect(.degrees(langfrFilter.symbolRotationDegrees))
            }
            .accessibilityLabel(langfrFilter.accessibilityLabel)
        }
        ToolbarItem(placement: .topBarTrailing) {
            Button(store.walkMode ? "Edit" : "Show") {
                if store.walkMode == false {
                    commitRename()
                }
                store.toggleWalkMode()
            }
            .einkaufToolbarChrome()
            .accessibilityLabel(store.walkMode ? "Edit" : "Show")
            .accessibilityAddTraits(store.walkMode ? .isSelected : [])
        }
        ToolbarItem(placement: .topBarTrailing) {
            Menu {
                Button("Liste hinzufügen", systemImage: "doc.badge.plus") {
                    showListFileImporter = true
                }
                Button("Backup importieren…", systemImage: "square.and.arrow.down") {
                    showImporter = true
                }
                Button("Backup exportieren…", systemImage: "square.and.arrow.up") {
                    do {
                        exportDocument = BackupFileDocument(data: try store.exportBackup())
                        showExporter = true
                    } catch {
                        alertMessage = error.localizedDescription
                    }
                }
                Button("Backup teilen", systemImage: "square.and.arrow.up.on.square") {
                    shareBackup()
                }
                Button("Liste teilen", systemImage: "list.bullet.rectangle") {
                    shareList()
                }
                Button("Einkaufsliste speichern", systemImage: "bookmark") {
                    beginSaveList()
                }
                Menu("Gespeicherte Listen") {
                    if store.savedLists.isEmpty {
                        Button("Keine gespeicherten Listen") {}
                            .disabled(true)
                    } else {
                        ForEach(store.savedLists) { list in
                            Button(list.name) { store.applySavedList(list) }
                        }
                    }
                }
                Menu("Stamm") {
                    Button("Gesamtliste") {
                        store.applyAllStaples()
                    }
                    if !store.staples.isEmpty {
                        Divider()
                        ForEach(Array(store.staples.enumerated()), id: \.offset) { _, staple in
                            Button(staple.name) { store.applyStaple(staple) }
                        }
                    }
                }
                Button("Erledigte löschen", systemImage: "trash") {
                    store.clearDone()
                }
                Button("Inbox verbinden…", systemImage: "tray.and.arrow.down") {
                    showInboxImporter = true
                }
                Button("Inbox abrufen", systemImage: "arrow.down.doc") {
                    retrieveInbox()
                }
                if let name = inboxDisplayName {
                    Text(name)
                        .foregroundStyle(.secondary)
                }
            } label: {
                Image(systemName: "ellipsis.circle")
                    .einkaufToolbarChrome()
            }
            .accessibilityLabel("Mehr")
        }
    }

    private var addBar: some View {
        HStack(spacing: 8) {
            TextField("Milch, Äpfel, Klopapier…", text: $draft)
                .textFieldStyle(.roundedBorder)
                .submitLabel(.done)
                .onSubmit(submit)
            Button("Hinzufügen", action: submit)
                .buttonStyle(.borderedProminent)
                .disabled(draft.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
        }
        .padding(.horizontal, 16)
        .padding(.vertical, 10)
        .background(theme.paper2)
        .overlay(alignment: .top) {
            Rectangle()
                .fill(theme.rule)
                .frame(height: 1)
        }
    }

    private func submit() {
        store.addItem(draft)
        draft = ""
    }

    private func beginSaveList() {
        if store.state.items.isEmpty {
            alertMessage = "Die Liste ist leer."
            return
        }
        saveListName = ""
        showSaveListPrompt = true
    }

    private func commitSaveList() {
        switch store.saveCurrentList(name: saveListName) {
        case .saved:
            break
        case .emptyList:
            alertMessage = "Die Liste ist leer."
        case .invalidName:
            alertMessage = "Bitte einen Namen eingeben."
        }
        saveListName = ""
    }

    private func shareBackup() {
        do {
            let data = try store.exportBackup()
            let url = try BackupShare.writeTempFile(data: data)
            guard FileManager.default.fileExists(atPath: url.path) else {
                alertMessage = "Backup-Datei konnte nicht erzeugt werden."
                return
            }
            shareItem = BackupShareItem(url: url)
        } catch {
            alertMessage = error.localizedDescription
        }
    }

    private func shareList() {
        do {
            let groups = ListGrouping.visibleGroups(
                store.groups,
                hidingCompleted: hideCompleted,
                langfr: langfrFilter
            )
            let data = try ListPDF.render(
                groups: groups,
                storeName: store.state.currentStore.name,
                progressLabel: ListGrouping.progressLabel(groups: groups),
                colors: ThemeRGB.tokens(palette: appearance.palette, dark: false),
                langfr: langfrFilter
            )
            let url = try ListShare.writeTempFile(data: data, storeName: store.state.currentStore.name)
            guard FileManager.default.fileExists(atPath: url.path) else {
                alertMessage = "PDF-Datei konnte nicht erzeugt werden."
                return
            }
            shareItem = BackupShareItem(url: url)
        } catch {
            alertMessage = error.localizedDescription
        }
    }

    private static let inboxContentTypes: [UTType] = {
        var types: [UTType] = [.plainText, .text]
        if let txt = UTType(filenameExtension: "txt") {
            types.append(txt)
        }
        return types
    }()

    /// System-Picker: `.txt` und `.md`. Endung wird danach noch geprüft.
    private static let listFileContentTypes: [UTType] = {
        var types: [UTType] = []
        if let txt = UTType(filenameExtension: "txt") {
            types.append(txt)
        } else {
            types.append(.plainText)
        }
        if let md = UTType(filenameExtension: "md") {
            types.append(md)
        }
        return types.isEmpty ? [.plainText] : types
    }()

    private func handleListFileImport(_ result: Result<[URL], Error>) {
        switch result {
        case .failure(let error):
            if Self.isUserCancellation(error) { return }
            alertMessage = error.localizedDescription
        case .success(let urls):
            guard let url = urls.first else { return }
            guard ShoppingListImport.allowedPathExtension(url.pathExtension) else {
                alertMessage = "Nur .txt- und .md-Dateien."
                return
            }
            do {
                let outcome = try store.appendItems(fromListFileAt: url)
                alertMessage = ShoppingListImport.confirmation(
                    added: outcome.added,
                    skippedDuplicates: outcome.skippedDuplicates
                )
            } catch {
                alertMessage = error.localizedDescription
            }
        }
    }

    private static func isUserCancellation(_ error: Error) -> Bool {
        if error is CancellationError { return true }
        let ns = error as NSError
        return ns.domain == NSCocoaErrorDomain && ns.code == NSUserCancelledError
    }

    private func handleInboxConnect(_ result: Result<[URL], Error>) {
        switch result {
        case .failure(let error):
            alertMessage = error.localizedDescription
        case .success(let urls):
            guard let url = urls.first else { return }
            do {
                try InboxBookmarkStore.connect(url: url)
                inboxDisplayName = InboxBookmarkStore.displayName
                alertMessage = "Inbox verbunden."
            } catch {
                InboxBookmarkStore.clear()
                inboxDisplayName = nil
                alertMessage = error.localizedDescription
            }
        }
    }

    private func retrieveInbox() {
        guard InboxBookmarkStore.hasBookmark else {
            alertMessage = "Zuerst Inbox verbinden…"
            return
        }
        Task {
            do {
                let session = try await InboxBookmarkStore.beginRetrieve()
                guard !session.items.isEmpty else {
                    session.stopAccess()
                    alertMessage = InboxParser.retrieveConfirmation(addedCount: 0)
                    return
                }
                inboxRetrieve = session
            } catch {
                if let inboxError = error as? InboxBookmarkError, inboxError == .stale {
                    InboxBookmarkStore.clear()
                    inboxDisplayName = nil
                }
                alertMessage = error.localizedDescription
            }
        }
    }

    private func confirmInboxRetrieve(session: InboxRetrieveSession, selectedOffsets: Set<Int>) {
        let partition = InboxParser.partition(items: session.items, selectedOffsets: selectedOffsets)
        guard !partition.selected.isEmpty else {
            alertMessage = InboxParser.noneSelectedMessage()
            return
        }
        do {
            let added = store.addItems(fromSpeech: InboxParser.speechText(from: partition.selected), imported: true)
            try session.rewriteRemaining(partition.remainder)
            session.stopAccess()
            inboxRetrieve = nil
            alertMessage = InboxParser.retrieveConfirmation(addedCount: added)
        } catch {
            session.stopAccess()
            inboxRetrieve = nil
            alertMessage = error.localizedDescription
        }
    }

    /// Löschen im Sheet: Datei sofort auf die restlichen Zeilen kürzen, ohne Import.
    private func rewriteInboxRetrieve(session: InboxRetrieveSession, remainingItems: [String]) -> String? {
        do {
            try session.rewriteRemaining(remainingItems)
            if remainingItems.isEmpty {
                session.stopAccess()
                inboxRetrieve = nil
            }
            return nil
        } catch {
            return error.localizedDescription
        }
    }

    private func handleImport(_ result: Result<[URL], Error>) {
        switch result {
        case .failure(let error):
            alertMessage = error.localizedDescription
        case .success(let urls):
            guard let url = urls.first else { return }
            do {
                try store.importBackup(from: url)
            } catch {
                alertMessage = error.localizedDescription
            }
        }
    }
}

struct BackupFileDocument: FileDocument {
    static var readableContentTypes: [UTType] { [.json] }
    static var writableContentTypes: [UTType] { [.json] }

    var data: Data

    init(data: Data) {
        self.data = data
    }

    init(configuration: ReadConfiguration) throws {
        data = configuration.file.regularFileContents ?? Data()
    }

    func fileWrapper(configuration: WriteConfiguration) throws -> FileWrapper {
        FileWrapper(regularFileWithContents: data)
    }
}

#Preview {
    ContentView()
        .environmentObject(ShoppingStore(state: .seed, enableSync: false))
        .environmentObject(AppearanceSettings())
        .environment(\.einkaufTheme, ThemeTokens.make(palette: .vintage, scheme: .light))
}
