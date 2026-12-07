# Ficha propuesta para Kaggle

**Título:** Skyrim y su lore: atlas relacional

**Subtítulo:** Fichas, cronologías, recetas, alquimia y etapas de misión con procedencia verificable.

Este dataset ofrece una base relacional para explorar Skyrim, sus expansiones y una selección explícita del trasfondo de The Elder Scrolls. Incluye personajes, criaturas, lugares, misiones, objetos, ingredientes, magia, facciones, libros y otros conceptos documentados por dos comunidades de referencia.

La versión 0.2 conserva 11.917 registros de página, 12.189 fichas y 107.466 atributos. Añade 1.089 entradas de cronología, 6.314 filas de etapas y 2.637 objetivos de misión, 1.905 registros de recetas, transformaciones y requisitos, y 719.031 combinaciones alquímicas derivadas. Cada documento conserva proveedor, revisión, fecha, enlace permanente e historial. Los datos se entregan en CSV y SQLite, con diccionarios, consultas y código. La documentación y los campos normalizados están en castellano; los valores conservan el idioma de su fuente.

El diseño permite estudiar las propiedades de los ingredientes, recorrer relaciones entre misiones, explorar la distribución documental de personajes y lugares y comparar fichas entre fuentes mediante identificadores del juego. Los registros de las dos wikis siguen separados y las variantes mantienen su ficha propia. Los nombres de categorías y los recuentos de páginas no deben interpretarse como un censo de personajes únicos.

Las cronologías mantienen sus eras y discrepancias. Las etapas preservan variantes y números declarados sin diario. Las recetas conservan alternativas, cantidades desconocidas y condiciones. Las combinaciones alquímicas son calculadas a partir de efectos, sin modelar potencia, precio, ventajas ni disponibilidad conjunta de contenido. Los recuentos son documentales y pueden incluir varias fuentes para una misma receta o misión.

La cobertura se comprueba contra las revisiones recuperadas, sin afirmar una extracción completa de los archivos del juego. No se redistribuyen transcripciones completas del lore, diálogos o libros ni archivos multimedia. Los módulos no expandidos, las relaciones narradas y las discrepancias pendientes se documentan en el informe editorial y de calidad.

**Licencia propuesta de la adaptación:** CC BY-SA 3.0, con atribución a los colaboradores de Elder Scrolls Wiki en español y UESP, conservando las licencias originales y los enlaces de procedencia. Véase LICENSE-DATOS.md.

**Estado:** descripción preparada para revisión; dataset no publicado. No se ha creado una ficha pública ni elegido un propietario o identificador de publicación en Kaggle.
