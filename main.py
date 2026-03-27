from fastapi import FastAPI
import pandas as pd
import os
from pathlib import Path
import re

app = FastAPI(title="API de precios inteligente")

# --- Lógica de Rutas para proyectos separados ---
#1. Obtenemos la ruta de la carpeta donde estamos (API - rest)
BASE_DIR = Path(__file__).resolve().parent

#2. Se sube un nivel y entramos a la puerta del scraper
# Equivale a ../web-scraper-mercado/data/output/datos...
EXCEL_PATH = BASE_DIR.parent / "web-scraper-mercado" / "data" / "output" / "datos_comodin_sucio.xlsx"

def limpiar_precio(texto_precio):
    """Extrae los números de un string tipo '$ 1.200,50' y los hace float"""
    if not texto_precio or not isinstance(texto_precio, str):
        return [0.0]
    
    #Buscar patrones de números con coma (ej. 4500,90)
    encontrados = re.findall(r"[\d\.]+\,\d+", texto_precio)
    
    precios_num = []
    for p in encontrados:
        # Quitamos el punto de miles y cambiamos coma por punto decimal
        p_limpio = p.replace(".", "").replace(",", ".")
        precios_num.append(float(p_limpio))
    return precios_num if precios_num else [0.0]


@app.get("/")
def inicio():
    return {"mensaje": "API de precios - versión de limpieza de datos"}
    
@app.get("/productos")
def get_productos():
    # 1. Verificar si el archivo existe
    if not EXCEL_PATH.exists():
        return {"error": f"No se encontró el archivo en: {EXCEL_PATH}"}
    
    try:
        # 2. Leer el excel y llenar vacios
        df = pd.read_excel(EXCEL_PATH).fillna("")
        lista_final = []
        
        # 3. Procesar cada fila del excel
        for _, row in df.iterrows():
            # Llamamos a nuestra función de limpieza
            precios = limpiar_precio(row["Precio_Original"])
            
            #Asignamos a precio de oferta y regular
            p_oferta = precios [0]
            p_regular = precios [1] if len(precios) > 1 else precios[0]
            
            #Calculo del ahorro (valor agregado)
            ahorro = 0
            if p_regular > p_oferta:
                ahorro = round((1 - (p_oferta / p_regular)) * 100, 1)
                
            # Armamos el nuevo diccionario para el JSON
            lista_final.append({
                "producto": row["Producto"],
                "precio_oferta": p_oferta,
                "precio_regular": p_regular,
                "ahorro_porcentaje": f"{ahorro}%",
                "tienda": row["Tienda"]
            })
            
        return{
            "total_productos": len(lista_final),
            "data": lista_final
        }
        
    except Exception as e:
        return {"error": f"Error procesando datos: {str(e)}"}