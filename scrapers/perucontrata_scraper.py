# =============================================
# SCRAPER PERUCONTRATA (CORREGIDO Y MEJORADO)
# =============================================
import asyncio
from urllib.parse import urljoin
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup

async def scrape_perucontrata_playwright(max_paginas: int = 2):
    """
    Scrapea licitaciones del portal PeruContrata.
    Devuelve una lista de diccionarios con los datos de cada licitación.
    """
    print(f"🚀 Iniciando scraper para PeruContrata (máx. {max_paginas} páginas)...")
    licitaciones = []

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                    "--single-process"
                ]
            )
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            page = await context.new_page()

            # Corregido: eliminar espacios al final del base_url
            base_url = "https://www.perucontrata.com.pe/boletin-licitaciones"

            for i in range(1, max_paginas + 1):
                url = f"{base_url}?pagina={i}"
                print(f"📄 Scrapeando página {i}...")

                try:
                    await page.goto(url, wait_until="domcontentloaded", timeout=40000)
                    await page.wait_for_timeout(2000)

                    # Opcional: scroll para asegurar carga
                    await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    await page.wait_for_timeout(1000)

                    content = await page.content()
                    soup = BeautifulSoup(content, 'html.parser')
                    cards = soup.select("div.tarjetita-tr")

                    print(f"   ... {len(cards)} licitaciones encontradas en página {i}")
                    if not cards:
                        print("   ... No se encontraron tarjetas. Deteniendo scraping.")
                        break

                    for card in cards:
                        try:
                            # --- Extracción segura de cada campo ---
                            desc_simple_elem = card.select_one(".conv-tabla-lic > span")
                            titulo = desc_simple_elem.get_text(strip=True).replace("Convocatoria:", "").strip() if desc_simple_elem else "No disponible"

                            fecha_limite_elem = card.select_one(".fecha-fin-lic > span")
                            fecha_limite = fecha_limite_elem.get_text(strip=True) if fecha_limite_elem else "No disponible"

                            tipo_simple_elem = card.select_one(".hidden-cap-lic-- span[class*='color_cap_']")
                            tipo = tipo_simple_elem.get_text(strip=True).upper() if tipo_simple_elem else "NO ESPECIFICADO"

                            estado_elem = card.select_one(".switch-label")
                            estado = estado_elem.get_text(strip=True) if estado_elem else "No disponible"

                            tipo_conv_elem = card.find('span', string='Tipo de convocatoria:')
                            modalidad = tipo_conv_elem.find_next_sibling('span').get_text(strip=True) if tipo_conv_elem else "No disponible"

                            ubicacion_elem = card.select_one(".valor-campo")
                            ubicacion = ubicacion_elem.get_text(strip=True).replace('📍', '').strip() if ubicacion_elem else "No disponible"

                            tags = [tag.get_text(strip=True) for tag in card.select(".tag-palabra")]
                            keywords = ", ".join(tags) if tags else "No disponible"

                            desc_detallada_elem = card.select_one(".descripcion-vermas")
                            descripcion = desc_detallada_elem.get_text(strip=True).replace("Descripción:", "").strip() if desc_detallada_elem else titulo

                            # Enlace a la página donde aparece (no es enlace directo a la licitación, pero es lo disponible)
                            enlace = f"{base_url}?pagina={i}".strip()

                            licitaciones.append({
                                "Titulo": titulo,
                                "Descripcion": descripcion,
                                "Fecha Limite": fecha_limite,
                                "Tipo": tipo,
                                "Estado": estado,
                                "Modalidad": modalidad,
                                "Ubicacion": ubicacion,
                                "Keywords": keywords,
                                "Pagina": i,
                                "Enlace": enlace
                            })

                        except Exception as e_card:
                            print(f"    ⚠️ Error al procesar una tarjeta: {e_card}")
                            continue

                except Exception as e_page:
                    print(f"   ❌ Error al cargar la página {i}: {e_page}")
                    continue

            await browser.close()
            print(f"✅ Scraping finalizado. Total licitaciones: {len(licitaciones)}")
            return licitaciones

    except Exception as e_global:
        print(f"💥 Error fatal en el scraper: {e_global}")
        return []