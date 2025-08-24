
# Security & Isolation Notes

- The application is intentionally vulnerable for teaching. Only run in isolated/testing environments.
- Database is generated at build / create_db.py time and included in the package. Do not publish publicly.
- Admin execution endpoint (`/admin/view_feedback?run=1`) executes user feedback content for demonstration — disabled by default unless explicitly used.
- Recommended: run with Docker on an isolated network and avoid publishing ports to public interfaces.
