SELECT c.mapa_id, COALESCE(m.mapa, 'Nombre no disponible') mapa,
 SUM(c.rondas) rondas, SUM(c.aptas_resultados) aptas_resultados,
 SUM(c.aptas_composiciones) aptas_composiciones, SUM(c.aptas_mapa_zona) aptas_mapa_zona,
 SUM(c.incidencias) incidencias FROM six_tactical_intelligence.gold.mart_cobertura_calidad c
 LEFT JOIN six_tactical_intelligence.gold.dim_mapa m ON c.mapa_id=m.mapa_id
 GROUP BY c.mapa_id, m.mapa;
