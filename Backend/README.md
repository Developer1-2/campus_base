# Campusly Backend

FastAPI backend for Campusly with JWT auth, MySQL support, and Eversend wallet operations.

## Setup

1. Copy `.env.example` to `.env` and fill in database and Eversend settings.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run seed data:
   ```bash
   python -m app.seed
   ```
4. Start the app:
   ```bash
   uvicorn app.main:app --reload
   ```

## Notes

- API base path is `/api`.
- `POST /api/auth/apply-seller` accepts multipart/form-data with `shop_name`, `campus`, `student_id`, and `id_document`.
- `EVERSEND_WEBHOOK_SECRET` is used to verify webhook payload signature.
