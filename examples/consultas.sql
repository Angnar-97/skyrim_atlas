-- Ejecutar sobre atlas_skyrim.sqlite. Las fuentes son registros documentales independientes.

-- Cobertura por fuente y ámbito; no interpretar el resultado como seres únicos.
SELECT fuente_id, ambito, COUNT(*) AS paginas
FROM entidades GROUP BY fuente_id, ambito;

-- Fichas de personajes en castellano, preservando cada variante.
SELECT nombre, raza, nivel, faccion, localizacion, base_id, url_revision
FROM fichas_personajes WHERE fuente_id = 'fandom_es'
ORDER BY nombre LIMIT 30;

-- Misiones y sus enlaces de precedencia, sin interpretar una rama como desenlace canónico.
SELECT origen.nombre AS mision, e.campo, destino.nombre AS relacionada,
       e.fragmento, a.valor_wikitext AS condicion_original
FROM enlaces e
JOIN entidades origen ON origen.entidad_id = e.entidad_origen_id
JOIN entidades destino ON destino.entidad_id = e.entidad_destino_id
JOIN atributos a ON a.atributo_id = e.registro_origen_id
WHERE e.contexto = 'atributo' AND e.campo IN ('anterior', 'siguiente')
  AND origen.fuente_id = 'fandom_es';

-- Ingredientes: cuatro efectos por ficha, según la fuente.
SELECT nombre, id_juego, peso, valor, efecto_1, efecto_2, efecto_3, efecto_4
FROM fichas_ingredientes WHERE fuente_id = 'uesp' ORDER BY nombre;

-- Lore de la fuente española, separado de fichas del juego.
SELECT nombre, tipo_principal, url_revision FROM lore ORDER BY nombre;

-- Parejas entre fuentes; puede haber varias pruebas de ID para la misma pareja.
SELECT DISTINCT es.nombre AS nombre_es, u.nombre AS nombre_uesp,
       c.ficha_es_id, c.ficha_uesp_id,
       es.url_revision AS fuente_es, u.url_revision AS fuente_uesp
FROM correspondencias c
JOIN entidades es ON es.entidad_id = c.entidad_es_id
JOIN entidades u ON u.entidad_id = c.entidad_uesp_id;

-- Qué queda pendiente de resolver, sin ocultar los enlaces incompletos.
SELECT contexto, estado, COUNT(*) AS enlaces
FROM enlaces GROUP BY contexto, estado ORDER BY contexto, enlaces DESC;
