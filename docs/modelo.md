# Modelo de datos

## Unidad y claves

`entidades` es un catálogo de registros documentales. Su clave combina el proveedor con el identificador estable de la página: `fandom_es:12345` o `uesp:12345`. Los números de ambos proveedores pertenecen a dominios distintos. Una redirección no crea una segunda entidad; se conserva en `redirecciones` con su destino y el resultado de su resolución.

`fichas` tiene una fila por invocación de una plantilla admitida, incluidas fichas anidadas y filas `Item Data` de UESP. Por tanto, una ficha puede describir un elemento dentro de una página colectiva. La posición de la ficha forma parte de su clave dentro de la versión del dataset; puede cambiar si se edita la estructura del artículo. No es un identificador permanente del juego.

`atributos` tiene una fila por parámetro no vacío de cada ficha. No se colapsan parámetros repetidos ni se combinan variantes. Los campos de imagen, sonido, vídeo y presentación se excluyen; también se excluyen los campos que contienen transcripciones de libros o diálogos. Un valor ausente significa que no se extrajo un parámetro no vacío, no que el personaje carezca de esa propiedad.

## Valores y contextos

El wikitext es la representación conservada. `valor_texto` sirve para leer y buscar, pero no sustituye el original: las plantillas sin expandir aparecen delimitadas por `⟦` y `⟧`. `valor_numerico` solo se rellena para cifras simples en un conjunto explícito de campos cuantitativos. Un nivel escalado, un rango de daño, un porcentaje o un identificador no se fuerza a una cifra.

Los libros pueden compartir una ficha con metadatos para varios juegos. El prefijo de campos como `skyrim/peso` u `online/id` se guarda en `contexto_campo`; el campo original permanece intacto. Antes de comparar valores debe filtrarse ese contexto. Las vistas anchas de consulta admiten campos sin prefijo y campos explícitos de Skyrim o sus tres expansiones, y concatenan valores repetidos mediante ` || ` en su orden original. Debe regresarse a `atributos` para analizarlos por separado.

`contextos` contiene marcas directas de pertenencia: sufijos, categorías, nombres de ficha o encabezados de expansión. Una mención de Dragonborn dentro de la biografía de un personaje no lo convierte en contenido introducido por Dragonborn. Tampoco la ausencia de una marca de expansión demuestra que una entrada proceda del juego base.

## Vínculos y bibliografía

`enlaces` distingue tres contextos: atributo de ficha, referencia bibliográfica y entrada de una lista seleccionada. `registro_origen_id` apunta a la tabla indicada por ese contexto. Los enlaces contenidos en una nota se extraen como bibliografía, sin convertir el libro citado en el valor de la propiedad que la nota documenta.

`relaciones` es una vista de los enlaces de atributos cuyo destino se ha resuelto. Representa vínculos documentales contextualizados por su campo. No es un grafo universal de hechos: un enlace en `recompensa`, `faccion` o `localizacion` tiene un significado distinto, y un destino con `fragmento` puede ser una sección de un índice colectivo. Los calificadores y condiciones completos siguen en el valor original del atributo.

Se resuelven enlaces explícitos, alias de espacio de nombres y cadenas de redirecciones. Algunas plantillas de UESP tienen una regla de enlace verificada —Quest Link, Place Link, Effect Link y Faction— y se identifican mediante `metodo`. Los cuatro campos de efectos de Ingredient Summary se enlazan conforme a la definición de esa plantilla. No se ejecutan los módulos de MediaWiki ni se atribuye certeza a un destino inexistente.

Las notas `<ref>` y `{{ref}}` conservan su contenido, nombre y grupo. Las notas vacías con nombre se resuelven únicamente si existe una definición única dentro de la misma página. Las notas sin definición o con definiciones contradictorias permanecen marcadas. Mantener una cita significa que la wiki la proporciona; no significa que este proyecto haya comprobado directamente el libro o el diálogo citado.

`menciones` recoge entradas de listas en secciones de apariciones, fuentes, versiones por juego y misiones relacionadas. Una aparición señalada como «solo mencionado» conserva esa condición. La extracción no comprende todas las afirmaciones narrativas de esas secciones ni convierte las plantillas de títulos en publicaciones verificadas.

## Correspondencias y recuentos

Las correspondencias entre ambas comunidades exigen el mismo tipo de ID y un valor simple presente en una sola ficha por proveedor. Se admiten IDs hexadecimales completos de ocho caracteres y códigos simples de misión; los IDs con prefijos variables, listas o expresiones no se emparejan automáticamente. Los identificadores nunca se comparan con nombres traducidos. Cada correspondencia enlaza las páginas, las dos fichas concretas y los dos parámetros que contienen la evidencia. Así, un objeto español puede asociarse a una ficha de una página colectiva de UESP sin equipararse a toda la colección.

Una correspondencia no fusiona páginas, variantes ni condiciones. La tabla puede contener dos evidencias para la misma pareja, por ejemplo `base_id` y `ref_id`; las parejas deben contarse con `DISTINCT`. Las categorías y conceptos tampoco son poblaciones disjuntas. El informe de calidad distingue los recuentos de páginas, fichas, atributos y parejas para evitar interpretaciones demográficas equivocadas.

`auditoria_seleccion.csv` documenta la decisión sobre cada página de los espacios de contenido inventariados, incluidas las exclusiones. `incidencias` recoge páginas sin clase específica y campos de transcripción excluidos. `esquema.json`, `esquema.sql` y `diccionario_datos.csv` describen las claves y el significado de cada columna.

## Ampliación editorial 0.2

`documentos_editoriales` identifica cada revisión utilizada en la ampliación. Su enlace a `entidades` puede ser NULL: las seis cronologías UESP son documentos complementarios, sin ampliar silenciosamente el catálogo base. Las tablas editoriales enlazan a esta procedencia mediante `documento_id`. `referencias_editoriales` mantiene un espacio de claves independiente de las notas del catálogo inicial.

`eras` define el orden de eras y la dirección de sus años, sin crear un calendario absoluto. `cronologia_entradas` contiene unidades de documento, no sucesos reconciliados. `cronologia_referencias` y `cronologia_vinculos` conservan sus apoyos bibliográficos y enlaces. Una etiqueta que empieza por «Referencias» enumera temas y no atribuye relaciones causales entre ellos. Los pasajes se identifican por huella y revisión.

`misiones_tecnicas` representa bloques de Journal Entries. El Quest ID puede repetirse entre páginas, perspectivas o bloques. Cada fila de `etapas_mision` conserva número, variante, indicadores y huella del diario. `objetivos_mision` depende de la fila, y sus grupos de alternativas no se confunden con transiciones entre etapas. Los Alias/Global se preservan también en una representación legible con corchetes angulares Unicode.

`recetas` conserva cada fila principal o grupo de filas de una tabla de fabricación, transformación o requisitos. `receta_componentes` usa grupos AND y alternativas OR. `receta_resultados` conserva opciones de salida, y `receta_condiciones` guarda cantidades variables, ventajas, hechizos y otras condiciones. No se asume que los listados generales sean recetas cuantificadas. `form_id` identifica la celda fuente: en recetas alquímicas escritas corresponde a la nota, no a la poción. Los NULL de cantidad no equivalen a cero.

`tablas_candidatas_recetas`, `tablas_fabricacion` y `filas_fabricacion` hacen inspeccionable el examen de tablas, sus duplicaciones, filas de ingredientes continuadas, totales y exclusiones. La tabla `cobertura_editorial` debe leerse junto a `unidad` y `detalle`: completar las unidades detectadas en una revisión no significa cubrir todo el juego.

`ingredientes_alquimia` enlaza cada ingrediente con una ficha. `ingrediente_efectos` conserva sus cuatro ranuras y atributos de origen. `efectos_alquimia` identifica los efectos resueltos por redirecciones. `combinaciones_alquimia` contiene parejas o tríos ordenados de ingredientes distintos; `ingrediente_3` es NULL en parejas. `conjuntos_efectos` y `conjunto_efectos` permiten reutilizar un mismo conjunto sin repetir su descripción en cada combinación. Las claves enteras de estas tablas son locales a la versión del dataset.

`contrastes_atributos` compara cifras simples entre fichas previamente vinculadas por ID exacto, sin fusionar ni corregir valores. `revision_clasificacion` conserva un cribado provisional independiente de la clasificación original. `revision_editorial` registra discrepancias, carencias de fuente y reglas aplicadas a sintaxis irregular. Ninguna de esas tablas convierte una revisión automática en una certificación de exactitud histórica o del juego.
