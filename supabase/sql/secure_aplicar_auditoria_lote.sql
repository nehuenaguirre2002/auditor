-- Endurece public.aplicar_auditoria_lote(jsonb) en Supabase.
-- Ejecutar una vez desde el SQL Editor. No modifica datos de productos.
-- SECURITY DEFINER se conserva; search_path queda fijado a pg_catalog y
-- la invocación se limita explícitamente al rol service_role (además del owner).

BEGIN;

CREATE OR REPLACE FUNCTION public.aplicar_auditoria_lote(p_items jsonb)
RETURNS integer
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog
AS $function$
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
    -- El worker actualizado siempre lo envía para rechazar resultados obsoletos.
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
    )
    -- Un producto de cuidado personal no puede terminar en un rubro alimentario.
    AND NOT (
      pg_catalog.lower(pg_catalog.btrim(COALESCE(x.norm_cat1, ''))) = ANY (
        ARRAY[
          'almacén',
          'bebidas',
          'frescos y lácteos',
          'carnicería y pescadería',
          'frutas y verduras',
          'panadería y repostería',
          'congelados'
        ]::text[]
      )
      AND (
        pg_catalog.lower(COALESCE(p.cat1, '')) LIKE ANY (
          ARRAY['%cuidado%', '%dermocosmet%', '%perfumer%', '%higiene personal%']::text[]
        )
        OR pg_catalog.lower(COALESCE(p.cat2, '')) LIKE ANY (
          ARRAY['%cuidado%', '%dermocosmet%', '%perfumer%', '%higiene personal%']::text[]
        )
        OR pg_catalog.lower(COALESCE(p.nombre, '')) LIKE ANY (
          ARRAY[
            '%facial%',
            '%labial%',
            '%protector solar%',
            '%hidratante facial%',
            '%hidratante corporal%',
            '%crema de manos%',
            '%crema facial%',
            '%balsamo%',
            '%bálsamo%',
            '%dermocosmet%',
            '%micelar%',
            '%desodorante%',
            '%antitranspirante%',
            '%shampoo%',
            '%acondicionador%',
            '%serum%',
            '%sérum%',
            '%spf%',
            '%fps%'
          ]::text[]
        )
      )
    );

  GET DIAGNOSTICS v_count = ROW_COUNT;
  RETURN v_count;
END;
$function$;

REVOKE EXECUTE
ON FUNCTION public.aplicar_auditoria_lote(jsonb)
FROM PUBLIC;

GRANT EXECUTE
ON FUNCTION public.aplicar_auditoria_lote(jsonb)
TO service_role;

COMMIT;
