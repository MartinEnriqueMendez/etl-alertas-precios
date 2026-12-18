#Conexión, creación de tabla e inserción en precios.db
import sqlite3
from pathlib import Path
from datetime import datetime

#Ruta absoluta a precios.db dentro de este mismo proyecto
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "precios.db"


def conectar_db():
    """Abre conexión con SQLite y habilita acceso por nombre de columna."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def inicializar_db():
    """Crea la tabla historial_precios si aún no existe."""
    with conectar_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS historial_precios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                producto TEXT NOT NULL,
                precio_oferta REAL NOT NULL,
                precio_regular REAL NOT NULL,
                ahorro_porcentaje REAL NOT NULL,
                tienda TEXT NOT NULL,
                fecha_extraccion TEXT NOT NULL
            )
            """)
        conn.commit()
        
def guardar_productos(lista_productos: list[dict]) -> int:
    """
    Inserta un lote de productos limpios en SQLite con timestamp actual.
    Devuelve la cantidad de filas insertadas.
    """
    if not lista_productos:
        return 0
    
    fecha_actual = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    registros = []
    
    for item in lista_productos:
        #Convertimos "15.0%" -> 15.0 (float) para poder hacer consultas numéricas en SQL
        ahorro_raw = str(item.get("ahorro_porcentaje", "0")).replace("%", "").strip()
        try:
            ahorro_num = float(ahorro_raw)
        except ValueError:
            ahorro_num = 0.0
            
        registros.append((
            item.get("producto", "Sin nombre"),
            float(item.get("precio_oferta", 0.0)),
            float(item.get("precio_regular", 0.0)),
            ahorro_num,
            item.get("tienda", "Desconocida"),
            fecha_actual
        ))
        
    with conectar_db() as conn:
        cursor = conn.cursor()
        cursor.executemany("""
                INSERT INTO historial_precios (
                    producto, precio_oferta, precio_regular, ahorro_porcentaje, tienda, fecha_extraccion
                ) VALUES (?, ?, ?, ?, ?, ?)
        """, registros)
        conn.commit()
        
    return len(registros)

def obtener_mejores_ofertas(umbral_ahorro: float = 15.0, limite: int = 10) -> list[dict]:
    """
    Consulta directamente en SQLite los productos de la última carga
    que superan o igualan el porcentaje de ahorro deseado.
    """
    with conectar_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT producto, precio_oferta, precio_regular, ahorro_porcentaje, tienda, fecha_extraccion
            FROM historial_precios
            WHERE fecha_extraccion = (SELECT MAX(fecha_extraccion) FROM historial_precios)
                AND ahorro_porcentaje >= ?
            ORDER BY ahorro_porcentaje DESC
            LIMIT ?
            """, (umbral_ahorro, limite))
        
        filas = cursor.fetchall()
        return [dict(fila) for fila in filas]