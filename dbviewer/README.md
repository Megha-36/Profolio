# dbviewer

Browse the Pinecone RAG index. Run these from the project root (needs
`PINECONE_API_KEY` in `.env` and a built index):

| Command | What it does |
| ------- | ------------ |
| `python dbviewer/view_db.py` | List all chunks (id, source file, word count, preview) |
| `python dbviewer/view_db.py show <chunk-id>` | Print the full text of one chunk |
| `python dbviewer/view_db.py search "garbage collection in python"` | Run a similarity search against the index |
| `python dbviewer/view_db.py search "what is ACID?" -k 3` | Search with 3 results instead of 5 |
| `python dbviewer/view_db.py dump` | Save everything (text + full vectors) to `db_dump.json` |

If it says no vectors are stored, build the index first: `

