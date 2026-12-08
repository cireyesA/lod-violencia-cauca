# Noticias sobre violencia armada en el Cauca, Colombia (2016-2026): corpus de candidatas y etiquetas manuales

**Versión:** 1.0
**DOI:** [10.5281/zenodo.24040936](https://doi.org/10.5281/zenodo.24040936)
**Autor:** Carlos Iván Reyes Arredondo ([ORCID 0009-0008-9841-6747](https://orcid.org/0009-0008-9841-6747)), Universidad del Cauca, Popayán, Colombia
**Contacto:** cireyes.ingeniero@gmail.com
**Licencia:** [Creative Commons Atribución 4.0 Internacional (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/)

## Cómo citar

Reyes Arredondo, C. I. (2026). *Noticias sobre violencia armada en el Cauca, Colombia (2016-2026): corpus de candidatas y etiquetas manuales* (Versión 1.0) [Conjunto de datos]. Zenodo. https://doi.org/10.5281/zenodo.24040936

## Descripción

El conjunto de datos identifica noticias de prensa sobre hechos de violencia armada ocurridos en el departamento del Cauca (Colombia) entre el 1 de enero de 2016 y el 31 de octubre de 2026, y reúne 4.108 noticias candidatas procedentes de tres medios de comunicación, junto con una muestra de 355 noticias etiquetadas manualmente en la que se indica, para cada una, si reporta un hecho de violencia armada en el Cauca y, en caso afirmativo, la modalidad del hecho según el Centro Nacional de Memoria Histórica (CNMH), el municipio donde ocurrió con su código DIVIPOLA y el mes en que tuvo lugar.

El conjunto **no incluye el texto de las noticias**, sino únicamente su dirección (URL), el medio que las publicó y su fecha de publicación, dado que el texto pertenece a cada medio y puede consultarse en la dirección original.

## Contexto

El conjunto de datos se construyó en el marco de la Maestría en Ingeniería Telemática de la Universidad del Cauca para disponer de un registro de noticias de prensa sobre hechos de violencia armada en el departamento del Cauca con detalle municipal y mensual, que sirva como insumo para la investigación sobre el conflicto armado en la región y para el entrenamiento y la evaluación de modelos de clasificación de noticias. Combina un medio nacional (*El Tiempo*) con dos medios caucanos (*Proclama del Pacífico* y *La Campana*), y clasifica los hechos con las modalidades del Observatorio de Memoria y Conflicto del CNMH para que sean comparables con los registros de esa entidad.

## Contenido

| Archivo | Filas | Contenido |
|---|---|---|
| `candidatas.csv` | 4.108 | Noticias que superaron el filtro de selección, con su identificador, URL, medio, fecha y mes de publicación, e indicación de si forman parte de la muestra etiquetada |
| `etiquetadas.csv` | 355 | Muestra etiquetada manualmente, con relevancia, modalidad, municipio, código DIVIPOLA y mes del hecho |
| `revision_descartadas.csv` | 100 | Muestra de noticias descartadas por el filtro y revisadas manualmente para estimar cuántas noticias relevantes se perdieron |
| `reetiquetado.csv` | 70 | Submuestra etiquetada por segunda vez, a ciegas, para medir la consistencia de las etiquetas |
| `diccionario_datos.csv` | | Significado, tipo y valores posibles de cada columna de cada archivo |
| `guia_etiquetado.pdf` | | Campos, 16 reglas de decisión y definiciones de las 12 modalidades empleadas en el etiquetado |
| `DataPaper.ipynb` | | Cuaderno de Python con el procedimiento completo |

Todos los archivos CSV están codificados en UTF-8, emplean la coma como separador y registran las fechas en formato ISO 8601 (`AAAA-MM-DD` y `AAAA-MM`); el identificador `id_candidata` (C0001 a C4108) vincula `candidatas.csv` con `etiquetadas.csv`, mientras que el identificador `id_etiquetada` (N0001 a N0355) vincula `etiquetadas.csv` con `reetiquetado.csv`.

## Variables y significados

`diccionario_datos.csv` contiene además el tipo y los valores posibles de cada columna.

**candidatas.csv**

| Variable | Significado |
|---|---|
| `id_candidata` | Identificador de la noticia candidata (C0001 a C4108) |
| `url` | Dirección de la noticia en el sitio del medio |
| `medio` | Medio que publicó la noticia (El Tiempo, Proclama, La Campana) |
| `fecha_publicacion` | Fecha de publicación (AAAA-MM-DD); no es la fecha del hecho |
| `mes_publicacion` | Mes de publicación (AAAA-MM) |
| `etiquetada` | 1 si la noticia forma parte de la muestra etiquetada; 0 si no |
| `id_etiquetada` | Identificador en `etiquetadas.csv`; vacío si no se etiquetó |

**etiquetadas.csv**

| Variable | Significado |
|---|---|
| `id_etiquetada` | Identificador de la noticia etiquetada (N0001 a N0355) |
| `id_candidata` | Identificador en `candidatas.csv` |
| `url`, `medio`, `fecha_publicacion` | Igual que en `candidatas.csv` |
| `relevante` | 1 si la noticia reporta un hecho de violencia armada ocurrido en el Cauca; 0 si no |
| `modalidad` | Modalidad del hecho según el CNMH, o "Otro hecho del conflicto"; solo si `relevante` = 1 |
| `municipio` | Municipio del Cauca donde ocurrió el hecho, o "No se menciona"; solo si `relevante` = 1 |
| `cod_divipola` | Código DIVIPOLA del municipio; vacío si el municipio no se menciona |
| `mes_correcto` | "Sí" si el mes de publicación coincide con el mes del hecho; "No" si no |
| `mes_real` | Mes del hecho (AAAA-MM) cuando no coincide con el de publicación |
| `mes_hecho` | Mes del hecho ya resuelto (AAAA-MM); solo si `relevante` = 1 |

**revision_descartadas.csv**

| Variable | Significado |
|---|---|
| `url`, `medio` | Dirección y medio de la noticia descartada por el filtro |
| `fecha_publicacion` | Fecha registrada en el índice del medio (AAAA-MM-DD) |
| `es_violencia_armada` | "Sí" si era violencia armada en el Cauca y el filtro la descartó por error; "No" si no |

**reetiquetado.csv**

| Variable | Significado |
|---|---|
| `id_etiquetada` | Identificador de la noticia en `etiquetadas.csv` |
| `relevante_1`, `relevante_2` | Relevancia en el primer etiquetado y en el reetiquetado a ciegas |
| `modalidad_1`, `modalidad_2` | Modalidad en el primer etiquetado y en el reetiquetado |
| `municipio_1`, `municipio_2` | Municipio en el primer etiquetado y en el reetiquetado |

## Cómo se construyó

1. **Fuentes.** Se emplearon los índices de noticias (sitemaps) de *El Tiempo*, *Proclama del Pacífico* y *La Campana*, que suman 901.819 noticias publicadas en el periodo.
2. **Filtro.** Se seleccionaron las noticias cuya dirección contiene al menos un término de violencia armada, organizado según las modalidades del CNMH, que no pertenecen a una sección excluida del medio y que provienen de un medio caucano o mencionan el Cauca o alguno de sus municipios; tras la limpieza quedaron 4.108 candidatas (El Tiempo, 2.511; Proclama del Pacífico, 1.350; La Campana, 247).
3. **Muestra.** Se seleccionaron al azar 355 noticias entre las candidatas, estratificadas por medio, con un tamaño calculado mediante la fórmula de Cochran (95 % de confianza y 5 % de margen de error).
4. **Etiquetado.** El etiquetado manual se realizó entre el 13 y el 24 de octubre de 2026 conforme a la guía incluida en el paquete, y sus modalidades siguen el Marco conceptual del Observatorio de Memoria y Conflicto del CNMH, salvo la categoría "Otro hecho del conflicto", que es propia de este conjunto de datos.
5. **Códigos DIVIPOLA.** Se tomaron de la tabla oficial de municipios del portal datos.gov.co (conjunto `gdxc-w37w`), consultada el 7 de noviembre de 2026.

## Validación

| Prueba | Resultado |
|---|---|
| Coherencia interna de las 355 etiquetas (11 reglas) | 0 errores |
| Noticias descartadas por el filtro que sí eran relevantes | 0 de 100; límite superior del 2,95 % con 95 % de confianza (Clopper-Pearson unilateral) |
| Concordancia intraobservador, relevancia (70 noticias) | 90,0 % de acuerdo; kappa de Cohen de 0,80 |
| Concordancia intraobservador, modalidad (29 relevantes en ambas) | 93,1 % de acuerdo; kappa de 0,91 |
| Concordancia intraobservador, municipio (29 relevantes en ambas) | 75,9 % de acuerdo; kappa de 0,74 |

El reetiquetado se realizó a ciegas entre el 3 y el 8 de noviembre de 2026, entre 10 y 26 días después del etiquetado original, a partir del titular y del fragmento inicial de cada noticia, y la mayoría de los desacuerdos en el municipio corresponden a noticias que lo nombran solo en el cuerpo del texto. Cabe precisar que la concordancia mide la consistencia de un único etiquetador y no la exactitud de las etiquetas.

## Uso

- **Recuperación del texto.** Las direcciones de `candidatas.csv` remiten a cada noticia en el sitio de su medio, y el uso del texto queda sujeto a los términos de uso de cada uno.
- **Elementos que no se distribuyen y sus razones.**
  - *Texto de las noticias:* pertenece a los medios y está protegido por derecho de autor.
  - *Representaciones vectoriales (embeddings):* los términos de uso de *El Tiempo* prohíben emplear su contenido para el desarrollo de programas de aprendizaje automático sin autorización escrita.
  - *Partición en entrenamiento y prueba:* constituye una decisión de modelado y no forma parte de los datos.
- **Mes del hecho.** La columna `mes_hecho` de `etiquetadas.csv` ya resuelve si el hecho ocurrió en el mes de publicación o en otro distinto, y queda vacía para las noticias no relevantes.

## Consideraciones éticas

Las etiquetas no contienen nombres de personas, aunque las direcciones remiten a noticias ya publicadas por los medios que pueden nombrar a víctimas y a otras personas. Puesto que el conjunto reúne en una sola tabla noticias que antes estaban dispersas y, con ello, facilita las búsquedas por municipio y fecha, se solicita emplearlo con fines de investigación y no para identificar o exponer a personas; quien considere que una dirección debe retirarse puede solicitarlo al correo de contacto.

## Código

`DataPaper.ipynb` reúne todo el procedimiento en un solo cuaderno de Python:

| Parte | Qué hace |
|---|---|
| Parte A | Construcción del corpus, que comprende los índices de los tres medios, el filtro de candidatas, la recuperación de titulares, la descarga y limpieza de textos, la muestra para etiquetar y la plantilla de etiquetado. No se ejecuta por defecto (`RECONSTRUIR = False`), y tres de sus pasos se corrieron en un computador local porque *El Tiempo* bloquea las solicitudes realizadas desde Google Colab |
| Parte B | Preparación de los archivos publicados, que comprende los códigos DIVIPOLA, la validación de etiquetas, la revisión de descartadas, las tablas, la concordancia intraobservador, el diccionario de datos y las huellas SHA-256 |

El cuaderno se publica sin sus salidas, con el fin de no distribuir el texto de las noticias.

## Herramientas

Los datos se generaron con Python 3 en Google Colab y, para los pasos que *El Tiempo* bloquea desde Colab, en un computador local. Se usaron las bibliotecas pandas y NumPy para el manejo de tablas, scikit-learn (`CountVectorizer`) para el filtro de términos, trafilatura para la extracción del texto, SciPy para los cálculos de Clopper-Pearson y kappa de Cohen, y Microsoft Excel para el etiquetado manual.

## Licencia

Los archivos se distribuyen bajo la licencia [Creative Commons Atribución 4.0 Internacional (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/), elegida con el [License Chooser de Creative Commons](https://creativecommons.org/chooser/). Permite copiar, redistribuir y adaptar los datos para cualquier fin, incluso comercial, siempre que se cite la fuente. La licencia cubre los archivos de este paquete y no el contenido de las noticias enlazadas, que sigue sujeto a los términos de uso de cada medio.

## Estándar de metadatos

Los metadatos del registro en Zenodo siguen el esquema **DataCite** (tipo de recurso: *Dataset*), y Zenodo también los exporta en **Dublin Core**. La correspondencia con los 15 elementos de Dublin Core es la siguiente:

| Elemento Dublin Core | Valor |
|---|---|
| `dc:title` | Noticias sobre violencia armada en el Cauca, Colombia (2016-2026): corpus de candidatas y etiquetas manuales |
| `dc:creator` | Reyes Arredondo, Carlos Iván (ORCID 0009-0008-9841-6747) |
| `dc:subject` | violencia armada; conflicto armado; Cauca; Colombia; noticias de prensa; etiquetado manual; CNMH |
| `dc:description` | Ver la sección Descripción |
| `dc:publisher` | Zenodo |
| `dc:contributor` | No aplica |
| `dc:date` | 2026 |
| `dc:type` | Dataset |
| `dc:format` | text/csv; application/pdf; text/markdown; application/x-ipynb+json |
| `dc:identifier` | https://doi.org/10.5281/zenodo.24040936 |
| `dc:source` | Índices de noticias de *El Tiempo*, *Proclama del Pacífico* y *La Campana* |
| `dc:language` | es |
| `dc:relation` | Marco conceptual del Observatorio de Memoria y Conflicto del CNMH |
| `dc:coverage` | Espacial: departamento del Cauca, Colombia; temporal: 2016-01-01/2026-10-31 |
| `dc:rights` | CC BY 4.0 |

Los valores siguen vocabularios controlados: las fechas, la norma ISO 8601; los municipios, la codificación DIVIPOLA del DANE; las modalidades, el Marco conceptual del CNMH; y el idioma, la norma ISO 639-1.

## Referencias

- Centro Nacional de Memoria Histórica. (2020). *Anexo N.º 01: Marco conceptual*. Observatorio de Memoria y Conflicto. https://micrositios.centrodememoriahistorica.gov.co/observatorio/wp-content/uploads/2020/11/Anexo-N-01-Marco-conceptual-OMC-09112020docx.pdf

## Agradecimientos

El autor cursa la Maestría en Ingeniería Telemática de la Universidad del Cauca como beneficiario de la beca "Becas para el cambio" de Minciencias.
