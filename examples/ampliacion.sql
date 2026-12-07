-- Ejecutar sobre atlas_skyrim.sqlite, versión 0.2.

-- Fechas por era y fuente. No construir una fecha absoluta sumando eras.
SELECT d.fuente_id, c.era_id, c.fecha_original, c.precision_fecha,
       c.titulo_evento, d.url_revision
FROM cronologia_entradas c JOIN documentos_editoriales d USING(documento_id)
WHERE c.era_id='1E' AND c.anio_inicial BETWEEN 0 AND 100
ORDER BY c.anio_inicial, d.fuente_id;

-- Variantes y objetivos de Antes de la tormenta. El número no es una transición.
SELECT m.codigo_mision, e.numero_etapa, e.variante, e.estado_entrada,
       e.finaliza, o.codigo_objetivo, o.texto_legible, o.alias_dinamicos
FROM misiones_tecnicas m JOIN etapas_mision e USING(mision_tecnica_id)
LEFT JOIN objetivos_mision o USING(etapa_id)
WHERE m.codigo_mision='MQ102'
ORDER BY e.orden, o.grupo_alternativas, o.alternativa;

-- Ingredientes de Apple Pie en su tabla de horneado, con cantidades.
SELECT r.resultado, r.cantidad_resultado, c.grupo_requerido,
       c.alternativa, c.nombre, c.cantidad, c.funcion, d.url_revision
FROM recetas r JOIN receta_componentes c USING(receta_id)
JOIN documentos_editoriales d USING(documento_id)
WHERE r.sistema='horneado' AND r.resultado='Apple Pie'
ORDER BY c.grupo_requerido, c.alternativa;

-- Una fila por receta documentada, sin inflar por ingredientes o alternativas.
SELECT sistema, estado, COUNT(*) AS registros_documentales
FROM recetas GROUP BY sistema, estado;

-- Parejas alquímicas con sus efectos, sin suponer potencia o disponibilidad.
SELECT a.nombre AS ingrediente_1, b.nombre AS ingrediente_2,
       GROUP_CONCAT(e.nombre, ' | ') AS efectos
FROM combinaciones_alquimia c
JOIN ingredientes_alquimia a ON a.ingrediente_id=c.ingrediente_1
JOIN ingredientes_alquimia b ON b.ingrediente_id=c.ingrediente_2
JOIN conjunto_efectos ce USING(conjunto_id)
JOIN efectos_alquimia e USING(efecto_id)
WHERE c.ingrediente_3 IS NULL AND a.nombre='Abecean Longfin'
GROUP BY c.combinacion_id ORDER BY b.nombre;

-- Diferencias numéricas entre fichas. No representan errores automáticamente.
SELECT a.nombre AS pagina_es, b.nombre AS pagina_uesp, t.campo,
       t.valor_es, t.valor_uesp, a.url_revision AS fuente_es, b.url_revision AS fuente_uesp
FROM contrastes_atributos t
JOIN fichas fa ON fa.ficha_id=t.ficha_es_id
JOIN entidades a ON a.entidad_id=fa.entidad_id
JOIN fichas fb ON fb.ficha_id=t.ficha_uesp_id
JOIN entidades b ON b.entidad_id=fb.entidad_id
WHERE t.estado='difiere_requiere_contexto';
