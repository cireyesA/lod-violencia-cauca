"""
obtener_enlaces_wikidata.py
Paso previo a la fase 4 (★★★★): busca en Wikidata los recursos externos
que corresponden a los municipios, al departamento, al país y a los medios
de etiquetadas.csv, y guarda el resultado en enlaces_wikidata.csv.

- Municipios: se buscan por su código DIVIPOLA (propiedad "DANE code" de
  Wikidata), así que no hay que reconciliar nombres a mano.
- Población: se toma el valor de P1082 con la fecha (P585) más reciente.
- DBpedia: se deriva del título del artículo en Wikipedia (en inglés y en español).
- Medios: se buscan por nombre y se confirman con el dominio de su sitio web (P856).

Requiere conexión a internet. Uso:
    python obtener_enlaces_wikidata.py
Revise enlaces_wikidata.csv después de ejecutarlo: lo que no se encuentre
queda vacío y se puede completar a mano.
"""
import csv
import sys
import time
from urllib.parse import unquote

import pandas as pd
import requests

ENDPOINT = "https://query.wikidata.org/sparql"
HEADERS = {
    "User-Agent": "LOD-violencia-armada-Cauca/1.0 (practica academica Unicauca)",
    "Accept": "application/sparql-results+json",
}
MEDIOS = {  # valor en etiquetadas.csv -> dominio del sitio web
    "El Tiempo": "eltiempo.com",
    "Proclama": "proclamadelpacifico.com",
    "La Campana": "periodicolacampana.com",
}


def consultar(query):
    for intento in range(3):
        try:
            r = requests.get(ENDPOINT, params={"query": query}, headers=HEADERS, timeout=70)
        except requests.exceptions.Timeout:
            print(f"  Wikidata tardó demasiado (intento {intento + 1} de 3)...")
            continue
        if r.status_code == 200:
            return r.json()["results"]["bindings"]
        print(f"  Wikidata respondió {r.status_code} (intento {intento + 1} de 3)...")
        time.sleep(5 * (intento + 1))
    raise SystemExit("Wikidata no respondió. Copie este mensaje y vuelva a intentarlo en unos minutos.")


def val(b, k):
    return b[k]["value"] if k in b else ""


def dbpedia(url_wiki, base):
    if not url_wiki:
        return ""
    titulo = unquote(url_wiki.rsplit("/wiki/", 1)[1])
    return base + titulo


def qid(uri):
    return uri.rsplit("/", 1)[1] if uri else ""


df = pd.read_csv("etiquetadas.csv", dtype=str)
codigos = sorted(df["cod_divipola"].dropna().unique())
valores = " ".join(f'"{c}"' for c in codigos)

# 0. Identificar la propiedad "DANE code" de Wikidata (consulta corta, aparte)
print("Buscando la propiedad 'DANE code' en Wikidata...")
props = consultar("""SELECT ?prop ?p WHERE {
  ?prop a wikibase:Property ; rdfs:label "DANE code"@en ; wikibase:directClaim ?p . }""")
if not props:
    raise SystemExit("No se encontró la propiedad 'DANE code' en Wikidata.")
PROP = val(props[0], "p")
print("  Propiedad:", val(props[0], "prop"))

# 1. Municipios por código DIVIPOLA (+ población, departamento, país, Wikipedia)
q_mun = f"""
SELECT ?cod ?item ?itemLabel ?pob ?fecha ?dep ?depLabel ?pais ?enwiki ?eswiki WHERE {{
  VALUES ?cod {{ {valores} }}
  ?item <{PROP}> ?cod .
  OPTIONAL {{ ?item p:P1082 ?st . ?st ps:P1082 ?pob . OPTIONAL {{ ?st pq:P585 ?fecha }} }}
  OPTIONAL {{ ?item wdt:P131 ?dep . }}
  OPTIONAL {{ ?item wdt:P17 ?pais . }}
  OPTIONAL {{ ?enwiki schema:about ?item ; schema:isPartOf <https://en.wikipedia.org/> . }}
  OPTIONAL {{ ?eswiki schema:about ?item ; schema:isPartOf <https://es.wikipedia.org/> . }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "es,en". }}
}}"""
print("Consultando municipios en Wikidata...")
filas = consultar(q_mun)

municipios = {}
for b in filas:
    cod = val(b, "cod")
    m = municipios.setdefault(cod, {"tipo": "municipio", "clave": cod,
                                    "etiqueta": val(b, "itemLabel"),
                                    "wikidata": val(b, "item"),
                                    "dbpedia": dbpedia(val(b, "enwiki"), "http://dbpedia.org/resource/"),
                                    "dbpedia_es": dbpedia(val(b, "eswiki"), "http://es.dbpedia.org/resource/"),
                                    "poblacion": "", "fecha_poblacion": "",
                                    "_dep": {}, "_pais": {}})
    if val(b, "pob"):
        f = val(b, "fecha")[:10]
        if not m["poblacion"] or f > m["fecha_poblacion"]:
            m["poblacion"], m["fecha_poblacion"] = val(b, "pob").split(".")[0], f
    if val(b, "dep"):
        m["_dep"][val(b, "dep")] = val(b, "depLabel")
    if val(b, "pais"):
        m["_pais"][val(b, "pais")] = val(b, "pais")

faltan = [c for c in codigos if c not in municipios]
print(f"Municipios encontrados: {len(municipios)} de {len(codigos)}")
if faltan:
    print("Sin resultado en Wikidata (complételos a mano):", ", ".join(faltan))

# 2. Departamento (el que más se repite como P131) y país
conteo_dep = {}
for m in municipios.values():
    for d, etq in m["_dep"].items():
        conteo_dep[(d, etq)] = conteo_dep.get((d, etq), 0) + 1
otros = []
if conteo_dep:
    (dep_uri, dep_etq), _ = max(conteo_dep.items(), key=lambda x: x[1])
    otros.append(("departamento", "19", dep_uri, dep_etq))
conteo_pais = {}
for m in municipios.values():
    for p in m["_pais"]:
        conteo_pais[p] = conteo_pais.get(p, 0) + 1
if conteo_pais:  # el país que más se repite (algunos municipios tienen países históricos)
    otros.append(("pais", "CO", max(conteo_pais, key=conteo_pais.get), "Colombia"))

for tipo, clave, uri, etq in otros:
    q = f"""SELECT ?enwiki ?eswiki WHERE {{
      OPTIONAL {{ ?enwiki schema:about <{uri}> ; schema:isPartOf <https://en.wikipedia.org/> . }}
      OPTIONAL {{ ?eswiki schema:about <{uri}> ; schema:isPartOf <https://es.wikipedia.org/> . }} }}"""
    b = (consultar(q) or [{}])[0]
    municipios[f"{tipo}:{clave}"] = {"tipo": tipo, "clave": clave, "etiqueta": etq, "wikidata": uri,
                                     "dbpedia": dbpedia(val(b, "enwiki"), "http://dbpedia.org/resource/"),
                                     "dbpedia_es": dbpedia(val(b, "eswiki"), "http://es.dbpedia.org/resource/"),
                                     "poblacion": "", "fecha_poblacion": ""}

# 3. Medios: búsqueda por nombre (servicio EntitySearch) y confirmación por el sitio web
NOMBRES = {"El Tiempo": "El Tiempo", "Proclama": "Proclama del Pacífico", "La Campana": "La Campana"}
for medio, dominio in MEDIOS.items():
    q = f"""SELECT ?item ?itemLabel ?web ?enwiki ?eswiki WHERE {{
      SERVICE wikibase:mwapi {{
        bd:serviceParam wikibase:endpoint "www.wikidata.org" ; wikibase:api "EntitySearch" ;
                        mwapi:search "{NOMBRES[medio]}" ; mwapi:language "es" .
        ?item wikibase:apiOutputItem mwapi:item . }}
      ?item wdt:P856 ?web . FILTER(CONTAINS(LCASE(STR(?web)), "{dominio}"))
      OPTIONAL {{ ?enwiki schema:about ?item ; schema:isPartOf <https://en.wikipedia.org/> . }}
      OPTIONAL {{ ?eswiki schema:about ?item ; schema:isPartOf <https://es.wikipedia.org/> . }}
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "es,en". }} }} LIMIT 1"""
    try:
        res = consultar(q)
    except SystemExit:
        res = []
    b = res[0] if res else {}
    print(f"  {medio}: {val(b, 'item') or 'no encontrado en Wikidata'}")
    municipios[f"medio:{medio}"] = {"tipo": "medio", "clave": medio, "etiqueta": val(b, "itemLabel"),
                                    "wikidata": val(b, "item"),
                                    "dbpedia": dbpedia(val(b, "enwiki"), "http://dbpedia.org/resource/"),
                                    "dbpedia_es": dbpedia(val(b, "eswiki"), "http://es.dbpedia.org/resource/"),
                                    "poblacion": "", "fecha_poblacion": ""}

# 4. Guardar
campos = ["tipo", "clave", "etiqueta", "wikidata", "dbpedia", "dbpedia_es", "poblacion", "fecha_poblacion"]
with open("enlaces_wikidata.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
    w.writeheader()
    for cod in codigos:  # municipios vacíos también, para completarlos a mano
        w.writerow(municipios.get(cod, {"tipo": "municipio", "clave": cod}))
    for k, v in municipios.items():
        if ":" in k:
            w.writerow(v)
print("Archivo enlaces_wikidata.csv generado. Revíselo antes de seguir.")
sys.exit(0)
