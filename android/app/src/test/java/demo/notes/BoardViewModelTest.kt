package demo.notes

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test
import java.io.IOException

@OptIn(ExperimentalCoroutinesApi::class)
class BoardViewModelTest {
    private val main = StandardTestDispatcher()
    private var attempts = 0
    private val feed = object : NotesRepository {
        override suspend fun latest(): List<Note> {
            attempts++
            if (attempts == 2) throw IOException("Offline")
            return listOf(Note(attempts.toLong(), "Reception", true))
        }
    }

    @Before fun setUp() { Dispatchers.setMain(main) }
    @After fun tearDown() { Dispatchers.resetMain() }

    @Test fun overlappingRefreshDoesNotStartAnotherRequest() {
        val model = BoardViewModel(feed)
        assertTrue(model.state.value.loading)
        model.refresh()
        main.scheduler.advanceUntilIdle()
        assertEquals(1, attempts)
        assertFalse(model.state.value.loading)
        assertEquals(1L, model.state.value.notes.single().id)
    }

    @Test fun offlineRefreshKeepsTheListAndRetryClearsTheError() {
        val model = BoardViewModel(feed)
        main.scheduler.advanceUntilIdle()
        model.refresh()
        main.scheduler.advanceUntilIdle()
        assertTrue(model.state.value.failed)
        assertFalse(model.state.value.loading)
        assertEquals(1L, model.state.value.notes.single().id)
        model.refresh()
        main.scheduler.advanceUntilIdle()
        assertFalse(model.state.value.failed)
        assertEquals(3L, model.state.value.notes.single().id)
    }
}
