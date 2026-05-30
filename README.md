# Dungeon Codex

A D&D-themed roguelike text adventure for jailbroken Kindle Touch (firmware 5.3.7.3),
with a self-hosted game server running on Rocky Linux.

## Requirements

- Kindle Touch, firmware 5.3.7.3, jailbroken with KUAL + MRPI
- Rocky Linux server (4 cores, 8 GB RAM) with Podman + podman-compose
- QNAP NAS with Container Station (for MariaDB)

## Server Setup (Rocky Linux)

```bash
dnf install -y podman podman-compose
git clone https://github.com/youruser/dungeoncodex /opt/dungeoncodex
cd /opt/dungeoncodex
cp .env.example .env
# Edit .env with your values
vi .env
# Pull phi3:mini model (first time only)
bash scripts/init_model.sh
# Start server
podman-compose up -d
```

## QNAP NAS Setup

Import `docker-compose.nas.yml` via Container Station, or SSH into the NAS:

```bash
docker-compose -f docker-compose.nas.yml up -d
```

## Local Development / Testing

```bash
cd server
python -m venv .venv
source .venv/bin/activate      # Linux/Mac
.venv\Scripts\activate         # Windows
pip install -r requirements.txt
# Run with dev profile (spins up local MariaDB)
podman-compose --profile dev up -d
# Or run server directly (SQLite fallback active when MariaDB unreachable)
uvicorn main:app --reload --log-level debug
```

## Running Tests

```bash
cd server
pytest ../tests/ -v
```

## Admin: Create a Player

```bash
bash scripts/create_user.sh <user_id> "<display_name>"
# Example:
bash scripts/create_user.sh aldric "Aldric the Fighter"
```

## Languages

Supported: `en_US`, `en_GB`, `es_MX`, `ko_KR`, `ja_JP`, `zh_CN`

CJK font packs are installed separately via MRPI on the Kindle device.

## Project Structure

```
server/      FastAPI game server
database/    MariaDB init SQL
kindle/      Kindle Touch native app (C + Lua) — Phase 1+
tests/       pytest test suite
scripts/     Deployment and admin helper scripts
```
