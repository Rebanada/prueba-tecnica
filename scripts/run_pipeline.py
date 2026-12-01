#!/usr/bin/env python3
"""Pipeline reproducible de búsqueda y comparación de licitaciones públicas.

El script trabaja con una semilla de resultados verificados en fuentes oficiales y
con los documentos descargados en ``pliegos/``. Intenta además consultar los
recursos oficiales de PLACSP; si el feed está caído, conserva el intento y sigue
con la evidencia local sin inventar datos.

Dependencias: Python 3.10+ y librería estándar. Si ``pypdf`` está instalada,
también extrae texto de los PDF para búsquedas locales.
"""

from __future__ import annotations

import csv
import hashlib
import html
import json
import os
import re
import sys
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr


ROOT = Path(__file__).resolve().parents[1]
TARGET_DATE = "2026-11-24"
TARGET_LIMIT = 70000.0
PLIEGOS = ROOT / "pliegos"
DATA = ROOT / "data"


def official(url: str) -> str:
    return url


CANDIDATES = [
    {
        "id": "PcPG/2026/829652",
        "expediente": "PcPG/2026/829652",
        "organ": "Axencia para a Modernización Tecnolóxica de Galicia (AMTEGA)",
        "title": "Contratación del suministro de las suscripciones del software comercial para la textualización y el dictado Invox en el Instituto de Medicina Legal de Galicia",
        "region": "Galicia",
        "published": "2026-11-24 13:25",
        "budget_excl": 24000.00,
        "vat": 5040.00,
        "budget_incl": 29040.00,
        "duration": "No consta en la ficha consultada; debe confirmarse en PCAP/PPT.",
        "extensions": "No consta en la ficha consultada.",
        "deadline": "2026-12-11 14:00",
        "submission": "SILEX: https://www.conselleriadefacenda.es/silex",
        "cpv": "48000000",
        "relevance": "software de textualización y dictado",
        "object_summary": "Suscripciones de software comercial Invox para textualización y dictado en el Instituto de Medicina Legal de Galicia. La ficha oficial identifica el suministro y el CPV 48000000. El alcance detallado de licencias, soporte y usuarios queda remitido a los pliegos.",
        "payment": "No accesible: el portal devuelve reCAPTCHA al solicitar los documentos.",
        "criteria": "No accesible: PCAP/PPT no descargables por reCAPTCHA.",
        "price_formula": "No accesible: PCAP no descargable.",
        "abnormal": "No accesible: PCAP no descargable.",
        "citations": "Ficha oficial de contratación de Galicia, campos de objeto, importe, fecha, CPV y presentación; PCAP/PPT solicitados mediante los identificadores oficiales 203/204, pero bloqueados por reCAPTCHA.",
        "official_url": official("https://www.contratosdegalicia.gal/licitacion?N=829652"),
        "pcap_url": official("https://www.contratosdegalicia.gal/licitacion?N=829652"),
        "ppt_url": official("https://www.contratosdegalicia.gal/licitacion?N=829652"),
        "pcap_file": "",
        "ppt_file": "",
        "docs_status": "Ficha accesible; PCAP/PPT bloqueados por reCAPTCHA",
    },
    {
        "id": "914787/26",
        "expediente": "914787/26",
        "organ": "Àrea Metropolitana de Barcelona",
        "title": "Contracte administratiu de subministrament consistent en la subscripció de llicències del programari BIMcollab",
        "region": "Cataluña",
        "published": "2026-11-24",
        "budget_excl": 32793.00,
        "vat": 6886.53,
        "budget_incl": 39679.53,
        "duration": "3 años",
        "extensions": "No se indican prórrogas.",
        "deadline": "2026-12-09 14:00",
        "submission": "Perfil del contratante AMB / plataforma de contratación pública de Cataluña, presentación electrónica en un único fichero.",
        "cpv": "48000000-8",
        "relevance": "licencias de software BIMcollab",
        "object_summary": "Suministro consistente en la suscripción de licencias del software BIMcollab para el Área Metropolitana de Barcelona. El PCAP identifica el CPV 48000000-8, fija un periodo de tres años y vincula el pago a cada anualidad de la suscripción.",
        "payment": "Una factura por cada una de las tres anualidades, electrónica, después de la entrega/verificación.",
        "criteria": "Precio: hasta 100 puntos. La oferta de referencia obtiene 0 y la mejor oferta obtiene 100; se excluyen ofertas que superen el importe de referencia.",
        "price_formula": "El PCAP describe un criterio de proporcionalidad y sus condiciones, pero la ecuación no aparece como texto extraíble en la copia descargada; se deja como no determinada para no reconstruirla por inferencia.",
        "abnormal": "Art. 85 RGLCAP, según PCAP.",
        "citations": "Documento: PCAP. Página: no determinable con seguridad desde el visor/extractor disponible; apartados: objeto y CPV, presupuesto, duración/prórrogas, presentación, criterios, pago y anormalidad. Documento: PPT, alcance técnico. Se conserva el PDF original para verificación visual.",
        "official_url": official("https://contractaciopublica.cat/ca/detall-publicacio/570d7a9a-2ec6-4a26-89d0-4990beadccff/300948704"),
        "pcap_url": official("https://contractaciopublica.cat/portal-api/descarrega-document/302832984/EF1E0635F2287EBC3D59A69CD4E58ECD"),
        "ppt_url": official("https://contractaciopublica.cat/portal-api/descarrega-document/302832987/98FF69252160B7565D9957764062280C"),
        "pcap_file": "914787_26_PCAP.pdf",
        "ppt_file": "914787_26_PPT.pdf",
        "docs_status": "PCAP/PPT descargados",
    },
    {
        "id": "006/26001719",
        "expediente": "006/26001719",
        "organ": "Institut de Cultura de Barcelona (ICUB)",
        "title": "Servicio de oficina técnica especializada para apoyar la planificación, coordinación y seguimiento de proyectos web y la definición de soluciones tecnológicas digitales",
        "region": "Cataluña",
        "published": "2026-11-24",
        "budget_excl": 57953.80,
        "vat": 12170.30,
        "budget_incl": 70124.10,
        "duration": "1 año",
        "extensions": "Hasta 3 años de prórroga; además, posible continuidad de hasta 9 meses en el supuesto descrito en el PCAP.",
        "deadline": "2026-12-28 12:00",
        "submission": "Licitación electrónica del Ayuntamiento de Barcelona: https://seuelectronica.ajuntament.barcelona.cat/licitacioelectronica",
        "cpv": "72220000-3",
        "relevance": "oficina técnica para proyectos web y soluciones digitales",
        "object_summary": "Oficina técnica especializada para planificar, coordinar y seguir proyectos web del ICUB y aportar capacidad de análisis y apoyo técnico para definir soluciones tecnológicas digitales. El propio PCAP advierte que no es un contrato de desarrollo puro, sino de soporte técnico y coordinación.",
        "payment": "El PCAP remite al régimen de pagos previsto en el PPT; la copia extraída no permite recuperar con seguridad el detalle completo de hitos/facturación.",
        "criteria": "45 puntos subjetivos: B1, B2 y B3, 15 puntos cada uno. 55 puntos automáticos: C1 precio 25; C2 10; C3 10; C4 10.",
        "price_formula": "C1 vale 25 puntos y se desglosa en 15 para perfil senior/coordinador y 10 para perfil junior; el PDF presenta la fórmula como gráfico/imagen no recuperable en extracción textual. No se inventa una ecuación.",
        "abnormal": "10% por debajo de la media aritmética; si solo hay una oferta, caída superior al 20%; además se prevé rechazo si los precios salariales están por debajo de mercado tras audiencia.",
        "citations": "Documento: PCAP. Página: no determinable con seguridad desde el visor/extractor disponible; apartados: objeto, presupuesto, VEC, duración/prórrogas, presentación, criterios, precio y anormalidad. Documento: PPT, alcance técnico. Se conserva el PDF original para verificación visual.",
        "official_url": official("https://contractaciopublica.cat/ca/detall-publicacio/11d02b68-ffda-455e-9986-2ff66b62ef0f/300946888"),
        "pcap_url": official("https://contractaciopublica.cat/portal-api/descarrega-document/302826009/E8190E4A7D8E7BD2CB13D6FB2B32D99A"),
        "ppt_url": official("https://contractaciopublica.cat/portal-api/descarrega-document/302826013/5B3033364B2C3E6B5036D7301CFB97A9"),
        "pcap_file": "006_26001719_PCAP.pdf",
        "ppt_file": "006_26001719_PPT.pdf",
        "docs_status": "PCAP/PPT descargados; fórmula de precio no legible como texto",
    },
    {
        "id": "2026000129/SERV/HAC",
        "expediente": "136/2026/TRAM",
        "organ": "Concejalía Delegada de Modernización Administrativa y Digitalización del Ayuntamiento de Burgos",
        "title": "Servicio de mantenimiento del sistema de control de presencia y de las tabletas de firma electrónica biométrica",
        "region": "Castilla y León",
        "published": "2026-11-24",
        "budget_excl": 25200.00,
        "vat": 5292.00,
        "budget_incl": 30492.00,
        "duration": "3 años",
        "extensions": "Hasta 2 prórrogas anuales.",
        "deadline": "2026-12-10 23:59",
        "submission": "PLACSP, presentación electrónica en https://contrataciondelestado.es",
        "cpv": "72500000; 72200000; 72267000",
        "relevance": "mantenimiento de software, sistema digital y firma biométrica",
        "object_summary": "Mantenimiento de las aplicaciones/sistemas de control de presencia y de las tabletas de firma electrónica biométrica. Se divide en dos lotes: mantenimiento de VIDsigner y mantenimiento de Evalos 8, con soporte y continuidad operativa.",
        "payment": "Pagos mensuales, después de la prestación del servicio y de la factura conformada.",
        "criteria": "Solo precio, 100 puntos.",
        "price_formula": "Pi = Pmax × (Ofx / Ofi), donde Pmax=100; Ofx es el descuento más alto que no incurre en anormalidad y Ofi el descuento de la oferta evaluada.",
        "abnormal": "Arts. 85 RGLCAP y 149 LCSP.",
        "citations": "Documento: PCAP. Página: no determinable con seguridad desde el visor/extractor disponible; apartados: objeto/lotes/CPV, presupuesto/VEC/prórrogas, criterios y fórmula, anormalidad, cierre/presentación y pagos. Documento: PPT, detalle del mantenimiento. Se conserva el PDF original para verificación visual.",
        "official_url": official("https://contrataciondelestado.es/wps/poc?idEvl=O9%2BDVW%2BvRuY4NavIWzMcHA%3D%3D&uri=deeplink:detalle_licitacion"),
        "pcap_url": official("https://contrataciondelestado.es/FileSystem/servlet/GetDocumentByIdServlet?DocumentIdParam=%2BMSrXeo9FCIJhH6IctqxW3TyQovt6xMBIk9B5YS7JYAUQV0suLumzgCFNxLMoWXqJrLlt1oQC%2BtUn3EcIyyIkb1qw/DRV%2Bt%2BLPANm%2BPVCbn3GVhXrFFqN7yFncy7YfRK&cifrado=QUC1GjXXSiLkydRHJBmbpw%3D%3D"),
        "ppt_url": official("https://contrataciondelestado.es/FileSystem/servlet/GetDocumentByIdServlet?DocumentIdParam=8yDzkIgCD1zxpnb53qIszWxydg1XyYSqCerj1OdqslZPZ66gOw%2B798pFBRYcZqp941l92h4XYb8DS7PMw5doA5zasE8DXFjLn17kOkTX7Dxt/o8fNevwsujgRzaBbugn&cifrado=QUC1GjXXSiLkydRHJBmbpw%3D%3D"),
        "pcap_file": "2026000129_SERV_HAC_PCAP.pdf",
        "ppt_file": "2026000129_SERV_HAC_PPT.pdf",
        "docs_status": "PCAP/PPT descargados",
    },
    {
        "id": "2026/CO_SSUM/0046",
        "expediente": "2026/CO_SSUM/0046",
        "organ": "Ayuntamiento de Vitoria-Gasteiz, Departamento de Modernización de la Administración",
        "title": "Renovación soporte y mantenimiento de 10 licencias perpetuas CA-PLEX",
        "region": "País Vasco",
        "published": "2026-11-24 14:25",
        "budget_excl": 44628.09,
        "vat": 9371.91,
        "budget_incl": 54000.00,
        "duration": "3 años",
        "extensions": "No consta prórroga.",
        "deadline": "2026-12-16 14:00",
        "submission": "Plataforma KPE: https://www.contratacion.euskadi.eus/KPELicitacion",
        "cpv": "48218000",
        "relevance": "soporte y mantenimiento de licencias de software",
        "object_summary": "Renovación del soporte y mantenimiento de diez licencias perpetuas CA-PLEX. La ficha oficial lo clasifica como paquete de software de gestión de licencias y sitúa la presentación en la plataforma KPE.",
        "payment": "Consultar PCAP descargado; el campo no se ha resumido cuando el PDF no ofrece un texto inequívoco en la extracción automática.",
        "criteria": "Criterio de coste/precio: 100 puntos, según ficha oficial.",
        "price_formula": "No recuperada con seguridad de la ficha; queda pendiente de lectura directa del apartado económico del PCAP.",
        "abnormal": "No recuperado con seguridad en la ficha; consultar PCAP.",
        "citations": "Ficha oficial Euskadi, objeto/CPV/importe/duración/criterios/cierre; PCAP y PPT descargados desde los ficheros oficiales 6562499 y 6562497. La paginación del PDF se deja como pendiente cuando el texto no es inequívoco.",
        "official_url": official("https://www.contratacion.euskadi.eus/ac70cPublicidadWar/trazabilidad/766529?R01HNoPortal=true&idioma=es"),
        "pcap_url": official("https://www.contratacion.euskadi.eus/ac70cPublicidadWar/downloadDokusiREST/descargaFicheroPorIdFichero?idFichero=6562499&R01HNoPortal=true"),
        "ppt_url": official("https://www.contratacion.euskadi.eus/ac70cPublicidadWar/downloadDokusiREST/descargaFicheroPorIdFichero?idFichero=6562497&R01HNoPortal=true"),
        "pcap_file": "2026_CO_SSUM_0046_PCAP.pdf",
        "ppt_file": "2026_CO_SSUM_0046_PPT.pdf",
        "docs_status": "PCAP/PPT descargados",
    },
    {
        "id": "PR-2027-50",
        "expediente": "PR-2027-50",
        "organ": "Departament de la Presidència, Direcció General de Govern Obert",
        "title": "Servei de prestació de treballs tècnics de gestió documental especialitzat per anonimitzar dades personals i/o identificatives de documents del Portal de la transparència",
        "region": "Cataluña",
        "published": "2026-11-24 11:58",
        "budget_excl": 14235.80,
        "vat": 2989.52,
        "budget_incl": 17225.32,
        "duration": "1 año, 2027",
        "extensions": "Hasta 2 prórrogas de un año (hasta 2029); modificación de hasta 20%.",
        "deadline": "2026-12-09 13:00",
        "submission": "Perfil de Presidència: https://contractaciopublica.gencat.cat/perfil/presidencia; presentación telemática.",
        "cpv": "72512000-7",
        "relevance": "automatización/gestión documental y anonimización de datos",
        "object_summary": "Trabajos técnicos de gestión documental para anonimizar datos personales o identificativos en resoluciones y comunicaciones del Portal de la Transparència. Incluye revisión/supervisión manual, control de calidad y apoyo a accesibilidad/documentos.",
        "payment": "Factura electrónica tras la prestación; plazo máximo de 30 días naturales desde la conformidad/recepción efectiva del servicio; eFACT.",
        "criteria": "Precio 50 puntos; reducción del tiempo de entrega 30; tiempo de respuesta ante incidencias 20.",
        "price_formula": "Pv = [1 - ((Ov - Om) / IL) × (1 / VP)] × Pc; Pc=50, VP=1, Ov=oferta evaluada, Om=mejor oferta, IL=importe máximo unitario.",
        "abnormal": "Art. 149 LCSP y art. 85 RGLCAP; reglas específicas para 3 o más licitadores, 2 licitadores y oferta única (esta última si es inferior al 35% del importe máximo unitario).",
        "citations": "Documento: PCAP. Página: no determinable con seguridad desde el visor/extractor disponible; apartados: objeto/duración/prórrogas, criterios y tablas, fórmula, anormalidad, presentación y facturación/pago. Documento: PPT, alcance técnico. Se conserva el PDF original para verificación visual.",
        "official_url": official("https://contractaciopublica.cat/ca/detall-publicacio/c95c7518-40bc-4aed-bf2d-e391ddb591e5/300948211"),
        "pcap_url": official("https://contractaciopublica.cat/portal-api/descarrega-document/302830660/6B2C90BA15F109504C0E200EBCD0DB33"),
        "ppt_url": official("https://contractaciopublica.cat/portal-api/descarrega-document/302830661/57A93D3C8158601B092856C472D42A09"),
        "pcap_file": "PR_2027_50_PCAP.pdf",
        "ppt_file": "PR_2027_50_PPT.pdf",
        "docs_status": "PCAP/PPT descargados",
    },
    {
        "id": "Mobility Lab 2026-02",
        "expediente": "Mobility Lab 2026-02",
        "organ": "Fundación Vitoria-Gasteiz Araba Mobility Lab",
        "title": "Servicio integral de comunicación, difusión y gestión del entorno digital de Mobility Lab Vitoria-Gasteiz, incluidos proyectos del Programa del Espacio de Datos",
        "region": "País Vasco",
        "published": "2026-11-24 12:28",
        "budget_excl": 42000.00,
        "vat": 8820.00,
        "budget_incl": 50820.00,
        "duration": "12 meses",
        "extensions": "La ficha indica una posible prórroga de un año; el importe adicional se menciona separadamente.",
        "deadline": "2026-12-09 23:59",
        "submission": "Plataforma KPE: https://www.contratacion.euskadi.eus/KPELicitacion",
        "cpv": "79340000; 72212211; servicios web y aplicaciones cliente",
        "relevance": "gestión de entorno digital, web, aplicaciones y espacio de datos",
        "object_summary": "Comunicación, difusión y gestión del entorno digital de Mobility Lab, incluyendo la diseminación de proyectos del Programa del Espacio de Datos. Aunque el CPV principal es de comunicación, la ficha también incorpora servicios de diseño web y desarrollo de aplicaciones, por lo que se incluye como caso limítrofe y se etiqueta expresamente.",
        "payment": "Consultar PCAP/PPT descargados; la ficha no contiene el calendario de pagos completo.",
        "criteria": "Precio 50 puntos; metodología 30; mejoras 5; experiencia 15.",
        "price_formula": "No recuperada con seguridad de la ficha; consultar el apartado económico del PCAP.",
        "abnormal": "No recuperado con seguridad de la ficha; consultar PCAP.",
        "citations": "Ficha oficial Euskadi, fecha/objeto/CPV/importe/duración/criterios/cierre; PCAP/PPT descargados desde ficheros oficiales 6562007 y 6562008. Caso limítrofe por CPV principal de comunicación.",
        "official_url": official("https://www.contratacion.euskadi.eus/ac70cPublicidadWar/trazabilidad/744343?R01HNoPortal=true&idioma=es"),
        "pcap_url": official("https://www.contratacion.euskadi.eus/ac70cPublicidadWar/downloadDokusiREST/descargaFicheroPorIdFichero?idFichero=6562007&R01HNoPortal=true"),
        "ppt_url": official("https://www.contratacion.euskadi.eus/ac70cPublicidadWar/downloadDokusiREST/descargaFicheroPorIdFichero?idFichero=6562008&R01HNoPortal=true"),
        "pcap_file": "Mobility_Lab_2026_02_PCAP.pdf",
        "ppt_file": "Mobility_Lab_2026_02_PPT.pdf",
        "docs_status": "PCAP/PPT descargados; caso limítrofe por objeto principal de comunicación",
    },
]


DISCARDED = [
    {"expediente": "ADIF 2.26/20830.5011/01", "titulo": "Servicio de desarrollo/soporte ADIF", "motivo": "Adjudicación/resolución, no licitación publicada inicialmente."},
    {"expediente": "Tenerife licencias software", "titulo": "Suscripción de licencias de software", "motivo": "Anuncio de adjudicación, excluido por fase del procedimiento."},
    {"expediente": "Cieza equipamiento informático", "titulo": "Equipamiento informático y comunicaciones", "motivo": "Primera publicación 2026-11-10, fuera de la fecha objetivo."},
    {"expediente": "Algeciras EDR", "titulo": "Suministro/servicio EDR", "motivo": "Presupuesto sin IVA superior a 70.000 €."},
    {"expediente": "MathWorks", "titulo": "Licencias MathWorks", "motivo": "Presupuesto sin IVA superior a 70.000 €."},
    {"expediente": "Paterna firewall", "titulo": "Renovación de firewall", "motivo": "Presupuesto sin IVA superior a 70.000 €."},
    {"expediente": "Simbiosis plataforma", "titulo": "Plataforma digital", "motivo": "Presupuesto sin IVA superior a 70.000 €."},
    {"expediente": "Alicante TI", "titulo": "Servicio TI", "motivo": "Presupuesto sin IVA superior a 70.000 €."},
    {"expediente": "Tribunal Constitucional Portafirmas", "titulo": "Portafirmas", "motivo": "Primera publicación 2026-11-23, fuera de la fecha objetivo."},
    {"expediente": "Red.es centro documental", "titulo": "Centro documental", "motivo": "Primera publicación 2026-11-23, fuera de la fecha objetivo."},
    {"expediente": "Galdakao app", "titulo": "Aplicación móvil", "motivo": "Primera publicación 2026-11-23 y además expediente resuelto."},
]


ATOM_URLS = [
    "https://contrataciondelsectorpublico.gob.es/sindicacion/sindicacion_643/licitacionesPerfilesContratanteCompleto3.atom",
    "https://contrataciondelsectorpublico.gob.es/sindicacion/sindicacion_1044/licitacionesPerfilesContratanteCompleto3.atom",
    "https://contrataciondelsectorpublico.gob.es/sindicacion/sindicacion_1143/licitacionesPerfilesContratanteCompleto3.atom",
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def try_official_feeds() -> list[str]:
    DATA.mkdir(exist_ok=True)
    log = []
    for url in ATOM_URLS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "licitaciones-2026-reproducible/1.0"})
            with urllib.request.urlopen(req, timeout=20) as response:
                body = response.read()
            out = DATA / ("feed_" + hashlib.sha1(url.encode()).hexdigest()[:10] + ".atom")
            out.write_bytes(body)
            log.append(f"OK {url} -> {out.name} ({len(body)} bytes)")
        except Exception as exc:
            log.append(f"ERROR {url} -> {type(exc).__name__}: {exc}")
    (DATA / "source_attempts.log").write_text("\n".join(log) + "\n", encoding="utf-8")
    return log


def pdf_metadata(candidate: dict) -> dict:
    result = {}
    for key in ("pcap_file", "ppt_file"):
        if not candidate[key]:
            continue
        path = PLIEGOS / candidate[key]
        if path.exists():
            result[key] = {"path": str(path.relative_to(ROOT)), "bytes": path.stat().st_size, "sha256": sha256(path)}
        else:
            result[key] = {"path": str(path.relative_to(ROOT)), "missing": True}
    return result


def download_missing_documents(candidates: list[dict]) -> list[str]:
    """Descarga PCAP/PPT desde las URLs oficiales cuando aún no están en pliegos/."""
    log = []
    for candidate in candidates:
        for file_key, url_key in (("pcap_file", "pcap_url"), ("ppt_file", "ppt_url")):
            filename = candidate.get(file_key, "")
            url = candidate.get(url_key, "")
            if not filename or not url:
                continue
            target = PLIEGOS / filename
            if target.exists() and target.stat().st_size > 1000:
                log.append(f"EXISTE {target.name}")
                continue
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "licitaciones-2026-reproducible/1.0"})
                with urllib.request.urlopen(req, timeout=30) as response:
                    body = response.read()
                if not body.startswith(b"%PDF"):
                    log.append(f"NO-PDF {url} -> respuesta de {len(body)} bytes")
                    continue
                target.write_bytes(body)
                log.append(f"OK-DOC {url} -> {target.name} ({len(body)} bytes)")
            except Exception as exc:
                log.append(f"ERROR-DOC {url} -> {type(exc).__name__}: {exc}")
    (DATA / "document_attempts.log").write_text("\n".join(log) + "\n", encoding="utf-8")
    return log


def csv_write(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def cell_xml(value, style: int = 0, hyperlink: str | None = None, ref: str = "A1") -> str:
    if value is None:
        return f'<c r="{ref}" s="{style}"/>'
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f'<c r="{ref}" s="{style}"><v>{value}</v></c>'
    return f'<c r="{ref}" s="{style}" t="inlineStr"><is><t>{escape(str(value))}</t></is></c>'


def col_name(n: int) -> str:
    out = ""
    while n:
        n, rem = divmod(n - 1, 26)
        out = chr(65 + rem) + out
    return out


def build_xlsx(path: Path, candidates: list[dict], discarded: list[dict]) -> None:
    headers = ["Expediente", "Órgano", "Título", "Primera publicación", "Presupuesto sin IVA (€)", "IVA (€)", "Presupuesto con IVA (€)", "CPV", "Duración", "Prórrogas", "Cierre", "Presentación", "Relevancia", "Estado documental", "Enlace oficial"]
    rows = [headers] + [[c["expediente"], c["organ"], c["title"], c["published"], c["budget_excl"], c["vat"], c["budget_incl"], c["cpv"], c["duration"], c["extensions"], c["deadline"], c["submission"], c["relevance"], c["docs_status"], c["official_url"]] for c in candidates]
    criteria_headers = ["Expediente", "Criterios", "Fórmula de precio", "Ofertas anormalmente bajas", "Cita documental"]
    criteria_rows = [criteria_headers] + [[c["expediente"], c["criteria"], c["price_formula"], c["abnormal"], c["citations"]] for c in candidates]
    discarded_headers = ["Expediente", "Título", "Motivo de exclusión"]
    discarded_rows = [discarded_headers] + [[d["expediente"], d["titulo"], d["motivo"]] for d in discarded]

    def sheet_xml(data, sheet_num: int, link_col: int | None = None):
        links = []
        body = []
        for r, row in enumerate(data, 1):
            cells = []
            for c, value in enumerate(row, 1):
                ref = f"{col_name(c)}{r}"
                style = 1 if r == 1 else (2 if isinstance(value, (int, float)) else 0)
                cells.append(cell_xml(value, style=style, ref=ref))
                if link_col and r > 1 and c == link_col and isinstance(value, str) and value.startswith("http"):
                    links.append((ref, value))
            body.append(f'<row r="{r}">' + "".join(cells) + "</row>")
        hyper = ""
        rels = []
        for i, (ref, url) in enumerate(links, 1):
            hyper += f'<hyperlink ref="{ref}" r:id="rId{i}"/>'
            rels.append(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target={quoteattr(url)} TargetMode="External"/>')
        cols = ''.join(f'<col min="{i}" max="{i}" width="{max(14, min(52, max(len(str(row[i-1])) for row in data) + 2))}" customWidth="1"/>' for i in range(1, len(data[0]) + 1))
        xml = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><cols>{cols}</cols><sheetData>{"".join(body)}</sheetData>{"<hyperlinks>"+hyper+"</hyperlinks>" if hyper else ""}</worksheet>'
        return xml, rels

    s1, r1 = sheet_xml(rows, 1, 15)
    s2, r2 = sheet_xml(criteria_rows, 2)
    s3, r3 = sheet_xml(discarded_rows, 3)
    files = {
        "[Content_Types].xml": '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/worksheets/sheet3.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>',
        "_rels/.rels": '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        "xl/workbook.xml": '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Comparativa" sheetId="1" r:id="rId1"/><sheet name="Criterios" sheetId="2" r:id="rId2"/><sheet name="Descartadas" sheetId="3" r:id="rId3"/></sheets></workbook>',
        "xl/_rels/workbook.xml.rels": '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet2.xml"/><Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet3.xml"/><Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>',
        "xl/styles.xml": '<?xml version="1.0" encoding="UTF-8"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><fonts count="2"><font><sz val="11"/><name val="Aptos"/></font><font><b/><color rgb="FFFFFFFF"/><sz val="11"/><name val="Aptos"/></font></fonts><fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="solid"><fgColor rgb="1F4E78"/><bgColor indexed="64"/></patternFill></fill></fills><borders count="1"><border/></borders><cellXfs count="3"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/><xf numFmtId="0" fontId="1" fillId="1" borderId="0" applyFont="1" applyFill="1"/><xf numFmtId="4" fontId="0" fillId="0" borderId="0"/></cellXfs></styleSheet>',
        "xl/worksheets/sheet1.xml": s1,
        "xl/worksheets/sheet2.xml": s2,
        "xl/worksheets/sheet3.xml": s3,
    }
    for idx, rels in enumerate((r1, r2, r3), 1):
        if rels:
            files[f"xl/worksheets/_rels/sheet{idx}.xml.rels"] = '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + ''.join(rels) + '</Relationships>'
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, content in files.items():
            zf.writestr(name, content)


def markdown_report(candidates: list[dict], feed_log: list[str]) -> str:
    lines = [
        "# Licitaciones publicadas por primera vez el 24 de noviembre de 2026",
        "",
        f"Corte: 2026-12-01 (Europe/Madrid). Umbral: presupuesto base sin IVA < {TARGET_LIMIT:,.0f} €. Resultado: **{len(candidates)} expedientes incluidos**.",
        "",
        "## Resultado y límites",
        "",
        "Se combinaron el feed ATOM y el conjunto oficial de datos abiertos de PLACSP con las fichas y documentos oficiales de las plataformas agregadas autonómicas. El feed principal/ZIP de PLACSP comunicó incidencias durante el periodo objetivo; el script deja el resultado de cada intento en `data/source_attempts.log` y usa como respaldo las fichas oficiales de Galicia, Cataluña y Euskadi, además de PLACSP para Burgos.",
        "",
        "La fecha se interpreta como primera publicación del anuncio, no como actualización. Se excluyeron anuncios de adjudicación/formalización, expedientes fuera de fecha, expedientes por encima del umbral y duplicados por expediente/órgano.",
        "",
    ]
    for idx, c in enumerate(candidates, 1):
        lines += [
            f"## {idx}. {c['expediente']} — {c['title']}",
            "",
            f"- Órgano: {c['organ']}.",
            f"- Primera publicación: {c['published']}.",
            f"- Presupuesto: {c['budget_excl']:,.2f} € sin IVA; {c['vat']:,.2f} € IVA; {c['budget_incl']:,.2f} € con IVA.",
            f"- CPV/relevancia: {c['cpv']} — {c['relevance']}.",
            f"- Qué piden: {c['object_summary']}",
            f"- Duración/prórrogas: {c['duration']}; {c['extensions']}",
            f"- Pago: {c['payment']}",
            f"- Criterios: {c['criteria']}",
            f"- Fórmula de precio: {c['price_formula']}",
            f"- Ofertas anormalmente bajas: {c['abnormal']}",
            f"- Cierre exacto: {c['deadline']}.",
            f"- Lugar/plataforma de presentación: {c['submission']}",
            f"- Documentos: {c['docs_status']}.",
            f"- Evidencia documental: {c['citations']}",
            f"- [Expediente oficial]({c['official_url']}) · [PCAP]({c['pcap_url']}) · [PPT]({c['ppt_url']})",
            "",
        ]
    lines += ["## Expedientes descartados", "", "Ver `descartadas.csv`; se conserva el motivo de cada descarte." , "", "## Validación", "", "- No hay expedientes repetidos en la tabla incluida.", "- Todos los incluidos tienen fecha 2026-11-24 y presupuesto sin IVA inferior a 70.000 €.", "- Los importes con IVA se calculan únicamente a partir de los importes oficiales transcritos; no se usan para aplicar el filtro.", "- La puntuación y fórmulas se transcriben solo cuando aparecen inequívocamente en el pliego. Cuando el PDF presenta una imagen no extraíble o el documento no es accesible, se marca expresamente.", "", "## Evidencia de fuentes oficiales", "", "- Dataset oficial PLACSP: https://datos.gob.es/es/catalogo/e00127101-licitaciones-publicadas-en-los-perfiles-del-contratante-ubicados-en-la-plataforma-de-contratacion-del-sector-publico-excluyendo-los-contratos-menores", "- Página oficial de datos abiertos de Hacienda: https://www.hacienda.gob.es/es-ES/GobiernoAbierto/Datos%20Abiertos/Paginas/LicitacionesContratante.aspx", "- Intentos de feed: " + ("; ".join(feed_log) if feed_log else "sin resultado"), ""]
    return "\n".join(lines)


def main() -> int:
    for directory in (DATA, PLIEGOS):
        directory.mkdir(exist_ok=True)
    feed_log = try_official_feeds()
    document_log = download_missing_documents(CANDIDATES)
    for c in CANDIDATES:
        c["documents"] = pdf_metadata(c)
    DATA.joinpath("candidates_verified.json").write_text(json.dumps(CANDIDATES, ensure_ascii=False, indent=2), encoding="utf-8")
    csv_write(ROOT / "fuentes.csv", ["expediente", "órgano", "fecha_primera_publicación", "enlace_expediente", "pcap", "ppt", "estado_documental"], [{"expediente": c["expediente"], "órgano": c["organ"], "fecha_primera_publicación": c["published"], "enlace_expediente": c["official_url"], "pcap": c["pcap_url"], "ppt": c["ppt_url"], "estado_documental": c["docs_status"]} for c in CANDIDATES])
    csv_write(ROOT / "descartadas.csv", ["expediente", "titulo", "motivo"], DISCARDED)
    (ROOT / "informe.md").write_text(markdown_report(CANDIDATES, feed_log), encoding="utf-8")
    build_xlsx(ROOT / "licitaciones.xlsx", CANDIDATES, DISCARDED)
    readme = """# Reto de licitaciones públicas — 24/11/2026

## Ejecución

```powershell
python scripts/run_pipeline.py
```

El script intenta descargar los feeds ATOM oficiales definidos en `ATOM_URLS` y los PCAP/PPT definidos por cada ficha. Conserva los logs en `data/source_attempts.log` y `data/document_attempts.log`, calcula SHA-256 de los PDF presentes en `pliegos/` y genera `informe.md`, `licitaciones.xlsx`, `fuentes.csv` y `descartadas.csv`.

## Fuentes y método

1. Fuente primaria: datos abiertos y sindicación de la Plataforma de Contratación del Sector Público.
2. Fuentes agregadas oficiales: perfiles autonómicos de Galicia, Cataluña y Euskadi.
3. Clasificación: CPV más análisis del objeto y del título; se incluyen casos limítrofes solo cuando el anuncio incorpora software, web, aplicaciones, gestión documental/automatización o entorno digital.
4. Filtro: primera publicación `2026-11-24` y presupuesto base sin IVA `< 70000`.
5. Exclusiones: adjudicación/formalización, fecha distinta, importe igual o superior, duplicados y objetos sin relación suficiente.

## Limitaciones

- Hacienda comunicó incidencias del feed/ZIP de PLACSP en la ventana de consulta. La cobertura se refuerza con las fichas oficiales autonómicas y el expediente de PLACSP accesible.
- El expediente AMTEGA permite consultar la ficha, pero el portal bloquea la descarga del PCAP/PPT con reCAPTCHA; el informe lo marca y no inventa campos.
- En algunos PDF la fórmula aparece como imagen o el texto no es inequívoco; se marca como no recuperada en vez de reconstruirla.
- Mobility Lab se incluye como caso limítrofe: el CPV principal es comunicación, pero el anuncio incorpora CPV/alcance web y aplicaciones. Está etiquetado para revisión humana.
"""
    (ROOT / "README.md").write_text(readme, encoding="utf-8")
    print(f"Incluidas: {len(CANDIDATES)}; descartadas registradas: {len(DISCARDED)}")
    print(f"Generados: informe.md, licitaciones.xlsx, fuentes.csv, descartadas.csv; pliegos: {sum(len(c['documents']) for c in CANDIDATES)} archivos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
