-- Cuerpo de la función public.aplicar_auditoria_lote(p_items jsonb).
-- La RPC sólo actualiza pendientes y verifica que los campos fuente sigan iguales
-- a los que el auditor leyó antes de consultar Gemini.
-- Si el scraper modifica nombre/marca/categorías/url/tienda durante el lote,
-- la fila no coincide con expected_source y permanece pendiente.

DECLARE
  v_count INTEGER;
BEGIN
  IF p_items IS NULL OR pg_catalog.jsonb_typeof(p_items) <> 'array' THEN
    RAISE EXCEPTION 'p_items debe ser un array JSON';
  END IF;

  UPDATE public.productos AS p
  SET
    marca_norm   = COALESCE(NULLIF(x.marca_norm, ''), p.marca_norm),
    norm_cat1    = COALESCE(NULLIF(x.norm_cat1, ''), p.norm_cat1),
    norm_cat2    = COALESCE(NULLIF(x.norm_cat2, ''), p.norm_cat2),
    presentacion = COALESCE(NULLIF(x.presentacion, ''), p.presentacion),
    unidad       = COALESCE(NULLIF(x.unidad, ''), p.unidad),
    auditado     = TRUE,
    auditado_at  = pg_catalog.now()
  FROM pg_catalog.jsonb_to_recordset(p_items) AS x(
    ean TEXT,
    marca_norm TEXT,
    norm_cat1 TEXT,
    norm_cat2 TEXT,
    presentacion TEXT,
    unidad TEXT,
    expected_source JSONB
  )
  WHERE p.ean = x.ean
    AND p.auditado IS FALSE
    -- Workers antiguos pueden omitir expected_source durante la transición.
    -- El worker actualizado siempre lo envía y la base compara todos los campos.
    AND (
      x.expected_source IS NULL
      OR (
        pg_catalog.jsonb_typeof(x.expected_source) = 'object'
        AND p.nombre IS NOT DISTINCT FROM (x.expected_source ->> 'nombre')
        AND p.marca IS NOT DISTINCT FROM (x.expected_source ->> 'marca')
        AND p.cat1 IS NOT DISTINCT FROM (x.expected_source ->> 'cat1')
        AND p.cat2 IS NOT DISTINCT FROM (x.expected_source ->> 'cat2')
        AND p.url IS NOT DISTINCT FROM (x.expected_source ->> 'url')
        AND p.tienda IS NOT DISTINCT FROM (x.expected_source ->> 'tienda')
      )
    );

  GET DIAGNOSTICS v_count = ROW_COUNT;
  RETURN v_count;
END;