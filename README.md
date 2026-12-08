# Atlas de Skyrim

Este proyecto reúne un dataset relacional de *The Elder Scrolls V: Skyrim*, sus expansiones y el trasfondo de *The Elder Scrolls*. Parte de dos comunidades documentales: la [wiki de Elder Scrolls en español](https://elderscrolls.fandom.com/es/wiki/Lore) y [UESP](https://en.uesp.net/wiki/Skyrim:Skyrim). La documentación, los nombres de las tablas y los campos normalizados están en castellano, mientras que los valores originales conservan el idioma de su fuente.

La versión **0.2.0** reúne el catálogo de fichas con cronologías, recetas, combinaciones alquímicas y etapas de misión. Este repositorio contiene el código, las pruebas y la documentación del proyecto. La distribución del dataset completo en CSV y SQLite se realiza mediante archivos adjuntos a las releases. Las cifras y los controles están en `resumen_calidad.json` dentro de cada entrega. La cobertura se mide contra las revisiones recuperadas, sin equipararla a una extracción completa de los archivos del juego. La publicación en Kaggle está pendiente.

Esta entrega contiene **11.917 registros de página, 12.189 fichas y 107.466 atributos**. La selección se reparte entre 4.791 páginas españolas del juego, 1.437 de lore y 5.689 de UESP. Se conservan 3.559 notas bibliográficas, 68.135 enlaces y 1.588 parejas de fichas entre fuentes. El [estado de la versión](docs/estado_actual.md) detalla la cobertura y las limitaciones pendientes.

La ampliación añade **1.089 entradas de cronología**, **6.314 filas de etapas** y **2.637 objetivos** en 624 bloques técnicos de 553 páginas de misión. Modela **1.905 registros de recetas, transformaciones y requisitos** y deriva **719.031 combinaciones de alquimia**: 5.022 parejas y 714.009 tríos. Estas unidades tienen significados distintos y no deben sumarse. La [revisión editorial 0.2](docs/ampliacion_0.2.md) explica las decisiones, discrepancias y pruebas.

## Consultar el Dataset

En el proyecto, los datos se encuentran en `data/candidato_kaggle/`. Dentro del ZIP, estos mismos archivos están en la raíz. La base `atlas_skyrim.sqlite` contiene tablas relacionadas y vistas de consulta. Los CSV usan UTF-8, coma como separador y comillas estándar. Los identificadores del juego son texto: deben importarse como tales para conservar los ceros iniciales y expresiones como `xx002B6C`.

El catálogo `entidades` tiene una fila por página seleccionada, identificada mediante su proveedor y su ID de página. Las entradas de lore se distinguen mediante `ambito=lore`; las páginas asociadas al juego, sus expansiones o su contenido adicional llevan `ambito=juego`. Esa segunda marca no demuestra que todo lo descrito forme parte del juego base. Las marcas explícitas de Dawnguard, Hearthfire, Dragonborn y Creation Club se conservan en `contextos`.

`fichas` representa cada ficha individual. Una página puede contener varias versiones de un personaje, y estas mantienen atributos independientes. `atributos` guarda el parámetro original, su representación legible y, solo cuando corresponde a una cifra simple, su valor numérico. Las vistas `fichas_personajes`, `fichas_misiones`, `fichas_lugares` y `fichas_ingredientes` facilitan una primera exploración sin mezclar variantes de una misma página.

Las tablas `referencias`, `atributos_referencias`, `menciones` y `enlaces` permiten seguir la procedencia y los vínculos explícitos. `correspondencias` relaciona registros de ambas wikis cuando comparten un identificador simple y único del mismo tipo. Los registros siguen separados: el emparejamiento no certifica que coincidan todos sus atributos ni que sus revisiones describan la misma versión del juego.

`cronologia_entradas` conserva fechas por era, rótulos factuales, referencias y vínculos a los temas del relato. Los pasajes narrativos se identifican por revisión y huella. En viñetas españolas sin título, la etiqueta «Referencias» enumera vínculos, sin atribuirles una acción inventada. `misiones_tecnicas`, `etapas_mision` y `objetivos_mision` conservan variantes, indicadores de finalización y etapas declaradas sin diario. Los números de etapa no forman una secuencia obligatoria.

`recetas` se relaciona con `receta_componentes`, `receta_resultados` y `receta_condiciones`. Cada grupo de ingredientes es necesario, y las opciones dentro de un grupo son alternativas. Las cantidades no declaradas permanecen vacías. Las recetas documentadas se distinguen de `combinaciones_alquimia`, calculadas a partir de los cuatro efectos de 190 fichas UESP. El cálculo no fija potencia, precio, ventajas ni disponibilidad conjunta de contenido.

Las vistas por concepto —personajes, criaturas, lugares, misiones, libros, facciones, objetos, magia y otras— proceden del mismo catálogo. **Sus recuentos no deben sumarse ni interpretarse como personajes únicos.** Una misma figura puede tener una página de lore, otra de Skyrim y otra en UESP; además, una página puede reunir varias fichas o pertenecer a varios conceptos.

El [modelo de datos](docs/modelo.md), el diccionario `diccionario_datos.csv` y las [consultas de ejemplo](examples/consultas.sql) explican las uniones, las ausencias y las principales precauciones de interpretación. `diccionario_campos.csv` permite inspeccionar los nombres originales de cada plantilla y sus equivalencias normalizadas.

## Qué significa el lore en este atlas

La página de [Lore](https://elderscrolls.fandom.com/es/wiki/Lore) propuesta como punto de partida distingue la representación jugable del mundo narrado y recuerda que los testimonios internos pueden discrepar. El atlas conserva esa distinción: no convierte automáticamente una narración, una creencia religiosa o una afirmación de un libro en un hecho indiscutible. Tampoco atribuye al protagonista todas las decisiones posibles de una partida.

La selección española incorpora las páginas con marcas explícitas de Skyrim y sus expansiones y las páginas catalogadas como lore, deidades, razas o cronología. UESP aporta los espacios de nombres Skyrim y Dragonborn; muchas antiguas entradas de Dragonborn son hoy redirecciones a Skyrim. La [política editorial](docs/criterio_editorial.md) describe las reglas y sus límites. No se afirma cobertura total de todos los juegos, de todas las variantes de Creation Club ni de todo lo publicado sobre Tamriel.

## Fuentes y reproducción

Las respuestas de las API se recuperaron por lotes el **18 de noviembre de 2026, hora de Madrid** —17 de noviembre en las marcas UTC de descarga—. Cada página conserva su revisión, fecha de revisión, URL permanente, historial y huella SHA-256. Las dos wikis no constituyen una instantánea transaccional simultánea.

El proyecto local conserva las respuestas originales en `data/raw/`. Las cronologías UESP y los contratos de plantillas añadidos para esta revisión se guardan en `data/raw_ampliacion/v0.2.0/`, con sus propias fechas y huellas. No se sustituyen silenciosamente las revisiones del catálogo inicial. El ZIP de revisión, `dist/atlas_skyrim_v0.2.0_revision.zip`, contiene las tablas, documentación, ejemplos, diccionarios, manifiestos y scripts; excluye la caché de páginas completas, el entorno virtual y los archivos multimedia. La entrega 0.1 permanece conservada. Las condiciones de atribución y las licencias están en [fuentes y licencias](docs/fuentes_y_licencias.md) y [LICENSE-DATOS.md](LICENSE-DATOS.md).

Para reproducir desde la carpeta del proyecto con Python 3.12:

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -X utf8 scripts/descargar.py
.venv/Scripts/python.exe -X utf8 scripts/inventariar.py
.venv/Scripts/python.exe -X utf8 scripts/construir.py
.venv/Scripts/python.exe -X utf8 scripts/fuentes_ampliacion.py
.venv/Scripts/python.exe -X utf8 scripts/ampliar.py
.venv/Scripts/python.exe -X utf8 -m unittest discover -s tests -v
.venv/Scripts/python.exe -X utf8 scripts/preparar_entrega.py
.venv/Scripts/python.exe -X utf8 scripts/validar.py
.venv/Scripts/python.exe -X utf8 scripts/empaquetar.py
```

Las descargas reutilizan los lotes existentes y verifican sus huellas. La reproducción exacta requiere conservar la caché correspondiente al manifiesto; consultar de nuevo páginas que han cambiado produce una nueva versión de las fuentes. El ZIP por sí solo no contiene esa caché. Sus scripts se encuentran en `reproducir/` y pueden usarse como proyecto independiente, copiando allí la caché local si se desea repetir exactamente esta entrega. Reconstruir regenera la base de datos y las exportaciones del candidato.

La validación comprueba integridad, selección, procedencia, exportaciones y casos de referencia, además de contrastar todas las combinaciones alquímicas con un cálculo independiente mediante conjuntos. `revision_editorial`, `contrastes_atributos`, `revision_clasificacion` y las tablas de cobertura hacen inspeccionables las discrepancias y los límites. La comprobación estructural no certifica la exactitud de las wikis ni resuelve sus debates de continuidad.
