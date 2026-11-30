WITH agregado AS (SELECT c.lado,c.mapa_id,COALESCE(m.mapa,'Nombre no disponible') mapa,c.site,
 c.operadores,
 COUNT(*) observaciones, SUM(CASE WHEN c.resultado_valido=true THEN 1 ELSE 0 END) victorias,
 SUM(CASE WHEN c.resultado_valido=false THEN 1 ELSE 0 END) derrotas,
 SUM(CASE WHEN c.resultado_valido=true THEN 1.0 ELSE 0.0 END)/NULLIF(COUNT(c.resultado_valido),0) win_rate
 FROM six_tactical_intelligence.gold.fact_composicion_ronda c
 LEFT JOIN six_tactical_intelligence.gold.dim_mapa m ON c.mapa_id=m.mapa_id
 GROUP BY c.lado,c.mapa_id,m.mapa,c.site,c.operadores)
 SELECT a.*, transform(a.operadores, x -> COALESCE(element_at(n.nombres, x), x)) nombres_operadores
 FROM agregado a CROSS JOIN (SELECT map_from_entries(collect_list(named_struct('key',operador_id,'value',COALESCE(operador,operador_id)))) nombres FROM six_tactical_intelligence.gold.dim_operador) n;
