import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import time

from scrapers.perucontrata_scraper import scrape_perucontrata_playwright

app = FastAPI(
    title="API de Scraper de Licitaciones - PeruContrata",
    description="API que extrae licitaciones públicas del portal PeruContrata.",
    version="1.0.0"
)

# Configuración de CORS
origins = [
    "http://localhost",
    "http://localhost:3000",
    "http://localhost:5173",
    "*"
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"status": "ok", "message": "API de Licitaciones activa"}

@app.get("/licitaciones")
async def obtener_licitaciones(paginas: int = 2, keyword: str = ""):
    """
    Obtiene licitaciones de PeruContrata.
    - `paginas`: número de páginas a scrapear (máx. 20).
    - `keyword`: término opcional para filtrar resultados (búsqueda insensible a mayúsculas).
    """
    if paginas < 1 or paginas > 20:
        raise HTTPException(
            status_code=400,
            detail="El número de páginas debe estar entre 1 y 20."
        )

    start_time = time.time()
    try:
        resultados = await scrape_perucontrata_playwright(max_paginas=paginas)

        # Filtro seguro por keyword (evita errores si algún campo es None o no string)
        if keyword.strip():
            k = keyword.strip().lower()
            resultados_filtrados = []
            for r in resultados:
                titulo = str(r.get("Titulo", "") or "")
                descripcion = str(r.get("Descripcion", "") or "")
                keywords = str(r.get("Keywords", "") or "")
                modalidad = str(r.get("Modalidad", "") or "")
                if (
                    k in titulo.lower() or
                    k in descripcion.lower() or
                    k in keywords.lower() or
                    k in modalidad.lower()
                ):
                    resultados_filtrados.append(r)
            resultados = resultados_filtrados

        end_time = time.time()
        return {
            "data": resultados,
            "total": len(resultados),
            "paginas_scrapeadas": paginas,
            "keyword_filtrada": keyword,
            "tiempo_ejecucion_seg": round(end_time - start_time, 2)
        }

    except Exception as e:
        # Imprime el error real en la consola para facilitar la depuración
        print(f"❌ Error interno en /licitaciones: {e}")
        raise HTTPException(
            status_code=500,
            detail="Error interno al procesar la solicitud"
        )

if __name__ == "__main__":
    print("🚀 Iniciando servidor localmente en http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)