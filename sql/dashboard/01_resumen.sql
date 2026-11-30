SELECT (SELECT COUNT(*) FROM six_tactical_intelligence.gold.dim_partida) partidas,
 (SELECT COUNT(*) FROM six_tactical_intelligence.gold.fact_ronda) rondas,
 (SELECT COUNT(*) FROM six_tactical_intelligence.gold.dim_mapa) mapas,
 (SELECT COUNT(*) FROM six_tactical_intelligence.gold.dim_equipo) equipos,
 (SELECT COUNT(*) FROM six_tactical_intelligence.gold.fact_composicion_ronda) composiciones_validas;
