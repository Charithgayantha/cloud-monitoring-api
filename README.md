# Cloud Service Monitoring API

Day 7 — Advanced Docker Practical Project | Dialog Enterprise interview preparation

A learning REST API for registering services and manually recording healthy, degraded or unhealthy status. It does not automatically probe external services. Uses FastAPI, SQLAlchemy, PostgreSQL, Docker Compose, Pytest and GitHub Actions.

## Quick start (Windows PowerShell)

1. Extract the ZIP and open the `cloud-monitoring-api` folder in Antigravity. Open a terminal in that folder.
2. Start Docker Desktop in Linux container mode. Verify the engine with `docker version` and `docker compose version`.
3. Create local configuration (do not overwrite an existing .env):

```powershell
Copy-Item .env.example .env
```

The supplied password is for local practice only. If you change it, use a URL-safe password because Compose interpolates it into DATABASE_URL. PostgreSQL initialization variables apply only on first initialization of a fresh volume.

```powershell
docker compose config --quiet
docker compose up --build -d --wait --wait-timeout 120
docker compose ps
```

Open http://localhost:18080/docs in your browser.

```powershell
Invoke-RestMethod http://localhost:18080/health
Invoke-RestMethod http://localhost:18080/ready
```

## API endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | / | Application information |
| GET | /health | Liveness |
| GET | /ready | Database readiness |
| POST | /services | Create service |
| GET | /services | List services |
| GET | /services/{id} | Retrieve service |
| PATCH | /services/{id} | Update status |
| DELETE | /services/{id} | Delete service |
| GET | /summary | Count services by status |

## Create and update a service

```powershell
$body = @{ name = 'AI Inference API'; status = 'healthy' } | ConvertTo-Json
$service = Invoke-RestMethod -Uri http://localhost:18080/services -Method Post -ContentType 'application/json' -Body $body
$service
Invoke-RestMethod -Uri "http://localhost:18080/services/$($service.id)" -Method Patch -ContentType 'application/json' -Body '{"status":"degraded"}'
Invoke-RestMethod http://localhost:18080/summary
```

## Persistence and failure recovery

```powershell
docker compose down
docker compose up -d --wait
Invoke-RestMethod http://localhost:18080/services
docker compose exec db psql -U monitor_user -d monitor_db
```

In psql, run `SELECT * FROM services;` then `\q` to exit. Records should survive container recreation.

```powershell
docker compose stop db
curl.exe -i http://localhost:18080/health
curl.exe -i http://localhost:18080/ready
docker compose start db
```

Liveness should return 200, while readiness should return 503 during the outage. Once the database is healthy, readiness should return 200 again.

## Tests

```powershell
docker build --target test -t cloud-monitoring-api:test .
docker run --rm cloud-monitoring-api:test
```

Expected: 10 passed. The tests use isolated SQLite databases and do not require PostgreSQL. They test endpoints with dependency overrides, not the actual PostgreSQL startup lifecycle. The CI workflow separately starts the real Compose stack and checks readiness, creation and summary.

Optional local Python testing:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -v
```

## GitHub Actions

Create a new empty GitHub repository named `cloud-monitoring-api`. From the project root:

```powershell
git init -b main
git add .
git status
git commit -m "feat: build containerized cloud monitoring API"
git remote add origin https://github.com/YOUR_USERNAME/cloud-monitoring-api.git
git push -u origin main
```

Replace YOUR_USERNAME and verify `.env` is not staged before committing. Open Actions to see the Docker CI Pipeline. It builds the test image, runs tests, builds the runtime image, starts PostgreSQL and API, performs integration requests, collects logs and cleans up temporary CI resources.

## Optional Docker Hub publishing

Create a repository on Docker Hub, then run:

```powershell
docker login
docker tag cloud-monitoring-api:v1 YOUR_USERNAME/cloud-monitoring-api:v1
docker push YOUR_USERNAME/cloud-monitoring-api:v1
```

Publishing an image is not cloud deployment.

## Troubleshooting

```powershell
docker compose ps -a
docker compose logs api
docker compose logs db
docker stats --no-stream
netstat -ano | findstr :18080
netsh interface ipv4 show excludedportrange protocol=tcp
```

If 18080 is unavailable, change API_PORT in .env to a free, non-reserved port (e.g. 19090) and run `docker compose up -d --force-recreate api`. Update browser URLs and local commands accordingly. The API binds to localhost only. No need to disable Windows security.

## Stop safely

`docker compose down` removes containers but retains database records. **Do not run `docker compose down -v` locally unless you intend to delete the database volume.**

## Architecture and limitations

The API listens on container port 8000, published on host loopback port 18080. PostgreSQL listens on 5432 inside the Compose network only; it is reached by hostname `db`. A named volume stores database records. The Dockerfile has builder, runtime, test and production stages, with a non-root runtime user. The API uses automatic table creation for learning; production should use migrations, authentication, authorization, proper secret management, backups, pinned/locked dependencies and additional integration tests. Dependencies have compatible version ranges rather than a lockfile. This API is not designed for public production exposure.

Verification at packaging: 10 local API tests passed with SQLite; Docker Engine and PostgreSQL driver were unavailable in the packaging environment, so actual container builds, PostgreSQL integration and GitHub Actions execution remain to be verified on your computer.
