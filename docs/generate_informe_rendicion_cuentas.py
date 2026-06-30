from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from generate_informe_telemetria_residuos import (
    BLUE, BLUE2, GRAY, GREEN, INK, LIGHT, PALE,
    add_body, add_bullets, add_callout, add_heading, add_page_field,
    add_table, set_font,
)


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "Informe_Rendicion_Cuentas_Simulador_RF_LoRa.docx"


def configure(doc):
    sec = doc.sections[0]
    sec.page_width = Inches(8.5)
    sec.page_height = Inches(11)
    sec.top_margin = Inches(0.9)
    sec.bottom_margin = Inches(0.85)
    sec.left_margin = Inches(1.0)
    sec.right_margin = Inches(1.0)
    sec.header_distance = Inches(0.4)
    sec.footer_distance = Inches(0.4)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor.from_string(INK)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.25
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for level, size, before, after, color in (
        (1, 16, 16, 8, BLUE),
        (2, 13, 12, 6, BLUE2),
        (3, 12, 8, 4, INK),
    ):
        style = doc.styles[f"Heading {level}"]
        style.font.name = "Calibri"
        style._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
        style._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True

    for name in ("List Bullet", "List Number"):
        style = doc.styles[name]
        style.font.name = "Calibri"
        style.font.size = Pt(11)
        style.paragraph_format.left_indent = Inches(0.375)
        style.paragraph_format.first_line_indent = Inches(-0.194)
        style.paragraph_format.space_after = Pt(4)
        style.paragraph_format.line_spacing = 1.208

    hp = sec.header.paragraphs[0]
    hp.text = "INFORME DE RESULTADOS  |  SIMULADOR RF LoRa"
    set_font(hp.runs[0], 8.5, bold=True, color=GRAY, name="Calibri")
    add_page_field(sec.footer.paragraphs[0])


def metadata_line(doc, label, value):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(f"{label}: ")
    set_font(r, 10.5, bold=True, color=INK, name="Calibri")
    r = p.add_run(value)
    set_font(r, 10.5, color=INK, name="Calibri")


def build():
    doc = Document()
    configure(doc)

    # Cubierta institucional: patrón editorial_cover, preset grant_proposal.
    doc.add_paragraph().paragraph_format.space_after = Pt(70)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(14)
    r = p.add_run("INFORME TÉCNICO DE RESULTADOS")
    set_font(r, 11, bold=True, color=BLUE2, name="Calibri")

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(12)
    r = p.add_run("Desarrollo de un simulador RF LoRa\npara telemetría y georreferenciación")
    set_font(r, 27, bold=True, color=BLUE, name="Calibri")

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(30)
    r = p.add_run("Rendición de cuentas sobre las actividades realizadas, la metodología empleada, los productos obtenidos y su utilidad pública")
    set_font(r, 13.5, color=INK, name="Calibri")

    add_callout(doc, "Propósito del informe", "Presentar a la entidad financiadora, con lenguaje técnico y verificable, qué desarrollamos con los recursos aportados, cómo lo realizamos y para qué puede utilizarse el resultado.", color=GREEN, fill="EAF5F0")
    metadata_line(doc, "Responsable", "Profesor-investigador responsable del proyecto")
    metadata_line(doc, "Área de aplicación", "Telemetría, georreferenciación y planeación de redes LoRa")
    metadata_line(doc, "Zona de estudio", "Lerma, Estado de México")
    metadata_line(doc, "Fecha del informe", "30 de junio de 2026")
    doc.add_page_break()

    add_heading(doc, "Resumen ejecutivo", 1)
    add_body(doc, "Durante el periodo de trabajo desarrollamos una plataforma de simulación radioeléctrica orientada al análisis de redes LoRa sobre topografía real. El producto obtenido es una aplicación web funcional que integra un mapa interactivo, edición y persistencia de nodos, cálculo de cobertura, evaluación de enlaces, perfiles de terreno y análisis de línea de vista y zona de Fresnel. El desarrollo se realizó con Python y Flask en el backend, Leaflet en la interfaz cartográfica y archivos geoespaciales abiertos —GeoTIFF y GeoJSON— para los datos de elevación, nodos y resultados.")
    add_body(doc, "La finalidad de este trabajo fue crear una herramienta propia de investigación aplicada que permitiera estudiar, antes de instalar infraestructura, dónde conviene ubicar estaciones base, qué zonas presentan condiciones favorables o adversas de propagación y qué margen radioeléctrico puede esperarse. El caso de uso que guía la investigación es una red de telemetría y georreferenciación para vehículos recolectores de residuos, en la cual cada vehículo obtendría su posición mediante GNSS y transmitiría mensajes compactos a través de LoRa hacia estaciones conectadas a una plataforma de supervisión.")
    add_body(doc, "El resultado alcanzado corresponde a la etapa de diseño, simulación y validación computacional. No afirmamos que ya exista una red municipal instalada ni que se esté recibiendo telemetría vehicular en producción. Lo que entregamos es el instrumento técnico que permite planear esa red, comparar alternativas, documentar decisiones y reducir el riesgo de una fase posterior de prototipado y despliegue en campo.")
    add_callout(doc, "Resultado central", "Se construyó un simulador RF LoRa reproducible y extensible, capaz de relacionar ubicación geográfica, relieve, parámetros de radio y estado de enlace dentro de una sola plataforma de análisis.")

    add_heading(doc, "1. Antecedentes y necesidad atendida", 1)
    add_body(doc, "La supervisión de vehículos recolectores requiere conocer su posición, continuidad de recorrido y estado de comunicación. Las soluciones comerciales de rastreo suelen depender de cobertura celular y de plataformas cerradas. En contraste, una red LoRa puede ser útil para mensajes breves de posición y telemetría en áreas donde se busque infraestructura propia, costos recurrentes controlados o cobertura complementaria. Sin embargo, desplegar gateways sin un estudio previo puede producir zonas de sombra, enlaces frágiles y gastos de instalación que después deben corregirse.")
    add_body(doc, "A partir de esa necesidad planteamos una pregunta de investigación aplicada: ¿cómo evaluar, con información topográfica local y parámetros radioeléctricos explícitos, la factibilidad preliminar de una red LoRa para el seguimiento de unidades móviles? La respuesta fue desarrollar un simulador que permitiera construir escenarios, mover estaciones y terminales sobre el mapa, recalcular resultados y revisar la causa física de los enlaces favorables o desfavorables.")
    add_heading(doc, "1.1 Objetivo general", 2)
    add_body(doc, "Desarrollar una plataforma computacional para simular cobertura y enlaces LoRa sobre terreno real, como apoyo a la planeación de una futura aplicación de telemetría y georreferenciación de vehículos recolectores de residuos.")
    add_heading(doc, "1.2 Objetivos específicos cumplidos", 2)
    add_bullets(doc, [
        "Integrar un modelo digital de elevaciones de la zona de estudio.",
        "Implementar modelos de pérdida de propagación y presupuesto de enlace.",
        "Calcular la sensibilidad LoRa a partir de SF, ancho de banda y figura de ruido.",
        "Evaluar línea de vista y despeje de la primera zona de Fresnel.",
        "Representar nodos, cobertura y enlaces en una interfaz cartográfica interactiva.",
        "Permitir la edición y persistencia de escenarios mediante GeoJSON.",
        "Documentar la arquitectura, los modelos y las limitaciones del prototipo.",
    ])

    add_heading(doc, "2. Qué desarrollamos", 1)
    add_body(doc, "El producto principal es una aplicación web denominada Simulador RF LoRa. Su estructura separa la presentación cartográfica, la coordinación de solicitudes, el dominio de cálculo radioeléctrico y la gestión de datos geoespaciales. Esta separación fue intencional: facilita verificar cada cálculo, sustituir modelos y reutilizar los resultados en otros sistemas de información geográfica.")
    add_table(doc, ["Producto o capacidad", "Resultado verificable", "Finalidad"], [
        ("Aplicación web Flask", "Interfaz y API local operativas", "Coordinar escenarios, cálculos y resultados."),
        ("Mapa Leaflet", "Visualización de nodos, cobertura y enlaces", "Interpretar espacialmente el comportamiento de la red."),
        ("Editor de nodos", "Alta, modificación, eliminación y arrastre", "Ensayar ubicaciones sin modificar manualmente archivos."),
        ("Persistencia GeoJSON", "Escenario editable conservado en disco", "Reproducir y auditar configuraciones."),
        ("Motor RF modular", "Propagación, sensibilidad y presupuesto de enlace", "Estimar potencia recibida y margen."),
        ("Análisis de terreno", "DEM, perfil, LOS y Fresnel", "Relacionar relieve con viabilidad de enlace."),
        ("Salida de cobertura", "GeoJSON generado por simulación", "Intercambiar resultados con herramientas GIS."),
        ("Documentación técnica", "Arquitectura y modelos descritos", "Dar trazabilidad al trabajo de investigación."),
    ], [2400, 3260, 3700])

    add_heading(doc, "3. Cómo realizamos el trabajo", 1)
    add_heading(doc, "3.1 Diseño de arquitectura", 2)
    add_body(doc, "Organizamos el sistema en cuatro capas. La capa de presentación utiliza HTML, CSS, JavaScript y Leaflet; la capa de aplicación utiliza Flask para exponer servicios; la capa de dominio concentra los cálculos en módulos Python independientes; y la capa de datos utiliza un DEM GeoTIFF y colecciones GeoJSON. Esta arquitectura evitó mezclar la lógica física con el mapa y permitió mantener trazabilidad entre parámetros de entrada y resultados.")
    add_heading(doc, "3.2 Integración de información geoespacial", 2)
    add_body(doc, "Incorporamos un Modelo Digital de Elevaciones del Estado de México. El sistema detecta y carga el archivo raster mediante rasterio, consulta elevaciones puntuales y construye perfiles longitudinales entre transmisor y receptor. El espaciado de las muestras se relaciona con la resolución nativa del DEM para evitar tanto el submuestreo como una precisión artificial que el dato de origen no puede sostener.")
    add_heading(doc, "3.3 Implementación del modelo radioeléctrico", 2)
    add_body(doc, "Implementamos una cadena de cálculo que parte de la distancia geodésica, estima la pérdida de trayectoria, incorpora pérdidas por entorno, cable y terreno, aplica un margen de desvanecimiento y obtiene la potencia recibida. El umbral de recepción no se dejó como una constante: se calcula a partir del ruido térmico, el ancho de banda, la figura de ruido y el SNR mínimo asociado al spreading factor.")
    add_callout(doc, "Presupuesto de enlace", "Pr = Ptx + Gtx + Grx − Ltrayecto − Lcable − Lclutter − Lterreno − Mmargen. Esta expresión funciona como eje integrador y permite identificar qué factor explica el resultado de cada enlace.")
    add_heading(doc, "3.4 Evaluación de terreno y despeje", 2)
    add_body(doc, "Para los enlaces detallados construimos el perfil del terreno, trazamos la recta de línea de vista y calculamos el radio de la primera zona de Fresnel. El sistema identifica obstrucciones y verifica el despeje práctico del 60 %. De esta forma, la evaluación no depende únicamente de la distancia: también considera si el relieve invade el trayecto útil de propagación.")
    add_heading(doc, "3.5 Optimización computacional", 2)
    add_body(doc, "Una grilla de cobertura puede contener miles de puntos. Calcular un perfil completo de terreno para cada celda habría multiplicado las lecturas del raster y reducido severamente la capacidad interactiva. Por ello separamos dos niveles: una cobertura rápida para exploración de intensidades y un análisis detallado con DEM para enlaces, nodos y perfiles seleccionados. Esta decisión preservó la utilidad del mapa sin ocultar qué resultados son aproximados y cuáles incorporan relieve explícito.")

    add_heading(doc, "4. Modelos y parámetros incorporados", 1)
    add_table(doc, ["Elemento", "Implementación realizada", "Interpretación"], [
        ("FSPL", "Pérdida en espacio libre", "Referencia mínima en condiciones ideales."),
        ("FSPL + terrain", "FSPL más clutter, margen y penalización por obstrucción", "Lectura inicial explicable con apoyo del DEM."),
        ("Log-distance", "Exponente según ambiente", "Representación promedio de escenarios abiertos a obstruidos."),
        ("Longley–Rice aproximado", "Combinación terrain-aware simplificada", "Comparación conservadora; no es ITM completo."),
        ("ITU-R P.1812 aproximado", "Clutter, difracción y distancia simplificados", "Comparación de planeación; no es implementación normativa."),
        ("Sensibilidad LoRa", "Cálculo por SF, BW y figura de ruido", "Umbral coherente con la configuración seleccionada."),
        ("LOS y Fresnel", "Perfil DEM y despeje del 60 %", "Identificación de obstrucciones topográficas."),
    ], [2100, 4020, 3240])
    add_body(doc, "La configuración inicial del simulador utiliza 915 MHz, SF12, ancho de banda de 125 kHz, figura de ruido de 6 dB, potencia de transmisión de 20 dBm, altura de estación de 10 m, altura de receptor de 1.5 m y margen de desvanecimiento de 10 dB. Estos valores constituyen un escenario de investigación y pueden modificarse. No representan por sí mismos una autorización regulatoria ni la configuración definitiva de equipos comerciales.")

    add_heading(doc, "5. Resultados obtenidos", 1)
    add_heading(doc, "5.1 Operación integral del simulador", 2)
    add_body(doc, "Logramos cerrar el ciclo completo de trabajo en gabinete: cargar nodos, modificarlos sobre el mapa, guardar el escenario, ejecutar la simulación, visualizar celdas de cobertura, inspeccionar enlaces y generar un perfil topográfico entre estaciones. El backend devuelve resultados estructurados y la interfaz los transforma en capas y paneles de inspección.")
    add_heading(doc, "5.2 Representación diferenciada de la red", 2)
    add_body(doc, "Definimos roles para nodos base principales, nodos base de extensión y nodos abonados. Las estaciones base generan cobertura y participan en enlaces backbone; los abonados se evalúan contra la mejor estación disponible. Esta distinción aproxima el simulador a una topología de red real y evita tratar todos los puntos como transmisores equivalentes.")
    add_heading(doc, "5.3 Trazabilidad de los resultados", 2)
    add_body(doc, "Cada resultado incluye atributos útiles para investigación: potencia recibida, margen, pérdida de trayectoria, pérdida de terreno, estado de línea de vista, despeje de Fresnel, distancia, mejor servidor y clase de cobertura. La información queda disponible en JSON o GeoJSON, lo que permite su inspección, conservación y análisis posterior.")
    add_heading(doc, "5.4 Evidencias del producto", 2)
    add_table(doc, ["Evidencia", "Ubicación en el proyecto"], [
        ("Aplicación y endpoints", "app.py"),
        ("Parámetros y rutas de datos", "config.py"),
        ("Motor de simulación", "rf/simulation.py"),
        ("Propagación y presupuesto", "rf/propagation.py y rf/link_budget.py"),
        ("Sensibilidad LoRa", "rf/lora.py"),
        ("Terreno, LOS y Fresnel", "rf/terrain.py, rf/los.py y rf/fresnel.py"),
        ("Interfaz cartográfica", "templates/index.html y static/js/map.js"),
        ("Escenarios y salida", "data/nodes/*.geojson y static/output/coverage.geojson"),
        ("Documentación", "README.md y docs/"),
    ], [3600, 5760])

    add_heading(doc, "6. Para qué sirve el resultado", 1)
    add_body(doc, "El simulador sirve como instrumento de toma de decisiones antes de invertir en infraestructura física. Permite comparar sitios candidatos, estudiar el efecto de la altura de las antenas, estimar el margen disponible, localizar trayectos con obstrucción y documentar por qué una alternativa es técnicamente preferible a otra. Esto reduce la probabilidad de instalar gateways en lugares que después requieran reubicación o infraestructura adicional.")
    add_heading(doc, "6.1 Aplicación al seguimiento de vehículos recolectores", 2)
    add_body(doc, "En la aplicación prevista, cada vehículo incorporaría un receptor GNSS y un transmisor LoRa o LoRaWAN. El equipo obtendría latitud, longitud, tiempo, velocidad, rumbo y variables básicas de salud; después transmitiría mensajes compactos hacia uno o más gateways. El servidor recibiría los mensajes y actualizaría un tablero con la última posición, el recorrido histórico y alertas operativas. El simulador desarrollado se utilizaría para diseñar el tramo vehículo–gateway y comprobar qué rutas necesitan cobertura adicional.")
    add_bullets(doc, [
        "Supervisión de la ubicación más reciente de cada unidad.",
        "Reconstrucción de recorridos y tiempos de paso.",
        "Detección de zonas recurrentes sin comunicación.",
        "Evaluación de cumplimiento de rutas y paradas prolongadas.",
        "Generación de evidencia para ajustar la ubicación de gateways.",
        "Construcción de una base experimental para investigación en redes LPWAN móviles.",
    ])
    add_callout(doc, "Aclaración tecnológica", "La posición precisa sería obtenida por GNSS; LoRa transportaría las coordenadas y la telemetría. El servicio esperado es de actualización periódica o casi en tiempo real, no rastreo continuo segundo a segundo.", color=GREEN, fill="EAF5F0")

    add_heading(doc, "7. Contribución de los recursos aportados", 1)
    add_body(doc, "Los recursos aportados se tradujeron en capacidad de desarrollo tecnológico y en un producto verificable. El trabajo integró conocimientos de radiofrecuencia, propagación, sistemas de información geográfica, programación web y tratamiento de datos espaciales. El valor generado no se limita al código: incluye la metodología de simulación, la organización modular, los escenarios reproducibles, la documentación y una base que puede emplearse en formación de estudiantes y en proyectos posteriores de investigación aplicada.")
    add_table(doc, ["Aportación generada", "Valor para la entidad financiadora"], [
        ("Prototipo funcional propio", "Reduce dependencia de herramientas cerradas y permite adaptar los modelos."),
        ("Metodología reproducible", "Permite justificar decisiones de ubicación y parámetros."),
        ("Datos y formatos abiertos", "Facilita interoperabilidad, auditoría y continuidad del proyecto."),
        ("Capacidad institucional", "Fortalece competencias en RF, GIS, IoT y desarrollo de software."),
        ("Base para demostración", "Permite preparar pilotos con menor incertidumbre técnica."),
        ("Material académico", "Apoya formación, tesis y experimentos de investigación aplicada."),
    ], [3300, 6060])
    add_body(doc, "Este informe no asigna montos a partidas específicas porque esa información presupuestal no está contenida en el repositorio técnico revisado. La comprobación financiera debe acompañarse con los registros administrativos correspondientes. Aquí rendimos cuentas del producto técnico desarrollado y de la relación entre las actividades ejecutadas y los resultados observables.")

    add_heading(doc, "8. Alcances y limitaciones", 1)
    add_body(doc, "La transparencia sobre el grado de madurez es parte de la rendición de cuentas. El simulador produce estimaciones útiles para planeación, pero todavía no constituye una certificación de cobertura. Los modelos avanzados incluidos son aproximaciones y la pérdida por clutter se representa mediante categorías. La grilla rápida no calcula un perfil DEM completo por celda. Además, todavía no se ha realizado una campaña sistemática de mediciones RSSI, SNR y tasa de entrega sobre vehículos en movimiento.")
    add_bullets(doc, [
        "No se ha instalado aún una red LoRa municipal de producción.",
        "No se ha desarrollado todavía el dispositivo vehicular GNSS–LoRa definitivo.",
        "No existe aún un servidor productivo de telemetría ni un tablero de flota integrado al simulador.",
        "La precisión final dependerá de antenas, alturas, pérdidas reales, entorno construido y calibración de campo.",
        "La frecuencia, potencia y plan de canales deberán verificarse contra la regulación aplicable antes de transmitir.",
    ])
    add_callout(doc, "Interpretación correcta", "El producto financiado ha alcanzado una prueba de concepto funcional para análisis y diseño. La siguiente etapa natural es la validación experimental en campo, no la declaración de una red ya operativa.", color="A66A00", fill="FFF4DD")

    add_heading(doc, "9. Continuidad científica y tecnológica", 1)
    add_body(doc, "El trabajo realizado deja una base clara para continuar la investigación. La prioridad técnica es contrastar el modelo con mediciones obtenidas en recorridos reales. Un vehículo de prueba puede registrar coordenadas, RSSI, SNR, contador de trama y gateway receptor; esos datos permitirían ajustar los exponentes de propagación, las pérdidas de clutter y el margen de diseño. Posteriormente sería posible construir el prototipo embarcado y la cadena de ingestión de telemetría.")
    add_body(doc, "También identificamos extensiones concretas del simulador: importar rutas como líneas, calcular estadísticas de cobertura por recorrido, superponer mediciones, estimar tiempo en aire y capacidad por flota, evaluar la falla de un gateway y mostrar el segundo mejor servidor. Estas actividades no se presentan como resultados ya concluidos, sino como continuidad lógica habilitada por la plataforma que sí fue desarrollada.")

    add_heading(doc, "10. Conclusiones", 1)
    add_body(doc, "Con el apoyo recibido desarrollamos una herramienta de investigación aplicada que transforma datos topográficos y parámetros de radio en información útil para diseñar redes LoRa. El simulador permite construir escenarios, visualizar cobertura, estudiar enlaces y explicar el efecto del terreno mediante línea de vista y Fresnel. La arquitectura modular y los formatos abiertos aseguran que el trabajo pueda verificarse, ampliarse y reutilizarse.")
    add_body(doc, "El propósito final es apoyar una solución de telemetría y georreferenciación para vehículos recolectores de residuos. La contribución realizada hasta este momento se concentra en el fundamento radioeléctrico y geoespacial de esa solución. Hemos producido el instrumento que permite pasar de una idea general a hipótesis de despliegue comparables y documentadas. La validación de campo y el desarrollo de la plataforma operativa constituyen etapas posteriores claramente identificadas.")
    add_callout(doc, "Rendición de cuentas", "El recurso aportado permitió materializar una prueba de concepto funcional, documentada y verificable. Su valor reside en reducir incertidumbre técnica, fortalecer capacidad institucional y preparar con bases medibles una futura red de telemetría vehicular.", color=GREEN, fill="EAF5F0")

    doc.add_page_break()
    add_heading(doc, "Anexo. Relación entre actividades y productos", 1)
    add_table(doc, ["Actividad ejecutada", "Producto obtenido", "Evidencia"], [
        ("Diseño de arquitectura", "Separación web, dominio RF y datos", "app.py, rf/ y documentación"),
        ("Integración del DEM", "Consulta de elevación y perfiles", "rf/terrain.py y GeoTIFF"),
        ("Implementación RF", "Pérdidas, sensibilidad y margen", "rf/propagation.py, rf/lora.py, rf/link_budget.py"),
        ("Análisis geométrico", "LOS y zona de Fresnel", "rf/los.py y rf/fresnel.py"),
        ("Simulación espacial", "Cobertura, enlaces y evaluación", "rf/simulation.py"),
        ("Desarrollo de interfaz", "Mapa, nodos e inspector", "templates/ y static/"),
        ("Persistencia", "Escenarios y resultados GeoJSON", "data/nodes/ y static/output/"),
        ("Documentación", "Guías, modelos e informe de arquitectura", "README.md y docs/"),
    ], [3100, 3300, 2960])

    core = doc.core_properties
    core.title = "Informe técnico de resultados del Simulador RF LoRa"
    core.subject = "Rendición de cuentas técnica a la entidad financiadora"
    core.author = "Profesor-investigador responsable del proyecto"
    core.keywords = "rendición de cuentas, LoRa, simulación RF, telemetría, georreferenciación"
    core.comments = "Informe elaborado a partir de productos verificables en el repositorio técnico."
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
