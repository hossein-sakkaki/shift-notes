import XCTest
@testable import ShiftNotes

private actor FlakyFeed: NoteSource {
    var attempts = 0

    func latest() async throws -> [Note] {
        attempts += 1
        if attempts == 2 { throw URLError(.timedOut) }
        return [Note(id: attempts, body: "Handoff", preview: "Handoff")]
    }
}

final class NotesModelTests: XCTestCase {
    @MainActor
    func testFailedRefreshKeepsTheLastNoteUntilRecovery() async {
        let model = NotesModel(source: FlakyFeed())
        await model.refresh()
        XCTAssertEqual(model.notes.first?.id, 1)
        await model.refresh()
        XCTAssertEqual(model.notes.first?.id, 1)
        XCTAssertNotNil(model.errorMessage)
        XCTAssertFalse(model.busy)
        await model.refresh()
        XCTAssertEqual(model.notes.first?.id, 3)
        XCTAssertNil(model.errorMessage)
    }

    @MainActor
    func testLiveDjangoFeed() async throws {
        let url = try XCTUnwrap(URL(string: "http://localhost:8000/notes/"))
        let model = NotesModel(source: HTTPNoteSource(session: .shared, endpoint: url))
        await model.refresh()
        XCTAssertNil(model.errorMessage)
        XCTAssertEqual(model.notes.first?.body, "Leave the key at reception.")
        XCTAssertEqual(model.notes.first?.preview, "Leave the key at reception.")
        XCTAssertFalse(model.busy)
    }
}
