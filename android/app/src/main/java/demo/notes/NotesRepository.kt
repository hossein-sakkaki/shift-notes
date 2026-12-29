package demo.notes

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import java.net.HttpURLConnection
import java.net.URL

data class Note(val id: Long, val body: String, val ready: Boolean)

interface NotesRepository {
    suspend fun latest(): List<Note>
}

class HttpNotesRepository : NotesRepository {
    override suspend fun latest(): List<Note> = withContext(Dispatchers.IO) {
        val connection = URL("http://10.0.2.2:8000/notes/").openConnection() as HttpURLConnection
        try {
            connection.connectTimeout = 5000
            connection.readTimeout = 5000
            check(connection.responseCode == 200)
            val rows = JSONArray(connection.inputStream.bufferedReader().use { it.readText() })
            List(rows.length()) { i ->
                val row = rows.getJSONObject(i)
                Note(row.getLong("id"), row.getString("body"), row.getString("preview").isNotEmpty())
            }
        } finally {
            connection.disconnect()
        }
    }
}
