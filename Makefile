COMPOSE=docker compose

.PHONY: start stop migrate test

start:
	$(COMPOSE) up -d --build

stop:
	$(COMPOSE) down

migrate:
	$(COMPOSE) run --rm backend alembic -c alembic.ini upgrade head

test:
	$(COMPOSE) build
