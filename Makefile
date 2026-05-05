.PHONY: dev backend frontend install migrate seed test

dev:
	@echo "Start backend: cd backend && uvicorn app.main:app --reload"
	@echo "Start frontend: cd frontend && npm run dev"

install:
	cd backend && pip install -r requirements.txt
	cd frontend && npm install
	cd cli && pip install -e .

migrate:
	cd backend && alembic upgrade head

seed:
	cd backend && python seed.py

test:
	cd backend && pytest tests/ -v

docker-up:
	docker compose up --build

docker-down:
	docker compose down
