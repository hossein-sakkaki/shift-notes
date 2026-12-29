package demo.notes

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

data class BoardState(
    val notes: List<Note> = emptyList(),
    val loading: Boolean = false,
    val failed: Boolean = false,
)

class BoardViewModel(private val repository: NotesRepository) : ViewModel() {
    private val _state = MutableStateFlow(BoardState())
    val state = _state.asStateFlow()

    init { refresh() }

    fun refresh() {
        if (_state.value.loading) return
        val previous = _state.value
        _state.value = previous.copy(loading = true, failed = false)
        viewModelScope.launch {
            try {
                _state.value = BoardState(notes = repository.latest())
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (_: Exception) {
                // Keep the last handoff readable while the server is unavailable.
                _state.value = previous.copy(failed = true)
            }
        }
    }
}
