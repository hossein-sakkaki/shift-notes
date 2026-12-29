import SwiftUI
import Foundation

@MainActor
struct Board: View {
    @StateObject private var model = NotesModel(source: HTTPNoteSource(
        session: .shared,
        endpoint: URL(string: "http://localhost:8000/notes/")!
    ))

    var body: some View {
        NavigationStack {
            List {
                if let error = model.errorMessage {
                    Section {
                        Text(error)
                        Button("Try again") { Task { await model.refresh() } }
                    }
                }
                if model.notes.isEmpty && !model.busy && model.errorMessage == nil {
                    Text("Leave a note in the web app, then pull to refresh.")
                }
                ForEach(model.notes) { note in
                    VStack(alignment: .leading, spacing: 8) {
                        Text("HANDOFF #\(note.id)").font(.caption.bold()).foregroundStyle(.teal)
                        Text(note.body)
                        if note.preview.isEmpty {
                            Text("Preparing preview…").font(.caption)
                        }
                    }.padding(.vertical, 6)
                }
            }
            .navigationTitle("Shift notes")
            .overlay { if model.busy && model.notes.isEmpty { ProgressView() } }
            .refreshable { await model.refresh() }
            .task { await model.refresh() }
        }
    }

}

@main
struct ShiftNotes: App {
    var body: some Scene { WindowGroup { Board() } }
}
