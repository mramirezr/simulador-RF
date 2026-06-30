from pathlib import Path
from datetime import date

from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "Informe_Tecnico_Telemetria_Georreferenciacion_LoRa_Residuos.docx"

BLUE = "1F4E79"
BLUE2 = "2E75B6"
INK = "243746"
PALE = "EAF2F8"
LIGHT = "F3F6F8"
GRAY = "667684"
GREEN = "2E7D5B"
AMBER = "A66A00"
RED = "A33A3A"


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=90, start=120, bottom=90, end=120):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for m, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{m}"))
        if node is None:
            node = OxmlElement(f"w:{m}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def keep_row_together(row):
    tr_pr = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    tr_pr.append(cant_split)


def set_table_geometry(table, widths):
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_pr = table._tbl.tblPr
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:w"), str(sum(widths)))
    tbl_w.set(qn("w:type"), "dxa")
    tbl_ind = tbl_pr.find(qn("w:tblInd"))
    if tbl_ind is None:
        tbl_ind = OxmlElement("w:tblInd")
        tbl_pr.append(tbl_ind)
    tbl_ind.set(qn("w:w"), "120")
    tbl_ind.set(qn("w:type"), "dxa")
    grid = table._tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for width in widths:
        col = OxmlElement("w:gridCol")
        col.set(qn("w:w"), str(width))
        grid.append(col)
    for row in table.rows:
        for idx, cell in enumerate(row.cells):
            tc_w = cell._tc.get_or_add_tcPr().find(qn("w:tcW"))
            if tc_w is None:
                tc_w = OxmlElement("w:tcW")
                cell._tc.get_or_add_tcPr().append(tc_w)
            tc_w.set(qn("w:w"), str(widths[idx]))
            tc_w.set(qn("w:type"), "dxa")
            set_cell_margins(cell)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def set_font(run, size=None, bold=None, color=None, italic=None, name="Aptos"):
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), name)
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def add_page_field(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = paragraph.add_run("Página ")
    set_font(run, 9, color=GRAY)
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    paragraph._p.append(fld)


def add_heading(doc, text, level=1):
    p = doc.add_paragraph(style=f"Heading {level}")
    p.add_run(text)
    return p


def add_body(doc, text, bold_lead=None):
    p = doc.add_paragraph(style="Normal")
    if bold_lead and text.startswith(bold_lead):
        r = p.add_run(bold_lead)
        r.bold = True
        p.add_run(text[len(bold_lead):])
    else:
        p.add_run(text)
    return p


def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(item)


def add_numbers(doc, items):
    numbering = doc.part.numbering_part.element
    style = doc.styles["List Number"]
    base_num_id = int(style.element.pPr.numPr.numId.val)
    base_num = next(n for n in numbering.findall(qn("w:num")) if int(n.get(qn("w:numId"))) == base_num_id)
    abstract_id = base_num.find(qn("w:abstractNumId")).get(qn("w:val"))
    existing = [int(n.get(qn("w:numId"))) for n in numbering.findall(qn("w:num"))]
    new_num_id = max(existing) + 1
    num = OxmlElement("w:num")
    num.set(qn("w:numId"), str(new_num_id))
    abstract = OxmlElement("w:abstractNumId")
    abstract.set(qn("w:val"), abstract_id)
    num.append(abstract)
    override = OxmlElement("w:lvlOverride")
    override.set(qn("w:ilvl"), "0")
    start = OxmlElement("w:startOverride")
    start.set(qn("w:val"), "1")
    override.append(start)
    num.append(override)
    numbering.append(num)
    for item in items:
        p = doc.add_paragraph(style="List Number")
        num_pr = p._p.get_or_add_pPr().get_or_add_numPr()
        num_pr.get_or_add_ilvl().val = 0
        num_pr.get_or_add_numId().val = new_num_id
        p.add_run(item)


def add_callout(doc, label, text, color=BLUE, fill=PALE):
    table = doc.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    set_table_geometry(table, [9360])
    cell = table.cell(0, 0)
    shade(cell, fill)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(f"{label}. ")
    set_font(r, 10.5, bold=True, color=color)
    r = p.add_run(text)
    set_font(r, 10.5, color=INK)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def add_table(doc, headers, rows, widths):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    set_repeat_table_header(table.rows[0])
    for i, header in enumerate(headers):
        shade(table.rows[0].cells[i], BLUE)
        p = table.rows[0].cells[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r = p.add_run(header)
        set_font(r, 9.5, bold=True, color="FFFFFF")
    for row_data in rows:
        new_row = table.add_row()
        keep_row_together(new_row)
        cells = new_row.cells
        for i, value in enumerate(row_data):
            if len(table.rows) % 2 == 1:
                shade(cells[i], LIGHT)
            p = cells[i].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(str(value))
            set_font(r, 9.2, color=INK)
    set_table_geometry(table, widths)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return table


def configure_styles(doc):
    sec = doc.sections[0]
    sec.page_width = Inches(8.5)
    sec.page_height = Inches(11)
    sec.top_margin = Inches(0.82)
    sec.bottom_margin = Inches(0.78)
    sec.left_margin = Inches(1.0)
    sec.right_margin = Inches(1.0)
    sec.header_distance = Inches(0.36)
    sec.footer_distance = Inches(0.38)

    normal = doc.styles["Normal"]
    normal.font.name = "Aptos"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Aptos")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Aptos")
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = RGBColor.from_string(INK)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.1

    for level, size, before, after, color in ((1, 16, 16, 7, BLUE), (2, 13, 11, 5, BLUE2), (3, 11.5, 8, 3, INK)):
        style = doc.styles[f"Heading {level}"]
        style.font.name = "Aptos Display"
        style._element.rPr.rFonts.set(qn("w:ascii"), "Aptos Display")
        style._element.rPr.rFonts.set(qn("w:hAnsi"), "Aptos Display")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True

    for name in ("List Bullet", "List Number"):
        style = doc.styles[name]
        style.font.name = "Aptos"
        style.font.size = Pt(10.5)
        style.paragraph_format.left_indent = Inches(0.5)
        style.paragraph_format.first_line_indent = Inches(-0.25)
        style.paragraph_format.space_after = Pt(4)
        style.paragraph_format.line_spacing = 1.1

    hp = sec.header.paragraphs[0]
    hp.text = "INFORME TÉCNICO  |  RED LoRa PARA RECOLECCIÓN DE RESIDUOS"
    set_font(hp.runs[0], 8.5, bold=True, color=GRAY)
    add_page_field(sec.footer.paragraphs[0])


def build():
    doc = Document()
    configure_styles(doc)

    # Portada editorial
    doc.add_paragraph().paragraph_format.space_after = Pt(70)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("INFORME TÉCNICO")
    set_font(r, 11, bold=True, color=BLUE2)
    p.paragraph_format.space_after = Pt(14)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Telemetría y georreferenciación\nde vehículos recolectores")
    set_font(r, 28, bold=True, color=BLUE)
    p.paragraph_format.space_after = Pt(12)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Uso del Simulador RF LoRa para el diseño y despliegue de una red de localización casi en tiempo real")
    set_font(r, 14, color=INK)
    p.paragraph_format.space_after = Pt(32)

    add_callout(doc, "Propósito", "Convertir el simulador existente en una herramienta de ingeniería para ubicar gateways, verificar enlaces y reducir el riesgo del despliegue antes de instalar infraestructura en campo.")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Ámbito de referencia: Lerma, Estado de México  ·  Versión 1.0  ·  30 de junio de 2026")
    set_font(r, 9.5, color=GRAY)
    doc.add_page_break()

    add_heading(doc, "Resumen ejecutivo", 1)
    add_body(doc, "El simulador RF LoRa del proyecto es una base adecuada para la planeación preliminar de una red de telemetría vehicular: permite colocar y mover nodos en un mapa Leaflet, cargar un modelo digital de elevaciones, estimar potencia recibida, comparar modelos de propagación, revisar línea de vista y despeje de Fresnel, y exportar cobertura y enlaces en GeoJSON. Estas capacidades permiten ensayar ubicaciones de gateways y rutas de vehículos antes del despliegue físico.")
    add_body(doc, "Sin embargo, el simulador no constituye por sí solo la aplicación de rastreo. El producto operativo requiere, además, dispositivos embarcados con GNSS y radio LoRa/LoRaWAN, gateways con salida IP, un servidor de red, un servicio de ingestión y almacenamiento temporal-geoespacial, una API y un tablero de operación. La simulación es la fase de diseño y validación del canal; la plataforma de telemetría es la fase de explotación.")
    add_callout(doc, "Conclusión principal", "La solución debe plantearse como seguimiento casi en tiempo real, no como rastreo continuo. Un intervalo inicial de 30 a 60 segundos por vehículo, adaptable por movimiento y eventos, es un punto de partida razonable para el piloto; su viabilidad final depende de capacidad de aire, pérdidas de paquetes, regulación aplicable y mediciones de campo.", color=GREEN, fill="EAF5F0")
    add_table(doc, ["Componente", "Estado en el proyecto", "Acción necesaria"], [
        ("Planeación RF y terreno", "Disponible", "Calibrar con mediciones RSSI/SNR y rutas reales."),
        ("Mapa y edición de nodos", "Disponible", "Añadir capas de rutas, patios, zonas críticas y sitios candidatos."),
        ("Dispositivo vehicular GNSS + LoRa", "No incluido", "Diseñar prototipo, alimentación, antenas, firmware y almacenamiento local."),
        ("LoRaWAN/gateways/servidor", "No incluido", "Seleccionar arquitectura y dimensionar capacidad y backhaul."),
        ("Aplicación de monitoreo", "No incluido", "Implementar ingestión, base geoespacial, API, alertas e interfaz operacional."),
    ], [2200, 1900, 5260])

    add_heading(doc, "1. Objetivo, alcance y supuestos", 1)
    add_heading(doc, "1.1 Objetivo", 2)
    add_body(doc, "Definir cómo utilizar el simulador para diseñar una red LoRa destinada a recibir telemetría y posiciones GNSS de vehículos recolectores de residuos, visualizar su ubicación y estado operativo, y generar información útil para supervisión de rutas, atención de incidencias y análisis histórico.")
    add_heading(doc, "1.2 Alcance", 2)
    add_bullets(doc, [
        "Planeación de cobertura y enlaces en gabinete con topografía real.",
        "Arquitectura de referencia desde el equipo vehicular hasta el tablero web.",
        "Modelo mínimo de mensajes de telemetría y georreferenciación.",
        "Metodología de diseño, piloto, calibración y despliegue por fases.",
        "Criterios de aceptación, riesgos, seguridad, operación y mantenimiento.",
    ])
    add_heading(doc, "1.3 Supuestos de diseño", 2)
    add_bullets(doc, [
        "El área inicial es Lerma y su entorno; las rutas, flota, horarios y sitios definitivos deberán proporcionarse para cerrar el dimensionamiento.",
        "La frecuencia de simulación por defecto es 915 MHz porque así está configurado el software; el plan de frecuencias, potencia, antenas y ocupación debe validarse contra la normativa mexicana vigente antes de transmitir.",
        "Los vehículos cuentan con alimentación de 12/24 V y existe una ubicación viable para antenas GNSS y LoRa.",
        "Los gateways dispondrán de backhaul Ethernet, fibra o celular; LoRa transporta el tramo vehículo–gateway, no sustituye el enlace IP del gateway.",
        "La localización proviene de GNSS en el vehículo. LoRa transporta coordenadas; no debe suponerse que LoRa calcula por sí mismo una posición precisa.",
    ])

    add_heading(doc, "2. Capacidades del simulador aplicables", 1)
    add_body(doc, "La aplicación Flask expone los endpoints /api/nodes, /api/simulate y /api/profile. El motor utiliza nodos GeoJSON, un DEM GeoTIFF y módulos separados para propagación, sensibilidad LoRa, presupuesto de enlace, terreno, línea de vista, Fresnel, clutter y simulación. Esta modularidad facilita conservar el simulador como banco de ingeniería mientras se construye la plataforma operacional por separado.")
    add_table(doc, ["Capacidad", "Uso en el proyecto de recolección", "Precaución"], [
        ("Edición de nodos sobre Leaflet", "Probar azoteas, torres, patios y puntos de repetición.", "La disponibilidad legal, energía, altura y backhaul deben verificarse en sitio."),
        ("DEM y perfil longitudinal", "Detectar cerros, depresiones y trayectos con obstrucción.", "El DEM no representa edificios, arbolado, vehículos ni cambios recientes."),
        ("LOS y 60 % de Fresnel", "Revisar enlaces críticos gateway–ruta y backbone.", "La antena móvil cambia de altura y orientación; aplicar margen conservador."),
        ("Presupuesto de enlace", "Comparar potencia, ganancias, cable, clutter y margen.", "Los parámetros deben coincidir con hardware real y límites autorizados."),
        ("Grilla de cobertura", "Explorar huecos de servicio y mejor servidor.", "La grilla rápida no calcula perfil DEM detallado por celda."),
        ("GeoJSON", "Intercambiar resultados con QGIS y capas municipales.", "Versionar escenarios y registrar parámetros para reproducibilidad."),
    ], [1900, 3840, 3620])
    add_heading(doc, "2.1 Parámetros actuales de referencia", 2)
    add_table(doc, ["Parámetro", "Valor predeterminado", "Interpretación"], [
        ("Frecuencia", "915 MHz", "Valor de simulación; confirmar plan de operación."),
        ("SF / BW / NF", "SF12 / 125 kHz / 6 dB", "Alta sensibilidad, mayor tiempo en aire y menor capacidad."),
        ("Potencia TX", "20 dBm", "Debe ajustarse al equipo y regulación."),
        ("Ganancias TX/RX", "8 / 2 dBi", "Representan hoy una base y un receptor; revisar para antena vehicular."),
        ("Alturas TX/RX", "10 / 1.5 m", "Gateway y terminal móvil de referencia."),
        ("Margen de desvanecimiento", "10 dB", "Reserva inicial que debe contrastarse en campo."),
        ("Resolución / radio", "500 m / 10 km", "Adecuado para exploración; refinar zonas críticas."),
    ], [2300, 2200, 4860])
    add_callout(doc, "Limitación crítica", "Los modos Longley–Rice e ITU-R P.1812 del proyecto son aproximaciones orientadas a comparación, no implementaciones normativas completas. Los resultados no deben utilizarse como certificación ni sustituir una campaña de medición.", color=AMBER, fill="FFF4DD")

    add_heading(doc, "3. Arquitectura de solución propuesta", 1)
    add_body(doc, "La arquitectura recomendada separa el plano RF, el plano de transporte IP y el plano de aplicación. Esta separación permite cambiar gateways, servidor LoRaWAN o tablero sin reescribir el firmware completo ni mezclar la simulación con el sistema productivo.")
    add_table(doc, ["Capa", "Componentes", "Responsabilidad"], [
        ("Vehículo", "GNSS, MCU, radio LoRa/LoRaWAN, memoria, sensores, antenas, fuente protegida", "Adquirir posición, formar mensajes, almacenar cuando no hay enlace y transmitir eventos."),
        ("Acceso RF", "Gateways elevados y antenas", "Recibir tramas de múltiples vehículos y reenviarlas sin decidir la aplicación."),
        ("Backhaul", "Ethernet/fibra/LTE con VPN o TLS", "Transportar paquetes del gateway al servidor."),
        ("Red LoRaWAN", "Network Server + Join Server", "Autenticación, deduplicación, gestión de sesión y entrega de uplinks."),
        ("Plataforma", "Broker/ingestión, decodificador, API, reglas", "Validar, normalizar, detectar eventos y exponer datos."),
        ("Datos", "Base temporal y geoespacial", "Guardar última posición, recorridos, eventos, salud y auditoría."),
        ("Operación", "Mapa, alertas, reportes, administración", "Monitorear flota, cobertura, rutas e incidencias."),
    ], [1250, 3860, 4250])
    add_heading(doc, "3.1 Flujo de extremo a extremo", 2)
    add_numbers(doc, [
        "El GNSS calcula latitud, longitud, tiempo, velocidad, rumbo y calidad de fijación.",
        "El firmware aplica reglas de envío: intervalo, cambio de rumbo, movimiento, geocerca, alarma o recuperación de enlace.",
        "El mensaje binario se cifra y transmite por LoRaWAN; uno o más gateways pueden recibirlo.",
        "El servidor de red deduplica la trama, valida la sesión y entrega el payload al servicio de ingestión.",
        "La plataforma decodifica, valida rangos, conserva el dato crudo y escribe posición/telemetría normalizadas.",
        "El motor de reglas genera alertas y actualiza la última posición; el tablero refresca el mapa por WebSocket o consulta corta.",
        "Los datos históricos alimentan indicadores de ruta, tiempos, zonas sin cobertura y mantenimiento del dispositivo.",
    ])
    add_heading(doc, "3.2 LoRaWAN frente a LoRa punto a punto", 2)
    add_body(doc, "Para una flota con varios gateways y crecimiento gradual se recomienda LoRaWAN: ofrece identificación de dispositivos, cifrado, deduplicación y separación entre red y aplicación. Un enlace LoRa propietario puede servir en una prueba muy pequeña, pero obliga a desarrollar direccionamiento, seguridad, reintentos, control de capacidad y operación multi-gateway; esa deuda aparece rápido y suele morder cuando la flota deja de ser un experimento.")

    add_heading(doc, "4. Telemetría y modelo de datos", 1)
    add_heading(doc, "4.1 Variables mínimas", 2)
    add_table(doc, ["Grupo", "Campos", "Finalidad"], [
        ("Identidad", "device_id, vehicle_id, seq", "Asociación, orden y detección de duplicados/pérdidas."),
        ("Tiempo", "timestamp GNSS/UTC", "Reconstrucción confiable de recorridos."),
        ("Posición", "lat, lon, alt, speed, heading, hdop/fix", "Mapa, ruta, dirección y calidad de localización."),
        ("Operación", "ignition, motion, route_id, event_flags", "Estado de servicio y eventos."),
        ("Salud", "battery/voltage, temperature, reset_reason", "Mantenimiento preventivo."),
        ("Radio", "RSSI, SNR, gateway_id, frame counters", "Calibración de cobertura y diagnóstico."),
    ], [1500, 4040, 3820])
    add_heading(doc, "4.2 Mensaje recomendado", 2)
    add_body(doc, "El enlace de radio debe usar un payload binario compacto; JSON es útil dentro de la plataforma, no necesariamente en el aire. Un mensaje de posición puede codificar coordenadas como enteros escalados, velocidad y rumbo cuantizados, banderas y voltaje. Debe incluir número de secuencia y tiempo para que la aplicación distinga retrasos, duplicados y recuperación desde memoria local.")
    add_callout(doc, "Política de envío inicial", "Transmitir cada 60 s en movimiento, cada 5–10 min detenido y de inmediato ante alarma, salida de geocerca, pérdida prolongada de ruta o restablecimiento. Durante el piloto se ajustan intervalos por capacidad y valor operativo.")
    add_heading(doc, "4.3 Almacenamiento y visualización", 2)
    add_bullets(doc, [
        "Tabla de última posición para respuesta rápida del mapa.",
        "Serie histórica particionada por fecha y vehículo para recorridos y auditoría.",
        "Catálogos de vehículo, dispositivo, gateway, ruta, turno, operador y geocerca.",
        "Registro inmutable del payload recibido y metadatos de radio para depuración.",
        "Retención diferenciada: alta resolución reciente y agregados para periodos largos.",
    ])

    add_heading(doc, "5. Uso del simulador para el diseño de red", 1)
    add_heading(doc, "5.1 Preparación de insumos", 2)
    add_numbers(doc, [
        "Importar recorridos reales o planeados, patios, estaciones de transferencia, zonas de sombra reportadas y límites operativos.",
        "Levantar sitios candidatos: coordenadas, altura disponible, vista, energía, backhaul, acceso, seguridad física y permisos.",
        "Definir el perfil del terminal móvil: potencia, antena, ganancia, pérdidas, altura efectiva y sensibilidad por SF/BW.",
        "Clasificar ambientes de ruta —abierto, rural, suburbano, urbano, vegetación u obstruido— y documentar el criterio.",
        "Crear un escenario GeoJSON versionado por alternativa de despliegue.",
    ])
    add_heading(doc, "5.2 Ciclo de simulación", 2)
    add_numbers(doc, [
        "Colocar primero los gateways en sitios altos y con backhaul confiable.",
        "Ejecutar una grilla gruesa para identificar huecos y solapamiento entre servidores.",
        "Refinar resolución alrededor de rutas críticas, patios, barrancas y zonas urbanas densas.",
        "Evaluar puntos representativos de las rutas como nodos abonados y revisar mejor servidor y margen.",
        "Abrir perfiles de terreno en enlaces críticos y verificar LOS y 60 % de Fresnel.",
        "Comparar al menos FSPL+terrain, log-distance y un modo conservador; no escoger el escenario más optimista como diseño.",
        "Ajustar ubicación, altura, antenas y número de gateways; repetir hasta cumplir criterios.",
        "Exportar cobertura y registrar parámetros, fecha, versión del DEM y nodos usados.",
    ])
    add_heading(doc, "5.3 Escenarios mínimos", 2)
    add_table(doc, ["Escenario", "Propósito", "Condición sugerida"], [
        ("Nominal", "Operación esperada", "Parámetros medidos, clima normal y todos los gateways disponibles."),
        ("Conservador", "Margen frente a incertidumbre", "Más clutter/pérdida y margen adicional calibrado."),
        ("Falla simple", "Resiliencia", "Retirar un gateway y medir rutas que quedan sin servidor alterno."),
        ("Vehículo desfavorable", "Antena y orientación", "Menor ganancia/altura y pérdidas de instalación."),
        ("Crecimiento", "Capacidad", "Flota e intervalo proyectados a 2–3 años."),
    ], [1700, 3240, 4420])

    add_heading(doc, "6. Dimensionamiento de capacidad", 1)
    add_body(doc, "La cobertura no garantiza capacidad. El tiempo en aire aumenta de forma marcada con spreading factors altos; por eso SF12 no debe convertirse en configuración universal solo porque ofrece mayor sensibilidad. La red debe favorecer ADR o perfiles de radio acordes al enlace, limitar retransmisiones y reservar los mensajes urgentes para eventos verdaderamente excepcionales.")
    add_body(doc, "Como aproximación de planeación: mensajes_por_hora = vehículos × 3600 / intervalo_segundos. Para 100 vehículos a 60 s se generan 6 000 uplinks/h; a 30 s, 12 000 uplinks/h, antes de reintentos y eventos. Este cálculo no sustituye el estudio de tiempo en aire por payload, SF, BW, CR, canales, solapamiento y restricciones regulatorias, pero revela por qué el intervalo debe diseñarse y no elegirse por intuición.")
    add_table(doc, ["Variable", "Debe medirse/calcularse", "Decisión asociada"], [
        ("Tamaño de payload", "Bytes por tipo de mensaje", "Compresión y separación posición/evento."),
        ("Distribución de SF", "% de vehículos por SF", "Ubicación de gateways, ADR y capacidad."),
        ("Tasa de entrega", "PDR por ruta, hora y gateway", "Cobertura, redundancia y reintentos."),
        ("Airtime", "ms por trama y total por canal", "Intervalo máximo sostenible."),
        ("Colisiones", "Pérdidas correlacionadas con carga", "Canales, gateways y escalamiento."),
        ("Latencia", "p50, p95 y p99 extremo a extremo", "SLA operativo y refresco del tablero."),
    ], [1900, 3400, 4060])

    add_heading(doc, "7. Campaña de campo y calibración", 1)
    add_body(doc, "La calibración cierra la brecha entre la cartografía y la calle. Se recomienda instrumentar uno o dos vehículos con un registrador que conserve posición GNSS, tiempo, contador, SF, potencia, RSSI, SNR, gateway receptor y resultado de entrega. Las pruebas deben cubrir rutas completas, ambos sentidos, horarios, clima razonablemente diverso y condiciones de instalación definitivas.")
    add_numbers(doc, [
        "Validar antenas, pérdidas de cable, alimentación y ubicación física antes de comparar el modelo.",
        "Recorrer rutas y transmitir una secuencia conocida con marcas de tiempo y posición.",
        "Generar mapas de PDR, RSSI, SNR, latencia y huecos consecutivos.",
        "Cruzar cada muestra con potencia y clase previstas por el simulador.",
        "Ajustar exponente log-distance, clutter y margen por tipo de ambiente; conservar un conjunto de validación separado.",
        "Repetir las rutas críticas y documentar error residual y condiciones de prueba.",
    ])
    add_callout(doc, "Criterio práctico", "Para localización, una pérdida aislada puede tolerarse; una secuencia larga de pérdidas oculta el recorrido. Además del PDR promedio, medir el tiempo máximo sin actualización y la longitud de los huecos sobre cada ruta.", color=GREEN, fill="EAF5F0")

    add_heading(doc, "8. Aplicación de monitoreo", 1)
    add_heading(doc, "8.1 Funciones prioritarias", 2)
    add_bullets(doc, [
        "Mapa de flota con última posición, rumbo, velocidad, antigüedad del dato y calidad GNSS.",
        "Semáforo de conectividad: en línea, retrasado, sin señal y dispositivo en falla.",
        "Recorrido histórico por vehículo/turno con paradas, tiempo detenido y desviaciones.",
        "Geocercas para patio, transferencia, disposición final y zonas restringidas.",
        "Alertas de salida de ruta, detención anormal, alimentación baja, manipulación y pérdida prolongada de comunicación.",
        "Vista RF operativa con RSSI/SNR, gateway receptor, PDR y mapa de huecos reales.",
        "Exportación de reportes y API para sistemas municipales existentes.",
    ])
    add_heading(doc, "8.2 Indicadores", 2)
    add_table(doc, ["Indicador", "Definición", "Uso"], [
        ("Disponibilidad de posición", "% de intervalos con posición válida", "Calidad global del servicio."),
        ("Latencia p95", "Recepción menos tiempo de captura", "Qué tan ‘en tiempo real’ es la operación."),
        ("Máximo sin actualización", "Mayor brecha por ruta/turno", "Riesgo operacional visible."),
        ("PDR", "Tramas recibidas / esperadas", "Calidad del acceso RF."),
        ("Cumplimiento de ruta", "% de trayecto dentro del corredor", "Supervisión del servicio."),
        ("Salud de flota IoT", "% dispositivos sin alarmas", "Mantenimiento preventivo."),
    ], [2000, 3940, 3420])

    add_heading(doc, "9. Seguridad, privacidad y continuidad", 1)
    add_bullets(doc, [
        "Usar activación y claves únicas por dispositivo; evitar claves compartidas de flota.",
        "Proteger el backhaul con TLS/VPN, credenciales rotables y segmentación de red.",
        "Aplicar control de acceso por roles, MFA para administradores y auditoría de cambios.",
        "Cifrar respaldos y datos sensibles; definir retención y acceso a historiales de ubicación.",
        "Firmar firmware, habilitar actualización segura y proteger interfaces de depuración.",
        "Implementar almacenamiento local circular en el vehículo y reenvío controlado tras una zona sin cobertura.",
        "Supervisar gateways, colas, ingestión, base de datos y retraso de mensajes con alarmas separadas.",
    ])
    add_body(doc, "La ubicación vehicular puede asociarse indirectamente con personas, turnos y patrones operativos. El proyecto debe definir propósito, acceso, retención, transparencia y respuesta a incidentes con el área jurídica y de protección de datos correspondiente, antes de pasar del piloto a producción.")

    add_heading(doc, "10. Plan de implementación", 1)
    add_table(doc, ["Fase", "Entregables", "Salida para avanzar"], [
        ("0. Requisitos", "Flota, rutas, SLA, sitios, normativa, privacidad y operación", "Alcance aprobado y datos de entrada completos."),
        ("1. Diseño RF", "Escenarios, mapas, perfiles, candidatos y presupuesto preliminar", "Sitios prioritarios y riesgos identificados."),
        ("2. Prototipo", "2–5 terminales, 1–2 gateways, ingestión y mapa básico", "Mensajes confiables y datos trazables."),
        ("3. Piloto", "Ruta representativa, campaña de medición y calibración", "Criterios de aceptación cumplidos."),
        ("4. Despliegue", "Infraestructura, dispositivos, capacitación y monitoreo", "Cobertura operacional y soporte activo."),
        ("5. Optimización", "ADR, intervalos, redundancia, reportes y analítica", "SLA sostenido y costo controlado."),
    ], [1300, 4700, 3360])
    add_heading(doc, "10.1 Criterios de aceptación del piloto", 2)
    add_bullets(doc, [
        "Cobertura de todas las rutas prioritarias con umbral de brecha máxima acordado.",
        "PDR y latencia p95 definidos por tipo de zona y horario.",
        "Recuperación de mensajes almacenados sin duplicar eventos en la aplicación.",
        "Precisión GNSS y antigüedad de posición visibles para el operador.",
        "Operación estable durante pérdida de backhaul y reinicio de gateway/terminal.",
        "Procedimientos documentados de alta, reemplazo, baja, claves, firmware y soporte.",
    ])

    add_heading(doc, "11. Riesgos y mitigaciones", 1)
    add_table(doc, ["Riesgo", "Efecto", "Mitigación"], [
        ("Confundir mapa simulado con cobertura garantizada", "Huecos en rutas reales", "Campaña de campo, calibración y margen conservador."),
        ("Usar SF alto para toda la flota", "Airtime, colisiones y latencia", "ADR, más gateways, payload compacto e intervalos adaptativos."),
        ("Antena vehicular mal instalada", "Pérdida variable y patrón degradado", "Pruebas de instalación, plano de tierra, cable corto y control de calidad."),
        ("Gateway sin backhaul o energía", "Zona completa sin actualización", "Respaldo, monitoreo, almacenamiento y solapamiento."),
        ("GNSS degradado", "Posiciones erráticas o ausentes", "Indicador de calidad, filtros, última posición válida y detección de saltos."),
        ("Sobrecarga del backend", "Retraso de tablero/alertas", "Colas, idempotencia, escalado y observabilidad."),
        ("Acceso indebido a historiales", "Riesgo legal y operativo", "RBAC, MFA, auditoría, retención mínima y cifrado."),
    ], [2600, 2860, 3900])

    add_heading(doc, "12. Recomendaciones técnicas al simulador", 1)
    add_bullets(doc, [
        "Importar rutas como LineString y muestrearlas automáticamente a intervalos configurables para evaluar cobertura lineal, no solo puntos manuales.",
        "Agregar escenarios nombrados con versión de parámetros, nodos, DEM y fecha; permitir comparación lado a lado.",
        "Incorporar una capa de mediciones CSV/GeoJSON y ajustar pérdidas por regresión robusta separando calibración y validación.",
        "Calcular estadísticas por ruta: porcentaje con margen, peor margen, longitud de hueco, mejor servidor y redundancia.",
        "Añadir un estimador de airtime/capacidad por SF, payload, intervalo, canales y número de vehículos.",
        "Distinguir explícitamente antena de gateway y antena vehicular en el presupuesto de enlace.",
        "Permitir simulación de falla de gateway y mapa de segundo mejor servidor.",
        "Conservar la advertencia visible de que la grilla rápida no ejecuta LOS/Fresnel detallado por celda.",
    ])

    add_heading(doc, "13. Conclusión", 1)
    add_body(doc, "El simulador aporta una base sólida para decidir dónde instalar infraestructura y qué trayectos requieren atención especial. Su combinación de DEM, GeoJSON, presupuesto de enlace, sensibilidad LoRa, LOS y Fresnel es especialmente útil para reducir visitas improductivas y comparar alternativas antes de invertir.")
    add_body(doc, "El camino correcto es mantener dos productos coordinados: el simulador como herramienta de ingeniería y la plataforma de telemetría como sistema operacional. El primero produce hipótesis y diseños; el segundo recibe posiciones, opera alertas y conserva evidencia. Entre ambos debe existir una campaña de campo que retroalimente RSSI, SNR, PDR y huecos reales al modelo. Esa retroalimentación —más que cualquier mapa bonito— es la que convierte un prototipo en una red confiable.")
    add_callout(doc, "Siguiente decisión", "Definir el tamaño de la flota, rutas y frecuencia máxima tolerable de actualización; con esos tres datos se puede construir el escenario base, estimar capacidad y seleccionar los primeros sitios de gateway.", color=GREEN, fill="EAF5F0")

    add_heading(doc, "Anexo A. Lista de verificación de levantamiento", 1)
    add_bullets(doc, [
        "Coordenadas y altura sobre azotea/torre de cada sitio candidato.",
        "Fotografías panorámicas, obstrucciones, acceso, seguridad y permiso del inmueble.",
        "Energía disponible, respaldo y calidad de tierra física.",
        "Backhaul disponible, operador, señal celular y dirección IP/VPN requerida.",
        "Longitud y tipo de cable, conectores, supresor y ubicación de antena.",
        "Rutas digitales, horarios, velocidad típica, patios y puntos de transferencia.",
        "Inventario vehicular, sistema eléctrico y lugar de montaje del terminal.",
        "Zonas críticas por historial operativo y expectativa de actualización.",
    ])
    doc.add_page_break()
    add_heading(doc, "Anexo B. Trazabilidad con el repositorio", 1)
    add_table(doc, ["Archivo/módulo", "Función relevante"], [
        ("app.py", "API Flask, validación de nodos, simulación y perfil."),
        ("config.py", "Parámetros predeterminados, rutas de DEM, nodos y salida."),
        ("rf/simulation.py", "Grilla, cobertura, enlaces y evaluación de nodos."),
        ("rf/terrain.py", "Carga del DEM, elevación y perfiles."),
        ("rf/propagation.py", "FSPL, log-distance y aproximaciones terrain-aware."),
        ("rf/lora.py", "Sensibilidad por SF, BW y figura de ruido."),
        ("rf/link_budget.py", "Potencia recibida, margen y clasificación."),
        ("rf/los.py / rf/fresnel.py", "Visibilidad y despeje de primera zona de Fresnel."),
        ("templates/index.html / static/js/map.js", "Interfaz Leaflet, edición e inspección."),
    ], [3200, 6160])

    core = doc.core_properties
    core.title = "Informe técnico de telemetría y georreferenciación LoRa"
    core.subject = "Diseño de red para vehículos recolectores de residuos"
    core.author = "Equipo de proyecto / asistencia técnica Codex"
    core.keywords = "LoRa, LoRaWAN, telemetría, GNSS, georreferenciación, residuos, Lerma"
    core.comments = "Elaborado a partir del código y documentación del simulador RF LoRa."
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
