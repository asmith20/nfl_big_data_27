# Docker Compose recipes for the whole stack. Run `just` with no arguments to list them.
default:
    @just --list

# Build the images and start the stack in the background (app at http://localhost:8080)
up:
    docker compose up --build -d

# Start only the MLflow tracking server in the background (UI at http://localhost:5000)
mlflow:
    docker compose up -d mlflow

# Stop the stack (add `-v` to also delete the database volume)
down *args:
    docker compose down {{args}}

# Follow logs, optionally for one service, e.g. `just logs backend`
logs *services:
    docker compose logs -f {{services}}

# Load the CSVs in src/backend/data into the Compose database (truncates and reloads every table)
load-data:
    docker compose run --rm backend python -m scripts.load_data
