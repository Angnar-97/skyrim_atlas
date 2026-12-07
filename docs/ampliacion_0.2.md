# Revisión editorial y ampliación 0.2

La ampliación desarrolla cronologías, recetas y etapas de las misiones, y añade una enumeración reproducible de combinaciones alquímicas. La unidad básica sigue siendo el documento y su revisión. Un registro extraído de una wiki no equivale a un hecho independiente, una receta única ni una decisión canónica del protagonista.

## Cronologías

Se examinan las páginas españolas de las seis eras y sus seis cronologías de UESP. Las 1.089 entradas documentales incluyen plantillas History Entry, viñetas y pasajes delimitados. Sus granularidades son distintas y una entrada puede agrupar varios sucesos. No se deduplican las dos comunidades mediante coincidencias aproximadas de texto.

Cada fecha conserva etiqueta, era, precisión y extremos. Los años meréticos mantienen su cuenta atrás. El Amanecer se marca como no lineal y los periodos sin fecha numérica permanecen sin año. Los límites «antes» y «después» no se convierten en años exactos. La marca UOL se conserva cuando aparece en referencias asociadas, sin deducir carácter oficial a partir de su ausencia.

Los encabezados factuales de UESP se conservan como rótulos. Si una viñeta española carece de título, `titulo_evento` muestra «Referencias» y los temas enlazados, o el encabezado de sección. Esa etiqueta localiza el pasaje y no pretende resumir una acción. El texto narrativo se identifica por SHA-256, longitud y revisión permanente. Se distingue así la cronología documental de una interpretación histórica redactada y conciliada.

La fundación de la dinastía Camoran figura bajo el año 1 en la fuente española y bajo 1E 0 en UESP. También difiere el cómputo introductorio de la Segunda Era: 896 y 895 años. Se registran ambos casos sin seleccionar una versión ni fabricar una conversión entre calendarios, con estado `contrastado_sin_resolver` en `revision_editorial`.

## Etapas y objetivos

Se interpretan Journal Entries y Quest Objective a partir de sus contratos de plantilla. Se conservan bloques auxiliares, variantes indicadas con `^` y variantes que repiten el número. Las etapas de `missing` son números declarados sin entrada de diario. Una marca `{{huh}}` en ese campo se registra como falta de información, sin inventar una etapa.

Los indicadores `fin`, `yes`, `fail` y `restart` se preservan separados. Las etapas vacías tienen indicadores NULL. Los objetivos conservan códigos, alternativas y marcadores Alias/Global. El diario completo permanece identificable por su huella. Un número técnico no establece por sí solo la siguiente etapa y dos variantes pueden ser excluyentes.

La cobertura alcanza 553 páginas, 624 bloques, 6.314 filas de etapas y 2.637 objetivos. Ocho páginas clasificadas como misión carecen de Journal Entries. Tres son índices —Main Quest, Daedric Quests y Side Quests— y las demás son actividades o misiones sin tabla en la revisión examinada. La fuente española no aporta una tabla equivalente en las páginas recuperadas. Estas ausencias no se rellenan deduciendo números de una guía narrativa.

En Guests for Dinner se recupera el Quest ID de un parámetro explícito de cabecera que el analizador no reconoce como plantilla. En Battle for Whiterun (Imperial), el último parámetro omitido se interpreta como vacío conforme al contrato. Ambas intervenciones están registradas.

## Fabricación

El examen de cabeceras genera 209 tablas candidatas. Se modelan 152 y, además, la tabla de notas alquímicas de Recipes, que no contiene las palabras del filtro inicial. Las tablas repetidas de Staff Enchanter y Staves se representan mediante la primera. Los ejemplos de Useful Potions están cubiertos por las combinaciones derivadas. Otros candidatos son listados de objetos presentes en un lugar, funciones de cálculo o tablas ajenas a fabricación. El tratamiento queda en `tablas_candidatas_recetas`.

Las 153 tablas modeladas contienen 2.231 filas examinadas. Las celdas combinadas permiten asociar varios ingredientes a un mismo resultado. Los totales, encabezados y filas N/A no generan recetas. Cada fila mantiene tratamiento y localizador. Los 1.905 registros se conservan por documento: una receta repetida en Food y Baking mantiene ambas evidencias.

Los grupos distintos de `receta_componentes` son requisitos conjuntos; las opciones de un grupo son alternativas. Dremora conserva dos grupos independientes de carne, con cinco opciones cada uno. La Piedra de Sigilo figura como requisito no consumido. Los resultados alternativos, como arquero o guerrero, se modelan en `receta_resultados` sin inventar probabilidades.

La tarta de manzana de Baking requiere dos manzanas verdes y dos rojas. Food enumera esos ingredientes sin cuantificarlos y conserva NULL. Las flechas de hierro se fabrican por lotes de 24; los anillos sencillos de oro y plata, de dos; las bisagras, de dos; y los clavos, de diez. Las arañas elementales conservan la condición de tres pergaminos con gema normal y seis con gema perfecta. Los objetos señalados como no disponibles siguen identificados como tales.

Los bastones excepcionales conservan materiales específicos: las versiones sin encantar de los brazos de la Luna y del Sol y sus piedras de Sigilo, y la rama y el ojo del bastón de Sheogorath. Las listas generales de herrería se distinguen de las recetas cuantificadas. Los requisitos publicados de ventajas y misiones siguen separados cuando no pueden asignarse inequívocamente a cada variante.

Las 28 recetas alquímicas escritas del juego se tratan como documentos. Dos llevan marcas de error por confusión de sales o por el uso de Gourd como supuesto ingrediente. Se conserva su contenido y la nota sobre la corrección USKP, sin sustituirlo silenciosamente.

## Alquimia derivada

Cada una de las 190 fichas UESP aporta cuatro ranuras de efecto y sus modificadores explícitos. Los alias se resuelven mediante redirecciones de la misma instantánea y se conserva el atributo de origen. Los IDs variables `FExxx...` no se usan para fusionar ingredientes de páginas distintas.

Se enumeran todas las parejas y tríos de fichas diferentes. Un efecto aparece si está presente en al menos dos ingredientes. Se conservan todas las combinaciones con algún efecto compartido: 5.022 parejas y 714.009 tríos. Cada resultado enlaza con un conjunto de efectos. Los tríos que tienen una pareja con los mismos efectos se marcan, pero no se eliminan: el tercer ingrediente puede modificar magnitudes.

El cálculo no asegura disponibilidad conjunta entre ediciones o contenido adicional, ni simula magnitudes, valor, ventajas o Purity. Categorías, contextos y modificadores permanecen consultables. Una combinación calculada no es una receta publicada individualmente por UESP.

## Contraste y validación

Se comparan 1.383 atributos numéricos simples entre fichas relacionadas por ID exacto. Coinciden 1.336 y difieren 47. Por ejemplo, la ficha española de cabra declara 22 de salud y 8 de aguante frente a 25 y 25 en UESP. Se conservan ambos valores y atributos sin certificar qué interpretación corresponde al juego. Los rangos y fórmulas no se convierten en cifras simples para forzar una comparación.

Las 947 páginas sin concepto específico reciben un cribado independiente, sin modificar la clasificación mediante suposiciones. Esta revisión combina lectura de contratos y casos problemáticos con controles exhaustivos de integridad y reglas. No equivale a una revisión manual de cada página del atlas.

Las pruebas cubren celdas combinadas, alternativas, cantidades, calendarios, referencias UOL, variantes de misión y objetivos dinámicos. La validación contrasta todos los conjuntos alquímicos y sus recuentos mediante una implementación independiente con conjuntos, verifica huellas y revisiones de todos los documentos y coteja los CSV con SQLite. Los resultados reales de ejecución se encuentran en `resumen_calidad.json`.

Quedan fuera de una afirmación de exhaustividad las genealogías narradas, las relaciones causales entre sucesos, las transiciones completas de misión, los módulos no expandidos y el contenido ausente de las revisiones consultadas. Las discrepancias, los valores no declarados y las restricciones por versión siguen visibles.
