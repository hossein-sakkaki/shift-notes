import XCTest

final class HandoffUITests: XCTestCase {
    @MainActor
    func testLatestHandoffIsVisibleOnLaunch() {
        let app = XCUIApplication()
        app.launch()
        let handoff = app.staticTexts["Leave the key at reception."]
        XCTAssertTrue(handoff.waitForExistence(timeout: 15))
    }
}
