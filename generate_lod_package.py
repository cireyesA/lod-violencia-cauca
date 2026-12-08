"""
generate_lod_package.py
Práctica LOD (modelo de 5 estrellas) con el dataset
"Noticias sobre violencia armada en el Cauca, Colombia (2016-2026)"
Zenodo: https://doi.org/10.5281/zenodo.24040936  (CC BY 4.0)

★      Dataset original publicado en Zenodo
★★     Datos estructurados: CSV + JSON + diccionario + metadatos CSVW
★★★    RDF con URIs propias (schema.org, SKOS, Dublin Core, XSD)
★★★★   RDF enlazado con Wikidata y DBpedia (owl:sameAs)
★★★★★  RDF enriquecido: población, tasa por 100.000 hab., agrupación de
       modalidades e inferencias OWL RL; consultas SPARQL de ejemplo

Archivos de entrada (en la misma carpeta):
    etiquetadas.csv, diccionario_datos.csv       (obligatorios, de Zenodo)
    enlaces_wikidata.csv                          (de obtener_enlaces_wikidata.py)
Uso:
    pip install pandas rdflib owlrl requests
    python obtener_enlaces_wikidata.py
    python generate_lod_package.py
"""
import json
import os
import shutil
import unicodedata
import zipfile

import owlrl
import pandas as pd
from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.collection import Collection
from rdflib.namespace import DCAT, DCTERMS, OWL, RDF, RDFS, SKOS, XSD

# ---------------------------------------------------------------------------
# Configuración: cambie BASE por la dirección donde publicará los datos
# (por ejemplo, https://<usuario>.github.io/lod-violencia-cauca/)
# ---------------------------------------------------------------------------
BASE = "https://cireyesa.github.io/lod-violencia-cauca/"
DOI = "https://doi.org/10.5281/zenodo.24040936"
ORCID = "https://orcid.org/0009-0008-9841-6747"
PAQUETE = "LOD_Practice_Package"

ID = Namespace(BASE + "id/")        # recursos (noticias, hechos, municipios...)
EX = Namespace(BASE + "vocab#")     # vocabulario propio
SCHEMA = Namespace("http://schema.org/")
WD = Namespace("http://www.wikidata.org/entity/")
WDT = Namespace("http://www.wikidata.org/prop/direct/")

MEDIOS = {  # valor en el CSV -> (nombre completo, sitio web)
    "El Tiempo": ("El Tiempo", "https://www.eltiempo.com"),
    "Proclama": ("Proclama del Pacífico", "https://proclamadelpacifico.com"),
    "La Campana": ("La Campana", "https://www.periodicolacampana.com"),
}

# 12 categorías de la guía de etiquetado (11 modalidades del CNMH + una propia).
# Agrupación (decisión de modelado, para la fase 5): acciones armadas frente a
# violencia dirigida contra personas.
MODALIDADES = {
    "Acciones bélicas": "acciones-armadas",
    "Ataque a poblado": "acciones-armadas",
    "Atentado terrorista": "acciones-armadas",
    "Daño a bienes civiles": "acciones-armadas",
    "Minas antipersonal, MUSE o AEI": "acciones-armadas",
    "Asesinato selectivo": "violencia-contra-personas",
    "Masacre": "violencia-contra-personas",
    "Desaparición forzada": "violencia-contra-personas",
    "Secuestro": "violencia-contra-personas",
    "Reclutamiento o utilización de NNA": "violencia-contra-personas",
    "Violencia sexual": "violencia-contra-personas",
    "Otro hecho del conflicto": None,
}
# Definiciones tomadas de guia_etiquetado.pdf (sección 3), con la página del
# Marco conceptual del OMC-CNMH (2020) donde está el texto completo
CNMH = "https://micrositios.centrodememoriahistorica.gov.co/observatorio/wp-content/uploads/2020/11/Anexo-N-01-Marco-conceptual-OMC-09112020docx.pdf"
DEFINICIONES = {
    "Acciones bélicas": ("Aquellos actos que se llevan a cabo bajo el quehacer legítimo de la guerra, que responden a un objetivo militar definido y en los que se ven involucradas al menos dos partes: la Fuerza Pública frente a grupos armados organizados, o los grupos armados organizados entre sí.", "2-4"),
    "Ataque a poblado": ("Incursión por parte de un grupo armado que implica la ocupación transitoria de un territorio y una acción militar continuada para arrasar un objetivo militar dentro de un casco urbano o centro poblado, acompañada de ataques o afectaciones a la población civil.", "5"),
    "Asesinato selectivo": ("Homicidio intencional de tres (3) o menos personas en estado de indefensión, en iguales circunstancias de modo, tiempo y lugar, cometido por actores del conflicto o con su participación.", "3, 5"),
    "Masacre": ("El homicidio intencional de cuatro (4) o más personas en estado de indefensión, en iguales circunstancias de modo, tiempo y lugar, con exposición pública de la violencia y una relación asimétrica entre el actor armado y la población civil.", "7"),
    "Atentado terrorista": ("Todo ataque perpetrado mediante el uso de explosivos, los cuales ocurren en zonas densamente pobladas, independientemente de si el objetivo de la acción es civil o militar.", "5, 20"),
    "Minas antipersonal, MUSE o AEI": ("Acción en la que un grupo armado instala manualmente o abandona, sobre o cerca de la superficie, un artefacto que detona o explota. Comprende minas antipersonal (MAP), municiones sin explotar (MUSE) y artefactos explosivos improvisados (AEI) de fabricación artesanal.", "5-6"),
    "Violencia sexual": ("Actos de naturaleza sexual perpetrados por uno o varios de los actores del conflicto armado sobre personas puestas en estado de indefensión y cuya voluntad es sometida por la fuerza, la coerción o el engaño.", "11-13"),
    "Secuestro": ("Arrebato, substracción, retención u ocultamiento de una persona, en contra de su voluntad, mediante intimidación, violencia o engaño.", "9-10, 16"),
    "Desaparición forzada": ("Sometimiento de una persona a privación de su libertad, contra su voluntad, por agentes del Estado o grupos armados, o con su autorización, apoyo o aquiescencia, seguida de su ocultamiento o de la negativa a reconocer la privación de la libertad o a dar información sobre su paradero.", "7-8, 23"),
    "Reclutamiento o utilización de NNA": ("Hecho en el cual, con ocasión y en desarrollo del conflicto armado, se recluta o utiliza a niños, niñas y adolescentes (personas menores de 18 años), o se les obliga a participar directa o indirectamente en hostilidades o acciones armadas.", "8-9"),
    "Daño a bienes civiles": ("Daños, totales y parciales, causados a bienes materiales que no son objetivos militares y que no deben ser atacados por los actores del conflicto.", "13-15"),
    "Otro hecho del conflicto": ("Categoría propia del proyecto, que no corresponde a una modalidad del OMC. Agrupa las amenazas, los desplazamientos y los confinamientos ligados al conflicto, que el OMC registra como hechos conexos, así como los ataques armados contra civiles sin víctimas fatales que no encajan en las demás modalidades.", None),
}
assert set(DEFINICIONES) == set(MODALIDADES)
GRUPOS = {
    "acciones-armadas": "Acciones armadas",
    "violencia-contra-personas": "Violencia dirigida contra personas",
}


def slug(texto):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return "-".join("".join(c if c.isalnum() else " " for c in t).split())


def carpeta(n):
    ruta = os.path.join(PAQUETE, n)
    os.makedirs(ruta, exist_ok=True)
    return ruta


def guardar(g, ruta):
    g.serialize(ruta, format="turtle")
    print(f"  {ruta}  ({len(g)} tripletas)")


def nuevo_grafo():
    g = Graph()
    for p, ns in [("id", ID), ("ex", EX), ("schema", SCHEMA), ("skos", SKOS),
                  ("dcterms", DCTERMS), ("dcat", DCAT), ("owl", OWL), ("xsd", XSD),
                  ("wd", WD), ("wdt", WDT)]:
        g.bind(p, ns, override=True, replace=True)
    g.bind("dbpedia", Namespace("http://dbpedia.org/resource/"))
    g.bind("dbpedia-es", Namespace("http://es.dbpedia.org/resource/"))
    return g


if os.path.exists(PAQUETE):
    shutil.rmtree(PAQUETE)
df = pd.read_csv("etiquetadas.csv", dtype=str)
dic = pd.read_csv("diccionario_datos.csv", dtype=str)
desconocidas = set(df["modalidad"].dropna()) - set(MODALIDADES)
assert not desconocidas, f"Modalidades no previstas: {desconocidas}"

# ===========================================================================
# ★ Fase 1: dataset original en la web
# ===========================================================================
print("★ Fase 1")
r1 = carpeta("1_dataset_original")
for f in ["etiquetadas.csv", "diccionario_datos.csv", "candidatas.csv", "reetiquetado.csv",
          "revision_descartadas.csv", "README.md", "guia_etiquetado.pdf"]:
    if os.path.exists(f):
        shutil.copy(f, r1)
with open(os.path.join(r1, "ENLACE.md"), "w", encoding="utf-8") as f:
    f.write("# Dataset original (★)\n\n"
            "Noticias sobre violencia armada en el Cauca, Colombia (2016-2026): "
            "corpus de candidatas y etiquetas manuales.\n\n"
            f"- Repositorio: Zenodo\n- DOI: {DOI}\n- Licencia: CC BY 4.0\n"
            "- Autor: Carlos Iván Reyes Arredondo\n\n"
            "La descripción completa, la licencia y los metadatos Dublin Core "
            "están en README.md.\n")
print(f"  {r1}/ (copia de los archivos de Zenodo + ENLACE.md)")

# ===========================================================================
# ★★ Fase 2: datos estructurados
# ===========================================================================
print("★★ Fase 2")
r2 = carpeta("2_structured")
df.to_csv(os.path.join(r2, "etiquetadas.csv"), index=False)
shutil.copy("diccionario_datos.csv", r2)
# JSON con tipos reales (enteros como números, vacíos como null)
registros = []
for _, row in df.iterrows():
    reg = {k: (None if pd.isna(v) else v) for k, v in row.items()}
    reg["relevante"] = int(reg["relevante"])
    registros.append(reg)
with open(os.path.join(r2, "etiquetadas.json"), "w", encoding="utf-8") as f:
    json.dump(registros, f, ensure_ascii=False, indent=2)
# Metadatos CSVW (W3C): el esquema del CSV en formato legible por máquina
tipos_csvw = {"texto": "string", "entero": "integer", "fecha": "date"}
cols = dic[dic["archivo"] == "etiquetadas.csv"]
csvw = {
    "@context": "http://www.w3.org/ns/csvw",
    "url": "etiquetadas.csv",
    "dc:title": "Noticias etiquetadas sobre violencia armada en el Cauca",
    "dc:license": "https://creativecommons.org/licenses/by/4.0/",
    "dc:source": DOI,
    "tableSchema": {
        "columns": [{"name": c.columna, "titles": c.columna,
                     "datatype": tipos_csvw.get(c.tipo, "string"),
                     "dc:description": c.descripcion} for c in cols.itertuples()],
        "primaryKey": "id_etiquetada",
    },
}
with open(os.path.join(r2, "etiquetadas.csv-metadata.json"), "w", encoding="utf-8") as f:
    json.dump(csvw, f, ensure_ascii=False, indent=2)
print(f"  {r2}/etiquetadas.csv, etiquetadas.json, diccionario_datos.csv, etiquetadas.csv-metadata.json")

# ===========================================================================
# ★★★ Fase 3: RDF con URIs propias
# ===========================================================================
print("★★★ Fase 3")
g = nuevo_grafo()

# --- Vocabulario propio, documentado con el diccionario de datos ---
desc = {c.columna: c.descripcion for c in cols.itertuples()}
g.add((EX.HechoViolenciaArmada, RDF.type, OWL.Class))
g.add((EX.HechoViolenciaArmada, RDFS.subClassOf, SCHEMA.Event))
g.add((EX.HechoViolenciaArmada, RDFS.label, Literal("Hecho de violencia armada", lang="es")))
g.add((EX.HechoViolenciaArmada, RDFS.comment, Literal(
    "Hecho de violencia armada ocurrido en el Cauca y reportado por una noticia "
    "etiquetada como relevante.", lang="es")))
g.add((EX.Municipio, RDF.type, OWL.Class))
g.add((EX.Municipio, RDFS.subClassOf, SCHEMA.AdministrativeArea))
propiedades = [  # (propiedad, tipo OWL, rango, columna del diccionario)
    (EX.idCandidata, OWL.DatatypeProperty, XSD.string, "id_candidata"),
    (EX.relevante, OWL.DatatypeProperty, XSD.boolean, "relevante"),
    (EX.mesCorrecto, OWL.DatatypeProperty, XSD.boolean, "mes_correcto"),
    (EX.mesHecho, OWL.DatatypeProperty, XSD.gYearMonth, "mes_hecho"),
    (EX.codDivipola, OWL.DatatypeProperty, XSD.string, "cod_divipola"),
    (EX.modalidad, OWL.ObjectProperty, SKOS.Concept, "modalidad"),
    (EX.reportaHecho, OWL.ObjectProperty, EX.HechoViolenciaArmada, None),
    (EX.ocurrioEn, OWL.ObjectProperty, SCHEMA.Place, "municipio"),
    (EX.dentroDe, OWL.ObjectProperty, SCHEMA.Place, None),
]
for p, tipo, rango, col in propiedades:
    g.add((p, RDF.type, tipo))
    g.add((p, RDFS.range, rango))
    if col in desc:
        g.add((p, RDFS.comment, Literal(desc[col], lang="es")))
g.add((EX.reportaHecho, RDFS.comment, Literal("Relaciona una noticia con el hecho que reporta.", lang="es")))
g.add((EX.ocurrioEn, RDFS.subPropertyOf, SCHEMA.location))
g.add((EX.dentroDe, RDFS.subPropertyOf, SCHEMA.containedInPlace))
g.add((EX.dentroDe, RDFS.comment, Literal("Relación de inclusión territorial (municipio dentro de departamento, etc.).", lang="es")))

# --- Metadatos del dataset (Dublin Core + DCAT) ---
# Los mismos 15 elementos de Dublin Core de la tabla del README de Zenodo
DCMITYPE = Namespace("http://purl.org/dc/dcmitype/")
g.bind("dcmitype", DCMITYPE)
ds = ID["dataset"]
g.add((ds, RDF.type, DCAT.Dataset))
g.add((ds, DCTERMS.title, Literal(                                   # dc:title
    "Noticias sobre violencia armada en el Cauca, Colombia (2016-2026): "
    "corpus de candidatas y etiquetas manuales", lang="es")))
g.add((ds, DCTERMS.creator, URIRef(ORCID)))                          # dc:creator
g.add((URIRef(ORCID), RDF.type, SCHEMA.Person))
g.add((URIRef(ORCID), SCHEMA.name, Literal("Carlos Iván Reyes Arredondo")))
g.add((URIRef(ORCID), SCHEMA.affiliation, Literal("Universidad del Cauca, Popayán, Colombia")))
for tema in ["violencia armada", "conflicto armado", "Cauca", "Colombia",   # dc:subject
             "noticias de prensa", "etiquetado manual", "CNMH"]:
    g.add((ds, DCTERMS.subject, Literal(tema, lang="es")))
    g.add((ds, DCAT.keyword, Literal(tema, lang="es")))
g.add((ds, DCTERMS.description, Literal(                             # dc:description
    "El conjunto de datos identifica noticias de prensa sobre hechos de violencia armada "
    "ocurridos en el departamento del Cauca (Colombia) entre el 1 de enero de 2016 y el "
    "31 de octubre de 2026, y reúne 4.108 noticias candidatas procedentes de tres medios "
    "de comunicación, junto con una muestra de 355 noticias etiquetadas manualmente con su "
    "relevancia, la modalidad del hecho según el CNMH, el municipio con su código DIVIPOLA "
    "y el mes en que tuvo lugar. No incluye el texto de las noticias.", lang="es")))
zenodo = URIRef("https://zenodo.org")
g.add((zenodo, RDF.type, SCHEMA.Organization))
g.add((zenodo, SCHEMA.name, Literal("Zenodo")))
g.add((ds, DCTERMS.publisher, zenodo))                               # dc:publisher
# dc:contributor: no aplica (el README lo indica así)
g.add((ds, DCTERMS.issued, Literal("2026", datatype=XSD.gYear)))     # dc:date
g.add((ds, DCTERMS.type, DCMITYPE.Dataset))                          # dc:type
for fmt in ["text/csv", "application/pdf", "text/markdown",          # dc:format
            "application/x-ipynb+json"]:
    g.add((ds, DCTERMS["format"], Literal(fmt)))
g.add((ds, DCTERMS.identifier, Literal(DOI)))                        # dc:identifier
g.add((ds, OWL.sameAs, URIRef(DOI)))
g.add((ds, SCHEMA.version, Literal("1.0")))
for _, web in MEDIOS.values():                                       # dc:source
    g.add((ds, DCTERMS.source, URIRef(web)))
g.add((ds, DCTERMS.language, Literal("es", datatype=XSD.language)))  # dc:language
g.add((ds, DCTERMS.relation, URIRef(                                 # dc:relation
    "https://micrositios.centrodememoriahistorica.gov.co/observatorio/wp-content/"
    "uploads/2020/11/Anexo-N-01-Marco-conceptual-OMC-09112020docx.pdf")))
g.add((ds, DCTERMS.temporal, Literal("2016-01-01/2026-10-31")))      # dc:coverage (temporal)
g.add((ds, DCTERMS.license, URIRef("https://creativecommons.org/licenses/by/4.0/")))
g.add((ds, DCTERMS.rights, Literal(                                  # dc:rights
    "CC BY 4.0. La licencia cubre los archivos del paquete y no el contenido de las "
    "noticias enlazadas, que sigue sujeto a los términos de uso de cada medio.", lang="es")))
g.add((ds, DCTERMS.conformsTo, URIRef("https://www.w3.org/TR/vocab-dcat-3/")))

# --- Territorio ---
cauca, colombia = ID["departamento/19"], ID["pais/CO"]
g.add((cauca, RDF.type, SCHEMA.AdministrativeArea))
g.add((cauca, SCHEMA.name, Literal("Cauca", lang="es")))
g.add((cauca, EX.codDivipola, Literal("19")))
g.add((cauca, EX.dentroDe, colombia))
g.add((colombia, RDF.type, SCHEMA.Country))
g.add((colombia, SCHEMA.name, Literal("Colombia", lang="es")))
g.add((ds, DCTERMS.spatial, cauca))
municipios = df.dropna(subset=["cod_divipola"])[["cod_divipola", "municipio"]].drop_duplicates()
for m in municipios.itertuples():
    u = ID["municipio/" + m.cod_divipola]
    g.add((u, RDF.type, EX.Municipio))
    g.add((u, SCHEMA.name, Literal(m.municipio, lang="es")))
    g.add((u, EX.codDivipola, Literal(m.cod_divipola)))
    g.add((u, EX.dentroDe, cauca))

# --- Medios ---
for clave, (nombre, web) in MEDIOS.items():
    u = ID["medio/" + slug(nombre)]
    g.add((u, RDF.type, SCHEMA.NewsMediaOrganization))
    g.add((u, SCHEMA.name, Literal(nombre)))
    g.add((u, SCHEMA.url, URIRef(web)))

# --- Modalidades como vocabulario SKOS ---
esquema = ID["modalidad"]
g.add((esquema, RDF.type, SKOS.ConceptScheme))
g.add((esquema, SKOS.prefLabel, Literal("Modalidades de violencia armada (CNMH + categoría propia)", lang="es")))
for nombre in MODALIDADES:
    u = ID["modalidad/" + slug(nombre)]
    g.add((u, RDF.type, SKOS.Concept))
    g.add((u, SKOS.prefLabel, Literal(nombre, lang="es")))
    g.add((u, SKOS.inScheme, esquema))
    g.add((esquema, SKOS.hasTopConcept, u))
    definicion, paginas = DEFINICIONES[nombre]
    g.add((u, SKOS.definition, Literal(definicion, lang="es")))
    if paginas:   # modalidad del CNMH: se cita la fuente y las páginas
        g.add((u, DCTERMS.source, URIRef(CNMH)))
        g.add((u, SKOS.note, Literal(f"Marco conceptual del OMC-CNMH (2020), págs. {paginas}.", lang="es")))
    else:
        g.add((u, SKOS.note, Literal("Categoría propia del proyecto (guía de etiquetado v1.0).", lang="es")))

# --- Noticias y hechos ---
for row in df.itertuples():
    n = ID["noticia/" + row.id_etiquetada]
    medio = ID["medio/" + slug(MEDIOS[row.medio][0])]
    g.add((n, RDF.type, SCHEMA.NewsArticle))
    g.add((n, SCHEMA.identifier, Literal(row.id_etiquetada)))
    g.add((n, SCHEMA.url, URIRef(row.url)))
    g.add((n, SCHEMA.publisher, medio))
    g.add((n, SCHEMA.datePublished, Literal(row.fecha_publicacion, datatype=XSD.date)))
    g.add((n, SCHEMA.inLanguage, Literal("es")))
    g.add((n, EX.idCandidata, Literal(row.id_candidata)))
    g.add((n, EX.relevante, Literal(row.relevante == "1", datatype=XSD.boolean)))
    g.add((n, DCTERMS.isPartOf, ds))
    if row.relevante != "1":
        continue
    h = ID["hecho/" + row.id_etiquetada]   # un hecho por noticia relevante
    g.add((n, EX.reportaHecho, h))
    g.add((h, RDF.type, EX.HechoViolenciaArmada))
    g.add((h, EX.modalidad, ID["modalidad/" + slug(row.modalidad)]))
    g.add((h, EX.mesHecho, Literal(row.mes_hecho, datatype=XSD.gYearMonth)))
    g.add((h, EX.mesCorrecto, Literal(row.mes_correcto == "Sí", datatype=XSD.boolean)))
    if pd.notna(row.cod_divipola):
        g.add((h, EX.ocurrioEn, ID["municipio/" + row.cod_divipola]))
    else:                                   # "No se menciona": solo se sabe que fue en el Cauca
        g.add((h, EX.ocurrioEn, cauca))

r3 = carpeta("3_rdf")
guardar(g, os.path.join(r3, "violencia_cauca.ttl"))

# ===========================================================================
# ★★★★ Fase 4: enlaces a Wikidata y DBpedia
# ===========================================================================
print("★★★★ Fase 4")
r4 = carpeta("4_linked")
if not os.path.exists("enlaces_wikidata.csv"):
    raise SystemExit("Falta enlaces_wikidata.csv: ejecute primero obtener_enlaces_wikidata.py")
enl = pd.read_csv("enlaces_wikidata.csv", dtype=str).fillna("")
shutil.copy("enlaces_wikidata.csv", r4)
propio = {"municipio": lambda k: ID["municipio/" + k], "departamento": lambda k: cauca,
          "pais": lambda k: colombia, "medio": lambda k: ID["medio/" + slug(MEDIOS[k][0])]}
n_enlaces, sin_enlace = 0, []
for e in enl.itertuples():
    if e.tipo == "municipio" and e.clave not in set(municipios.cod_divipola):
        continue
    u = propio[e.tipo](e.clave)
    externos = [x for x in (e.wikidata, e.dbpedia, e.dbpedia_es) if x]
    if not externos:
        sin_enlace.append(f"{e.tipo}:{e.clave}")
    for x in externos:
        g.add((u, OWL.sameAs, URIRef(x)))
        n_enlaces += 1
guardar(g, os.path.join(r4, "violencia_cauca_linked.ttl"))
print(f"  {n_enlaces} enlaces owl:sameAs; sin enlace: {', '.join(sin_enlace) or 'ninguno'}")

# ===========================================================================
# ★★★★★ Fase 5: enriquecimiento semántico
# ===========================================================================
print("★★★★★ Fase 5")
r5 = carpeta("5_semantic")

# 5.1 Agrupación de modalidades (jerarquía SKOS)
for clave, etiqueta in GRUPOS.items():
    gr = ID["modalidad/grupo/" + clave]
    g.add((gr, RDF.type, SKOS.Concept))
    g.add((gr, SKOS.prefLabel, Literal(etiqueta, lang="es")))
    g.add((gr, SKOS.inScheme, esquema))
for nombre, grupo in MODALIDADES.items():
    if grupo:
        u = ID["modalidad/" + slug(nombre)]
        g.remove((esquema, SKOS.hasTopConcept, u))
        g.add((u, SKOS.broader, ID["modalidad/grupo/" + grupo]))
        g.add((esquema, SKOS.hasTopConcept, ID["modalidad/grupo/" + grupo]))

# 5.2 Axiomas para inferencia: dentroDe es transitiva y
#     ocurrioEn ∘ dentroDe ⇒ ocurrioEnRegion (cadena de propiedades)
g.add((EX.dentroDe, RDF.type, OWL.TransitiveProperty))
g.add((EX.ocurrioEnRegion, RDF.type, OWL.ObjectProperty))
g.add((EX.ocurrioEnRegion, RDFS.comment, Literal(
    "Inferida: unidad territorial mayor que contiene el lugar del hecho.", lang="es")))
cadena = BNode()
Collection(g, cadena, [EX.ocurrioEn, EX.dentroDe])
g.add((EX.ocurrioEnRegion, OWL.propertyChainAxiom, cadena))

# 5.3 Población enlazada (Wikidata P1082) y tasa de hechos por 100.000 hab.
pob = {e.clave: e for e in enl.itertuples() if e.tipo == "municipio" and e.poblacion}
hechos = df[df.relevante == "1"].groupby("cod_divipola").size()
tasas = {}
for cod, n in hechos.items():
    u = ID["municipio/" + cod]
    g.add((u, EX.numeroHechos, Literal(int(n), datatype=XSD.integer)))
    if cod in pob:
        p = int(pob[cod].poblacion)
        g.add((u, WDT.P1082, Literal(p, datatype=XSD.integer)))   # copia del valor de Wikidata
        if pob[cod].fecha_poblacion:
            g.add((u, EX.fechaPoblacion, Literal(pob[cod].fecha_poblacion, datatype=XSD.date)))
        tasas[cod] = round(n / p * 100000, 2)
        g.add((u, EX.tasaHechosPor100k, Literal(tasas[cod], datatype=XSD.decimal)))
g.add((EX.tasaHechosPor100k, RDFS.comment, Literal(
    "Hechos de la muestra etiquetada por cada 100.000 habitantes (población de Wikidata, P1082).", lang="es")))

# 5.4 Clasificación por nivel (terciles de la tasa), como el energyLevel de la guía
if tasas:
    s = pd.Series(tasas)
    t1, t2 = s.quantile(1 / 3), s.quantile(2 / 3)
    for cod, t in tasas.items():
        nivel = "Alto" if t > t2 else ("Medio" if t > t1 else "Bajo")
        g.add((ID["municipio/" + cod], EX.nivelRegistro, Literal(nivel, lang="es")))
    g.add((EX.nivelRegistro, RDFS.comment, Literal(
        f"Tercil de la tasa por 100.000 hab.: Bajo ≤ {t1:.2f} < Medio ≤ {t2:.2f} < Alto.", lang="es")))

guardar(g, os.path.join(r5, "violencia_cauca_semantic.ttl"))

# 5.5 Inferencia OWL RL materializada (subclases, subpropiedades, transitividad, cadenas)
gi = nuevo_grafo()
for t in g:
    gi.add(t)
owlrl.DeductiveClosure(owlrl.OWLRL_Semantics, axiomatic_triples=False,
                       datatype_axioms=False).expand(gi)
# se conservan solo las tripletas inferidas útiles (no las axiomáticas de OWL)
utiles = {RDF.type, EX.ocurrioEnRegion, SCHEMA.location, SCHEMA.containedInPlace, EX.dentroDe}
inferidas = nuevo_grafo()
for s_, p_, o_ in gi - g:
    # solo recursos propios: se descartan las copias que genera owl:sameAs
    if p_ in utiles and str(s_).startswith(BASE) and str(o_).startswith(("http://schema.org/", BASE)) \
            and not (p_ == RDF.type and str(o_).startswith(BASE)):
        inferidas.add((s_, p_, o_))
guardar(inferidas, os.path.join(r5, "violencia_cauca_inferidas.ttl"))
completo = g + inferidas
for p, ns in g.namespaces():
    completo.bind(p, ns, override=True, replace=True)
guardar(completo, os.path.join(r5, "violencia_cauca_completo.ttl"))

# 5.6 Ejecutar las consultas SPARQL de ejemplo y guardar resultados
# las consultas se escriben con example.org; se ajustan a la BASE configurada
texto_rq = open("consultas.rq", encoding="utf-8").read().replace(
    "http://example.org/violencia-cauca/", BASE)
with open(os.path.join(r5, "consultas.rq"), "w", encoding="utf-8") as f:
    f.write(texto_rq)
os.makedirs(os.path.join(r5, "resultados"), exist_ok=True)
bloques = texto_rq.split("# ---")
for b in bloques:
    if "SELECT" not in b or "SERVICE" in b:
        continue                    # la consulta federada se ejecuta en Fuseki
    nombre = b.strip().splitlines()[0].strip("# ").split(":")[0].strip()
    res = completo.query(b)
    filas = [[("" if v is None else str(v)) for v in r] for r in res]
    pd.DataFrame(filas, columns=[str(v) for v in res.vars]).to_csv(
        os.path.join(r5, "resultados", f"{nombre}.csv"), index=False)
    print(f"  consulta {nombre}: {len(filas)} filas")

# ===========================================================================
# ZIP final
# ===========================================================================
for f in ["generate_lod_package.py", "obtener_enlaces_wikidata.py", "LEEME.md"]:
    if os.path.exists(f):
        shutil.copy(f, PAQUETE)
with zipfile.ZipFile(PAQUETE + ".zip", "w", zipfile.ZIP_DEFLATED) as z:
    for raiz, _, archivos in os.walk(PAQUETE):
        for a in archivos:
            z.write(os.path.join(raiz, a))
print(f"Paquete {PAQUETE}.zip generado correctamente.")
