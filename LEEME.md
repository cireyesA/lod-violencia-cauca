# Práctica LOD (5 estrellas): violencia armada en el Cauca

Datos de origen: https://doi.org/10.5281/zenodo.24040936 (CC BY 4.0)

## Cómo generar el paquete

1. Copie en esta carpeta, desde Zenodo, `etiquetadas.csv` y `diccionario_datos.csv`.
   Si también copia `README.md`, `guia_etiquetado.pdf` y los demás CSV, quedan incluidos en la fase 1.
2. Instale las librerías:
   `pip install pandas rdflib owlrl requests`
3. Busque los enlaces en Wikidata (necesita internet):
   `python obtener_enlaces_wikidata.py`
   Revise `enlaces_wikidata.csv`: lo que quede vacío se puede completar a mano
   (URI de Wikidata, de DBpedia, población y fecha).
4. Genere las cinco fases:
   `python generate_lod_package.py`

Antes de publicar, cambie `BASE` al inicio de `generate_lod_package.py` por la
dirección real donde quedarán los datos (por ejemplo, GitHub Pages).

## Qué contiene cada carpeta

| Fase | Carpeta | Contenido |
|---|---|---|
| ★ | `1_dataset_original` | Archivos de Zenodo y `ENLACE.md` con el DOI |
| ★★ | `2_structured` | CSV, JSON, diccionario de datos y metadatos CSVW del W3C (`etiquetadas.csv-metadata.json`) |
| ★★★ | `3_rdf` | `violencia_cauca.ttl`: noticias, hechos, municipios, medios y modalidades con URI propia |
| ★★★★ | `4_linked` | `violencia_cauca_linked.ttl`: enlaces `owl:sameAs` a Wikidata y DBpedia, y `enlaces_wikidata.csv` |
| ★★★★★ | `5_semantic` | Grafo enriquecido, tripletas inferidas, grafo completo, `consultas.rq` y resultados de las consultas |

## Modelo

- Noticia: `schema:NewsArticle` (url, fecha, medio, relevancia). No incluye el texto de las noticias.
- Hecho: `ex:HechoViolenciaArmada` (subclase de `schema:Event`), uno por noticia relevante, con
  modalidad, municipio (`ex:ocurrioEn`) y mes del hecho (`xsd:gYearMonth`).
- Municipio: `ex:Municipio` (subclase de `schema:AdministrativeArea`), URI con el código DIVIPOLA,
  dentro del Cauca, que está dentro de Colombia (`ex:dentroDe`).
- Medio: `schema:NewsMediaOrganization`.
- Modalidades: vocabulario SKOS con las 12 categorías de la guía y dos grupos (`skos:broader`).
- Dataset: DCAT con los 15 elementos de Dublin Core de la tabla del README de Zenodo
  (título, autor con ORCID, temas, descripción, editor, fecha, tipo, formatos, DOI, fuentes,
  idioma, relación con el marco del CNMH, cobertura espacial y temporal, derechos).

## Enriquecimiento (fase 5)

- Población de cada municipio desde Wikidata (P1082) y tasa de hechos por 100.000 habitantes.
- Nivel Bajo / Medio / Alto según los terciles de la tasa.
- Agrupación de modalidades con SKOS.
- Inferencia OWL RL: `ex:dentroDe` es transitiva y `ex:ocurrioEn ∘ ex:dentroDe` implica
  `ex:ocurrioEnRegion`, de modo que cada hecho queda ubicado también en el Cauca y en Colombia
  sin escribirlo en los datos; además, cada hecho pasa a ser `schema:Event`.

La tasa se calcula sobre la muestra etiquetada (168 hechos), no sobre todos los hechos
ocurridos, por lo que mide el registro en la prensa y no la violencia real.

## Endpoint SPARQL con Apache Jena Fuseki

1. Descargue Fuseki (https://jena.apache.org/download/), descomprímalo y ejecute
   `fuseki-server` (Windows: `fuseki-server.bat`).
2. Abra http://localhost:3030, cree un dataset (`violencia_cauca`) y cargue
   `5_semantic/violencia_cauca_completo.ttl`.
3. Pegue las consultas de `consultas.rq`. La consulta `q7_federada_wikidata` usa `SERVICE`
   y solo funciona desde Fuseki o GraphDB con internet.
