import Foundation
import Combine

struct Note: Decodable, Identifiable, Sendable {
    let id: Int
    let body: String
    let preview: String
}

protocol NoteSource: Sendable {
    func latest() async throws -> [Note]
}

struct HTTPNoteSource: NoteSource {
    let session: URLSession
    let endpoint: URL

    func latest() async throws -> [Note] {
        let request = URLRequest(url: endpoint, cachePolicy: .reloadIgnoringLocalCacheData,
                                 timeoutInterval: 8)
        let (data, response) = try await session.data(for: request)
        guard (response as? HTTPURLResponse)?.statusCode == 200 else {
            throw URLError(.badServerResponse)
        }
        return try JSONDecoder().decode([Note].self, from: data)
    }
}

@MainActor
final class NotesModel: ObservableObject {
    @Published private(set) var notes: [Note] = []
    @Published private(set) var busy = false
    @Published private(set) var errorMessage: String?
    private let source: any NoteSource

    init(source: any NoteSource) {
        self.source = source
    }

    func refresh() async {
        guard !busy else { return }
        busy = true
        defer { busy = false }
        do {
            let latest = try await source.latest()
            try Task.checkCancellation()
            notes = latest
            errorMessage = nil
        } catch {
            if !Task.isCancelled {
                errorMessage = "Couldn’t refresh. Check the local server."
            }
        }
    }
}
