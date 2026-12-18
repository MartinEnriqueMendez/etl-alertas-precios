# Pipeline ETL de Precios & Alertas Automáticas

Ecosistema modular en Python para extraer, limpiar, persistir y monitorear precios de supermercado en tiempo real, con notificaciones automáticas de ofertas por Telegram.

## Arquitectura
1. **Extract (`web-scraper-mercado`):** Scraping automatizado con navegación dinámica y exportación de datos crudos a Excel (`.xlsx`).
2. **Transform & Serve (`api-rest-server`):** API REST con **FastAPI** y **Pandas** que normaliza precios con expresiones regulares, calcula porcentajes de ahorro y expone los datos limpios en JSON (`/productos`).
3. **Load & Alert (`etl-alertas-precios`):** Consume la API, persiste el histórico en **SQLite** (`precios.db`), consulta mediante SQL las mejores ofertas de la última carga y dispara alertas formateadas vía **Telegram Bot API**.

## Stack Tecnológico
Python · FastAPI · Pandas · SQLite · Requests · Python-dotenv · Telegram Bot API

## Ejecución
1. Levantar la API en `api-rest-server`: `uvicorn main:app --reload`
2. Configurar `.env` en `etl-alertas-precios` con `TELEGRAM_TOKEN` y `TELEGRAM_CHAT_ID`.
3. Ejecutar el ETL: `python main.py`