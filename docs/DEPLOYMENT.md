# Deployment

1. Provision Ubuntu 24.04, Docker and Docker Compose.
2. Copy the repository to `/opt/school-system`.
3. Create `backend/school.env` from `deploy/.env.example`.
4. Set `DEBUG=False`, allowed hosts, CORS origins and a strong `SECRET_KEY`.
5. Run `docker compose -f deploy/docker-compose.yml up -d --build`.
6. Run migrations and create the first administrator inside the backend container.
7. Put HTTPS/Nginx in front of the backend and serve the Vite `dist` directory.
8. Configure nightly `pg_dump` backups and off-server copy.
9. Restore backups only after testing on a separate database.
