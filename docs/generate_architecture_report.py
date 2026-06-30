from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt


BASE_DIR = Path(__file__).resolve().parents[1]
DOCS_DIR = BASE_DIR / "docs"
OUTPUT_DOCX = DOCS_DIR / "Informe_Arquitectura_RF_LoRa_Lerma.docx"


def add_word_equation(paragraph, equation_text: str):
    omath_para = OxmlElement("m:oMathPara")
    omath = OxmlElement("m:oMath")
    run = OxmlElement("m:r")
    text = OxmlElement("m:t")
    text.set(qn("xml:space"), "preserve")
    text.text = equation_text
    run.append(text)
    omath.append(run)
    omath_para.append(omath)
    paragraph._p.append(omath_para)


def add_heading(document, text, level=1):
    heading = document.add_heading(level=level)
    heading.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = heading.add_run(text)
    run.bold = True
    return heading


def add_body_paragraph(document, text):
    paragraph = document.add_paragraph()
    paragraph.style = document.styles["Normal"]
    paragraph.paragraph_format.space_after = Pt(6)
    paragraph.paragraph_format.line_spacing = 1.15
    paragraph.add_run(text)
    return paragraph


def add_bullets(document, items):
    for item in items:
        paragraph = document.add_paragraph(style="List Bullet")
        paragraph.paragraph_format.space_after = Pt(3)
        paragraph.add_run(item)


def add_numbered(document, items):
    for item in items:
        paragraph = document.add_paragraph(style="List Number")
        paragraph.paragraph_format.space_after = Pt(3)
        paragraph.add_run(item)


def add_roles_table(document):
    table = document.add_table(rows=1, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    header = table.rows[0].cells
    header[0].text = "Rol"
    header[1].text = "Función RF"
    header[2].text = "Participación en cálculo"

    rows = [
        (
            "Base / nodo principal",
            "Gateway principal e integración con sistema de información.",
            "Emite cobertura, participa en backbone y puede ser mejor servidor.",
        ),
        (
            "Base / nodo backbone",
            "Extensión de alcance y continuidad troncal.",
            "Emite cobertura, participa en backbone y acceso hacia abonados.",
        ),
        (
            "Abonado",
            "Nodo terminal de adquisición de datos.",
            "No emite cobertura en el modelo actual; se evalúa respecto de la mejor base.",
        ),
    ]
    for role, function, participation in rows:
        row = table.add_row().cells
        row[0].text = role
        row[1].text = function
        row[2].text = participation


def add_roadmap_table(document):
    table = document.add_table(rows=1, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    header = table.rows[0].cells
    header[0].text = "Etapa"
    header[1].text = "Capacidad objetivo"
    header[2].text = "Impacto esperado"

    rows = [
        (
            "Fase 2",
            "Calibración de sensibilidad LoRa con mediciones de RSSI/SNR por perfil.",
            "Ajuste empírico del umbral y del margen de enlace para el entorno local.",
        ),
        (
            "Fase 3",
            "Clutter espacial por celda y cartografía de uso de suelo.",
            "Representación más realista de heterogeneidad local.",
        ),
        (
            "Fase 4",
            "Sustitución de aproximaciones Longley-Rice/P.1812 por implementaciones completas.",
            "Mayor rigor para estudios de disponibilidad, percentiles temporales y validación formal.",
        ),
    ]
    for stage, capability, impact in rows:
        row = table.add_row().cells
        row[0].text = stage
        row[1].text = capability
        row[2].text = impact


def build_report():
    document = Document()
    section = document.sections[0]
    section.top_margin = Inches(0.8)
    section.bottom_margin = Inches(0.8)
    section.left_margin = Inches(0.9)
    section.right_margin = Inches(0.9)

    title = document.add_heading(level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.add_run(
        "Informe técnico de arquitectura\nSimulador RF LoRa con DEM para Lerma, Estado de México"
    ).bold = True

    subtitle = document.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.add_run(
        "Documento técnico de arquitectura, modelado radioeléctrico, procesamiento geoespacial y criterios de extensibilidad."
    ).italic = True

    meta = document.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta.add_run("Versión enriquecida para análisis de investigación aplicada.").italic = True

    add_heading(document, "1. Resumen ejecutivo", level=1)
    add_body_paragraph(
        document,
        "El sistema desarrollado corresponde a una plataforma de simulación radioeléctrica para redes LoRa sobre topografía real, implementada sobre una arquitectura web Flask + Python con procesamiento geoespacial local. El propósito del sistema es estimar cobertura, enlaces backbone, conectividad de nodos abonados y perfiles de terreno entre estaciones base, utilizando un Modelo Digital de Elevaciones del Continuo de Elevaciones Mexicano 4.0 del INEGI.",
    )
    add_body_paragraph(
        document,
        "Su aportación principal radica en integrar geometría, topografía y presupuesto de enlace dentro de una sola cadena computacional trazable. En consecuencia, el sistema no se limita a cartografiar cobertura, sino que expone la lógica física que la produce.",
    )

    add_heading(document, "2. Alcance técnico del sistema", level=1)
    add_bullets(
        document,
        [
            "Estimación de potencia recibida por punto de grilla.",
            "Clasificación operativa de cobertura.",
            "Evaluación de línea de vista y obstrucción de Fresnel.",
            "Análisis de enlaces backbone y acceso.",
            "Perfil longitudinal de terreno con resolución adaptativa basada en DEM.",
            "Persistencia de nodos editados para continuidad operativa.",
        ],
    )
    add_body_paragraph(
        document,
        "El sistema debe interpretarse como una plataforma de ingeniería conceptual de alto valor exploratorio, adecuada para diseño preliminar y contraste comparativo de escenarios, más no todavía como sustituto de una campaña completa de validación de campo.",
    )

    add_heading(document, "3. Principios de arquitectura", level=1)
    add_numbered(
        document,
        [
            "Separación estricta entre presentación, orquestación web, dominio RF y datos geoespaciales.",
            "Trazabilidad de cada magnitud de cálculo involucrada en la potencia recibida.",
            "Persistencia de estado para reproducibilidad de escenarios.",
            "Extensibilidad modular hacia modelos radioeléctricos de mayor rigor.",
            "Compatibilidad con formatos GIS abiertos y depuración local.",
        ],
    )

    add_heading(document, "4. Arquitectura por capas", level=1)
    add_heading(document, "4.1 Capa de presentación", level=2)
    add_body_paragraph(
        document,
        "Implementada con HTML, CSS y JavaScript nativo sobre Leaflet. Esta capa funciona como consola de inspección RF, al permitir observar simultáneamente mapa base, cobertura rasterizada, enlaces, nodos, perfil backbone y detalle de atributos.",
    )
    add_bullets(
        document,
        [
            "Mapa base OpenStreetMap.",
            "Cobertura representada como celdas GeoJSON.",
            "Editor de nodos por pestañas.",
            "Inspector inferior para punto, enlace, perfil, nodos y red.",
            "Gráfica SVG de perfil longitudinal.",
        ],
    )

    add_heading(document, "4.2 Capa de aplicación web", level=2)
    add_body_paragraph(
        document,
        "Implementada en Flask como capa de orquestación transaccional. Su responsabilidad consiste en recibir parámetros, validar estructuras, disparar cálculo en los módulos de dominio y devolver objetos GeoJSON o JSON listos para su representación.",
    )

    add_heading(document, "4.3 Capa de dominio RF", level=2)
    add_body_paragraph(
        document,
        "La lógica de dominio se encuentra desacoplada en módulos especializados para propagación, presupuesto de enlace, relieve, línea de vista, Fresnel, clutter y simulación consolidada. Esta decisión evita mezclar lógica de interfaz con lógica física.",
    )
    add_bullets(
        document,
        [
            "rf/propagation.py: pérdidas FSPL y log-distance.",
            "rf/lora.py: sensibilidad LoRa por SF, ancho de banda y figura de ruido.",
            "rf/link_budget.py: potencia recibida y clasificación.",
            "rf/terrain.py: carga de DEM, elevación puntual y perfil.",
            "rf/los.py: verificación de línea de vista.",
            "rf/fresnel.py: radio y despeje de la primera zona de Fresnel.",
            "rf/clutter.py: pérdidas categóricas por entorno.",
            "rf/simulation.py: integración de cobertura, enlaces y estado de nodos.",
        ],
    )

    add_heading(document, "4.4 Capa de datos", level=2)
    add_body_paragraph(
        document,
        "La capa de datos integra el DEM GeoTIFF, los nodos operativos persistidos en GeoJSON y las salidas de cobertura. Se privilegian formatos abiertos para facilitar inspección, auditoría y eventual interoperabilidad con QGIS u otros entornos.",
    )

    add_heading(document, "5. Modelo de nodos y semántica topológica", level=1)
    add_body_paragraph(
        document,
        "La red se estructura a partir de tres roles con semántica funcional diferenciada. Esta jerarquía evita tratar todos los nodos como transmisores equivalentes y alinea el modelo con la lógica real de una red LoRa organizada.",
    )
    add_roles_table(document)

    add_heading(document, "6. Flujo funcional de simulación", level=1)
    add_numbered(
        document,
        [
            "Carga de nodos persistidos desde el archivo de trabajo.",
            "Edición, alta o arrastre directo de nodos desde la interfaz.",
            "Persistencia inmediata del FeatureCollection editado.",
            "Generación de grilla de análisis alrededor de nodos base.",
            "Cálculo de cobertura y mejor servidor por celda.",
            "Cálculo de enlaces nodo a nodo.",
            "Evaluación individual del estado de cada nodo.",
            "Actualización del mapa, inspector y perfil backbone.",
        ],
    )

    add_heading(document, "7. Cadena de cálculo radioeléctrico", level=1)
    add_numbered(
        document,
        [
            "Determinación geométrica de distancias y trayectorias.",
            "Cálculo de pérdida de trayecto por modelo base seleccionado.",
            "Extracción del perfil longitudinal desde el DEM.",
            "Verificación de línea de vista.",
            "Evaluación de invasión de la primera zona de Fresnel.",
            "Asignación de penalización por terreno.",
            "Aplicación de clutter categórico.",
            "Integración del presupuesto de enlace.",
            "Clasificación operativa de potencia recibida o estado de enlace.",
        ],
    )

    add_heading(document, "8. Modelado radioeléctrico", level=1)
    add_heading(document, "8.1 Pérdida en espacio libre", level=2)
    p = document.add_paragraph()
    add_word_equation(p, "L_fspl = 32.44 + 20 log₁₀(f_MHz) + 20 log₁₀(d_km)")
    add_body_paragraph(
        document,
        "Esta formulación se utiliza como referencia mínima de atenuación para condiciones ideales de propagación.",
    )

    add_heading(document, "8.2 Modelo log-distance", level=2)
    p = document.add_paragraph()
    add_word_equation(p, "L(d) = L(d₀) + 10 n log₁₀(d / d₀) + Xσ")
    add_body_paragraph(
        document,
        "El parámetro n se selecciona conforme al entorno y permite modelar escenarios más severos que el caso estrictamente de espacio libre.",
    )

    add_heading(document, "8.3 Presupuesto de enlace", level=2)
    p = document.add_paragraph()
    add_word_equation(
        p,
        "Pᵣ = Pₜ + Gₜ + Gᵣ - L_path - L_cables - L_clutter - L_terrain - fade_margin",
    )
    add_body_paragraph(
        document,
        "El presupuesto de enlace actúa como ecuación integradora del sistema. Su lectura ingenieril permite rastrear cómo cada contribución física o empírica afecta la potencia disponible en recepción.",
    )

    add_heading(document, "8.4 Sensibilidad LoRa por SF/BW", level=2)
    p = document.add_paragraph()
    add_word_equation(p, "N = -174 + 10 log₁₀(BW_Hz) + NF")
    p = document.add_paragraph()
    add_word_equation(p, "S_LoRa = N + SNR_min(SF)")
    add_body_paragraph(
        document,
        "La sensibilidad dejó de ser un valor fijo. El backend calcula el umbral operativo a partir del Spreading Factor, el ancho de banda y la figura de ruido. El frontend recalcula el valor en tiempo real y el backend vuelve a calcularlo al recibir la simulación para mantener consistencia.",
    )
    add_bullets(
        document,
        [
            "SF7: SNR mínimo aproximado de -7.5 dB.",
            "SF8: SNR mínimo aproximado de -10 dB.",
            "SF9: SNR mínimo aproximado de -12.5 dB.",
            "SF10: SNR mínimo aproximado de -15 dB.",
            "SF11: SNR mínimo aproximado de -17.5 dB.",
            "SF12: SNR mínimo aproximado de -20 dB.",
        ],
    )

    add_heading(document, "8.5 Longley-Rice e ITU-R P.1812 aproximados", level=2)
    p = document.add_paragraph()
    add_word_equation(p, "L_LR ≈ L_fspl + L_dist(n,d) + L_terrain - H_corr")
    p = document.add_paragraph()
    add_word_equation(p, "L_P1812 ≈ L_fspl + L_clutter + 0.85 L_terrain + L_dist(d) - H_corr")
    add_body_paragraph(
        document,
        "Se añadieron modos de propagación Longley-Rice e ITU-R P.1812 como aproximaciones terrain-aware. No son implementaciones normativas completas: usan la cadena existente de DEM, LOS y Fresnel para incorporar exceso por terreno, corrección por altura de antena y componentes de entorno. Esto permite comparar escenarios con modelos más conservadores sin introducir todavía dependencias pesadas ni parámetros climáticos/refractivos.",
    )

    add_heading(document, "8.6 Interpretación del margen", level=2)
    add_body_paragraph(
        document,
        "En esta fase el margen opera como una reserva fija de robustez frente a incertidumbre residual del canal, variabilidad espacial no modelada, tolerancias de emplazamiento e implementación. En fases posteriores convendrá convertirlo en un parámetro asociado a disponibilidad objetivo.",
    )

    add_heading(document, "9. Modelado de terreno y perfil backbone", level=1)
    add_body_paragraph(
        document,
        "El DEM constituye el insumo primario para el modelado longitudinal. La plataforma ya no depende de una cantidad fija de muestras, sino que estima la resolución espacial efectiva del raster y deriva con base en ella el espaciamiento del perfil.",
    )
    add_bullets(
        document,
        [
            "Evita submuestreo del relieve.",
            "Evita sobremuestreo artificial sin sustento físico.",
            "Alinea la discretización del perfil con el poder resolutivo del DEM.",
            "Permite perfiles backbone más consistentes con el insumo topográfico real.",
        ],
    )

    add_heading(document, "9.1 Primera zona de Fresnel", level=2)
    p = document.add_paragraph()
    add_word_equation(p, "r₁ = √((λ · d₁ · d₂) / (d₁ + d₂))")
    p = document.add_paragraph()
    add_word_equation(p, "λ = c / f")

    add_heading(document, "9.2 Criterio de obstrucción", level=2)
    add_bullets(
        document,
        [
            "LOS despejado: L_terrain = 0 dB.",
            "Fresnel obstruido: L_terrain = 10 dB.",
            "NLOS por terreno: L_terrain = 25 dB.",
        ],
    )
    add_body_paragraph(
        document,
        "Este enfoque resume de forma operativa la influencia geométrica del relieve y proporciona una penalización integrable al presupuesto de enlace, aunque todavía sin modelar difracción explícita.",
    )

    add_heading(document, "10. Clutter y clasificación operativa", level=1)
    add_body_paragraph(
        document,
        "El clutter ya se incorpora como pérdida categórica simplificada. Su función es introducir una corrección de entorno cuando la propagación no puede considerarse puramente libre o puramente topográfica.",
    )
    add_bullets(
        document,
        [
            "Abierto: 0 dB.",
            "Rural: 3 dB.",
            "Suburbano: 10 dB.",
            "Urbano: 18 dB.",
            "Vegetación: 15 dB.",
            "Urbano denso: 25 dB.",
        ],
    )
    add_body_paragraph(
        document,
        "La clasificación de cobertura se realiza sobre potencia recibida y funciona como capa de decisión operacional para localizar zonas fuertes, degradadas, marginales o fuera de servicio.",
    )

    add_heading(document, "11. Persistencia operativa, arrastre y trazabilidad", level=1)
    add_body_paragraph(
        document,
        "Toda alta, baja, edición manual o arrastre directo de nodos en el mapa se persiste en un archivo GeoJSON de trabajo. Al soltar un nodo arrastrado, la interfaz actualiza coordenadas, guarda el FeatureCollection y recalcula cobertura, enlaces y estado de nodos.",
    )
    add_body_paragraph(document, "Archivo persistente de trabajo: data/nodes/nodes_working.geojson")

    add_heading(document, "12. Endpoints funcionales", level=1)
    add_bullets(
        document,
        [
            "GET /api/nodes: devuelve nodos persistidos.",
            "POST /api/nodes: persiste el FeatureCollection de nodos.",
            "POST /api/simulate: recalcula cobertura, enlaces y evaluación individual de nodos.",
            "POST /api/profile: calcula perfil backbone con resolución adaptativa basada en el DEM.",
        ],
    )
    add_body_paragraph(
        document,
        "La separación de endpoints favorece desacoplamiento funcional y hace observable cada transacción relevante del sistema, desde persistencia hasta simulación y diagnóstico longitudinal.",
    )

    add_heading(document, "13. Estrategia de validación recomendada", level=1)
    add_numbered(
        document,
        [
            "Verificación geométrica de coordenadas, alturas y coherencia espacial del DEM.",
            "Contraste de perfiles backbone con observación cartográfica y reconocimiento de campo.",
            "Medición de RSSI y SNR en puntos de control para comparar contra la potencia estimada.",
            "Ajuste iterativo de clutter, margen y exponente n con evidencia empírica local.",
        ],
    )

    add_heading(document, "14. Limitaciones actuales", level=1)
    add_bullets(
        document,
        [
            "El clutter aún no es espacial por celda.",
            "El margen aún no es probabilístico ni dependiente de disponibilidad objetivo.",
            "La sensibilidad LoRa se calcula por SF/BW/NF, pero todavía no está calibrada con mediciones reales del hardware.",
            "La difracción aún se aproxima mediante penalizaciones discretas derivadas de LOS/Fresnel.",
            "Longley-Rice e ITU-R P.1812 se implementan como aproximaciones terrain-aware, no como modelos normativos completos.",
        ],
    )

    add_heading(document, "15. Hoja de ruta técnica", level=1)
    add_body_paragraph(
        document,
        "La arquitectura actual ya permite una evolución incremental sin necesidad de rehacer la interfaz ni el contrato principal de datos. Las siguientes fases sugeridas se resumen en la tabla siguiente.",
    )
    add_roadmap_table(document)

    add_heading(document, "16. Evaluación técnica", level=1)
    add_body_paragraph(
        document,
        "Desde una perspectiva de investigación aplicada, la plataforma ya es adecuada para análisis exploratorio, planeación preliminar y contraste cualitativo entre topología, relieve y factibilidad de enlace. Su principal fortaleza reside en la integración consistente entre geografía, topografía, presupuesto de enlace, sensibilidad LoRa dinámica y persistencia operativa dentro de una arquitectura modular.",
    )

    add_heading(document, "17. Conclusión", level=1)
    add_body_paragraph(
        document,
        "La arquitectura actual del simulador RF LoRa constituye una base técnica sólida para investigación, desarrollo experimental y evolución progresiva hacia un entorno de planeación radioeléctrica de mayor fidelidad. El sistema integra persistencia de nodos, cobertura, perfiles backbone y evaluación de enlaces con una estructura suficientemente clara para crecer sin comprometer trazabilidad ni mantenibilidad.",
    )

    appendix = document.add_section(WD_SECTION.NEW_PAGE)
    appendix.top_margin = Inches(0.8)
    appendix.bottom_margin = Inches(0.8)
    appendix.left_margin = Inches(0.9)
    appendix.right_margin = Inches(0.9)
    add_heading(document, "Anexo A. Parámetros iniciales de referencia", level=1)
    add_bullets(
        document,
        [
            "Frecuencia nominal de operación: 915 MHz.",
            "Potencia TX de referencia: 20 dBm.",
            "Ganancia típica de bases: 8 dBi.",
            "Ganancia típica de abonados: 2 dBi.",
            "Perfil LoRa inicial: SF12, BW 125 kHz, CR 4/5 y figura de ruido de 6 dB.",
            "Sensibilidad calculada inicial: aproximadamente -137 dBm.",
            "Margen inicial de diseño: 10 dB.",
            "Modelo DEM de referencia: Continuo de Elevaciones Mexicano 4.0, resolución aproximada de 15 m.",
        ],
    )

    document.save(OUTPUT_DOCX)


if __name__ == "__main__":
    build_report()
