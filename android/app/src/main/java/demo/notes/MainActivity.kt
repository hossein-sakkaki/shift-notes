package demo.notes

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.activity.viewModels
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.initializer
import androidx.lifecycle.viewmodel.viewModelFactory

class MainActivity : ComponentActivity() {
    private val model: BoardViewModel by viewModels {
        viewModelFactory { initializer { BoardViewModel(HttpNotesRepository()) } }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            val state by model.state.collectAsStateWithLifecycle()
            MaterialTheme { Board(state, model::refresh) }
        }
    }
}

@Composable
private fun Board(state: BoardState, refresh: () -> Unit) {
    val (notes, loading, failed) = state
    Column(Modifier.fillMaxSize().safeDrawingPadding().padding(20.dp),
           verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("Shift notes", style = MaterialTheme.typography.headlineLarge)
        Button(onClick = refresh, enabled = !loading) {
            Text(if (failed) "Try again" else "Refresh")
        }
        when {
            loading -> LinearProgressIndicator()
            failed -> Text("Couldn’t refresh. Check the local server.")
            notes.isEmpty() -> Text("Leave a note in the web app, then refresh.")
        }
        LazyColumn {
            items(notes, key = { it.id }) { note ->
                Text("HANDOFF #${note.id}", style = MaterialTheme.typography.labelMedium)
                Text(note.body, Modifier.padding(vertical = 8.dp))
                if (!note.ready) Text("Preparing preview…")
                HorizontalDivider(Modifier.padding(vertical = 12.dp))
            }
        }
    }
}
