import os
import time
from dotenv import load_dotenv
import requests

from database import inicializar_db, guardar_productos, obtener_mejores_ofertas

#cargar variables de entorno desde .env (si existe en esta carpeta)
load_dotenv()

TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
URL_API_PRECIOS = "http://127.0.0.1:8000/productos"


#criterio de oferta conveniente (ej. >= 15% de ahorro)
UMBRAL_AHORRO = 15.0
MAX_OFERTAS_EN_MENSAJE = 8

def obtener_productos_api(url: str = URL_API_PRECIOS, timeout: int = 10) -> list[dict]:
    """Consulta el endpoint /productos de FastAPI y devuelve la lista limpia."""
    response = requests.get(url, timeout = timeout)
    response.raise_for_status()
    payload = response.json()
    
    if isinstance(payload, dict) and "error" in payload:
        raise RuntimeError(f"La API devolvió un error: {payload['error']}")
    
    productos = payload.get("data", [])
    if not isinstance(productos, list):
        raise ValueError("El campo 'data' de la respuesta no es una lista.")
    
    return productos


def formatear_mensaje_oferta(ofertas: list[dict], umbral: float) -> str:
    """"Armar un texto legible para Telegram con las ofertas destacadas."""
    lineas = [
        f" *OFERTAS DETECTADAS (ahorro >= {umbral:.0f}%)*",
        f"Tienda: {ofertas[0]['tienda']} | Fecha: {ofertas[0]['fecha_extraccion']}",
        ""
    ]
    
    for item in ofertas:
        producto = item["producto"]
        p_oferta = item["precio_oferta"]
        p_regular = item["precio_regular"]
        ahorro = item["ahorro_porcentaje"]
        lineas.append(
            f". *{producto}*\n"
            f" Oferta: `${p_oferta:.2f}` (antes `${p_regular:.2f}`) - *{ahorro:.1f}% OFF*"
        )
        
    return "\n".join(lineas)

def enviar_telegram(mensaje: str) -> bool:
    """Enviar un mensaje por Telegram Bot API usando requests."""
    if not TOKEN or not CHAT_ID:
        print("Aviso: falta TELEGRAM_TOKEN o TELEGRAM_CHAT_ID en .env. No se envió mensaje.")
        return False
    
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": mensaje,
        "parse_mode": "Markdown"
    }
    
    try:
        resp = requests.post(url, json=payload, timeout=10)
        resp.raise_for_status()
        return True
    except Exception as e:
        print(f"Error enviando mensaje a Telegram: {e}")
        return False
    
    
def ejecutar_pipeline():
    print("Iniciando ETL (Load SQLite) + Disparador de ofertas...")
    
    #1.Asegurar tabla de precios.db
    inicializar_db()
    
    #2. Extract/Transform ya hecho por scraper + FastAPI -> consumidos JSON limpio
    try:
        productos = obtener_productos_api()
    except Exception as e:
        print(f"No se pudieron obtener productos desde {URL_API_PRECIOS}: {e}")
        return
    
    print(f"Productos recibidos desde la API: {len(productos)}")
    
    
    #3. Load en Sqlite
    insertados = guardar_productos(productos)
    print(f"Registros guardados en precios.db: {insertados}")
    
    #4. Evaluar ofertas convenientes desde la base de datos
    ofertas = obtener_mejores_ofertas(umbral_ahorro=UMBRAL_AHORRO, limite=MAX_OFERTAS_EN_MENSAJE)
    print(f"Ofertas en ahorro >= {UMBRAL_AHORRO}% encontradas en última carga: {len(ofertas)}")
    
    
    if ofertas:
        mensaje = formatear_mensaje_oferta(ofertas, UMBRAL_AHORRO)
        enviado = enviar_telegram(mensaje)
        if enviado:
            print("Notificación de ofertas enviada a Telegram.")
    else:
        print("Sin ofertas que superen el umbral en este recorrido.")
        
        
if __name__ == "__main__":
    ejecutar_pipeline()
     