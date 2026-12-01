# Reto de licitaciones públicas — 24/11/2026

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
