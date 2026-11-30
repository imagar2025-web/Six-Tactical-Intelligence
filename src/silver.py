

"""Normalización física y controles de calidad Silver sobre la instantánea Bronze."""
from pyspark.sql import functions as F
from pyspark.sql.types import ArrayType, BooleanType, IntegerType, StringType, StructField, StructType


def campo(nombre, tipo):
    return StructField(nombre, tipo, True)


identidad = StructType([campo('name', StringType()), campo('id', StringType())])
equipo = StructType([campo('name', StringType()), campo('role', StringType()), campo('won', BooleanType()), campo('score', IntegerType()), campo('startingScore', IntegerType()), campo('winCondition', StringType())])
jugador = StructType([campo('id', StringType()), campo('profileID', StringType()), campo('username', StringType()), campo('teamIndex', IntegerType()), campo('operator', identidad), campo('spawn', StringType()), campo('startingRoom', StringType())])
evento = StructType([campo('type', identidad), campo('username', StringType()), campo('target', StringType()), campo('time', StringType()), campo('timeInSeconds', IntegerType()), campo('elapsedSeconds', IntegerType()), campo('phase', StringType()), campo('operator', identidad), campo('weaponID', StringType()), campo('headshot', BooleanType()), campo('teamKill', BooleanType())])
esquema = StructType([campo('matchID', StringType()), campo('roundNumber', IntegerType()), campo('overtimeRoundNumber', IntegerType()), campo('timestamp', StringType()), campo('gameVersion', StringType()), campo('codeVersion', StringType()), campo('map', identidad), campo('site', StringType()), campo('teams', ArrayType(equipo)), campo('players', ArrayType(jugador)), campo('matchFeedback', ArrayType(evento))])





def transformar(bronze):
    """Devuelve entidades y controles recalculados; no modifica Bronze."""

    # Interpreta el JSON anidado sin sustituir el original almacenado en Bronze.
    base = bronze.select('sha256_rec', 'ruta_rec', F.from_json('json_original', esquema).alias('datos'))

    base = base.select('sha256_rec', 'ruta_rec', 'datos.*')

    # Cada replay conserva sus metadatos, incluso sin identificador lógico.
    metadatos = base.select('sha256_rec', 'matchID', 'gameVersion', 'codeVersion', 'timestamp', F.col('map.id').alias('mapa_id'), F.col('map.name').alias('mapa'))
    rondas_base = base.select('sha256_rec', 'matchID', 'roundNumber', 'overtimeRoundNumber', 'timestamp', 'gameVersion', 'codeVersion', F.col('map.id').alias('mapa_id'), F.col('map.name').alias('mapa'), 'site', F.size('matchFeedback').alias('cantidad_eventos'))

    # Cada posición identifica una participación dentro del replay físico.
    equipos = base.select('sha256_rec', F.posexplode('teams').alias('indice_equipo', 'equipo')).select('sha256_rec', 'indice_equipo', 'equipo.*')

    jugadores = base.select('sha256_rec', F.posexplode('players').alias('indice_jugador', 'jugador')).select('sha256_rec', 'indice_jugador', F.col('jugador.id').alias('source_player_id'), F.col('jugador.profileID').alias('profileID'), F.col('jugador.username').alias('username'), F.col('jugador.teamIndex').alias('teamIndex'), F.col('jugador.operator.id').alias('operador_id'), F.col('jugador.operator.name').alias('operador'), F.col('jugador.spawn').alias('spawn'), F.col('jugador.startingRoom').alias('startingRoom'))
    eventos = base.select('sha256_rec', F.posexplode('matchFeedback').alias('indice_evento', 'evento')).select('sha256_rec', 'indice_evento', F.col('evento.type.id').alias('tipo_id'), F.col('evento.type.name').alias('tipo'), F.col('evento.username').alias('username'), F.col('evento.target').alias('target'), F.col('evento.time').alias('time'), F.col('evento.timeInSeconds').alias('timeInSeconds'), F.col('evento.elapsedSeconds').alias('elapsedSeconds'), F.col('evento.phase').alias('phase'), F.col('evento.operator.id').alias('operador_id'), F.col('evento.weaponID').alias('weapon_id'), F.col('evento.headshot').alias('headshot'), F.col('evento.teamKill').alias('teamKill'))

    # La clave lógica candidata no reemplaza al hash físico de cada ronda.
    claves = ['matchID', 'roundNumber', 'overtimeRoundNumber']

    validas = rondas_base.where(F.col('matchID').isNotNull() & (F.length(F.trim('matchID')) > 0) & F.col('roundNumber').isNotNull() & F.col('overtimeRoundNumber').isNotNull())

    colisiones = validas.groupBy(*claves).count().where(F.col('count') > 1).select(*claves)

    hashes_conflictivos = validas.join(colisiones, claves, 'inner').select('sha256_rec').withColumn('identidad_logica_conflictiva', F.lit(True))

    resumen_equipos = equipos.groupBy('sha256_rec').agg(F.count('*').alias('numero_equipos'), F.sum(F.when(F.col('won') == True, 1).otherwise(0)).alias('ganadores'), F.sum(F.when(F.col('won') == False, 1).otherwise(0)).alias('perdedores'), F.sum(F.when(F.col('role') == 'Attack', 1).otherwise(0)).alias('ataques'), F.sum(F.when(F.col('role') == 'Defense', 1).otherwise(0)).alias('defensas'), F.sum(F.when(F.col('score').isNull() | F.col('startingScore').isNull() | F.col('won').isNull() | ((F.col('won') == True) & (F.col('score') != F.col('startingScore') + 1)) | ((F.col('won') == False) & (F.col('score') != F.col('startingScore'))), 1).otherwise(0)).alias('marcadores_invalidos'))
    # Una composición requiere operadores identificados y distintos por equipo.
    operador_valido = F.when(F.col('operador_id').isNotNull() & ~F.trim('operador_id').isin('', '0') & F.col('operador').isNotNull() & (F.length(F.trim('operador')) > 0), F.col('operador_id'))

    nombre_valido = F.when(F.col('username').isNotNull() & (F.length(F.trim('username')) > 0), F.col('username'))

    por_equipo = jugadores.groupBy('sha256_rec', 'teamIndex').agg(F.count('*').alias('jugadores'), F.count(operador_valido).alias('operadores'), F.countDistinct(operador_valido).alias('operadores_distintos'), F.count(nombre_valido).alias('nombres'), F.countDistinct(nombre_valido).alias('nombres_distintos'))

    equipos_con_jugadores = equipos.select('sha256_rec', F.col('indice_equipo').alias('teamIndex')).join(por_equipo, ['sha256_rec', 'teamIndex'], 'left')

    resumen_jugadores = equipos_con_jugadores.groupBy('sha256_rec').agg(F.sum(F.when(F.coalesce(F.col('jugadores'), F.lit(0)) != 5, 1).otherwise(0)).alias('equipos_sin_cinco'), F.sum(F.when((F.coalesce(F.col('operadores'), F.lit(0)) != 5) | (F.coalesce(F.col('operadores_distintos'), F.lit(0)) != 5), 1).otherwise(0)).alias('equipos_operadores_invalidos'), F.sum(F.when((F.coalesce(F.col('nombres'), F.lit(0)) != 5) | (F.coalesce(F.col('nombres_distintos'), F.lit(0)) != 5), 1).otherwise(0)).alias('participaciones_invalidas'))
    referencias = jugadores.join(equipos.select('sha256_rec', F.col('indice_equipo').alias('teamIndex')), ['sha256_rec', 'teamIndex'], 'left_anti').groupBy('sha256_rec').count().withColumnRenamed('count', 'referencias_invalidas')

    ids = jugadores.where(F.col('source_player_id').isNotNull()).groupBy('sha256_rec', 'source_player_id').count().where(F.col('count') > 1).select('sha256_rec').distinct().withColumn('ids_repetidos', F.lit(True))

    # La advertencia temporal no determina la causa de los valores negativos.
    eventos_invalidos = eventos.where(F.col('tipo_id').isNull() | F.col('tipo').isNull() | (F.col('timeInSeconds') < 0) | (F.col('elapsedSeconds') < 0)).select('sha256_rec').distinct().withColumn('eventos_invalidos', F.lit(True))

    controles = rondas_base.join(resumen_equipos, 'sha256_rec', 'left').join(resumen_jugadores, 'sha256_rec', 'left').join(referencias, 'sha256_rec', 'left').join(ids, 'sha256_rec', 'left').join(eventos_invalidos, 'sha256_rec', 'left').join(hashes_conflictivos, 'sha256_rec', 'left')

    controles = controles.fillna({'numero_equipos': 0, 'ganadores': 0, 'perdedores': 0, 'ataques': 0, 'defensas': 0, 'marcadores_invalidos': 0, 'equipos_sin_cinco': 0, 'equipos_operadores_invalidos': 0, 'participaciones_invalidas': 0, 'referencias_invalidas': 0, 'ids_repetidos': False, 'eventos_invalidos': False, 'identidad_logica_conflictiva': False})

    identidad_valida = F.col('matchID').isNotNull() & (F.length(F.trim('matchID')) > 0) & F.col('roundNumber').isNotNull() & F.col('overtimeRoundNumber').isNotNull() & ~F.col('identidad_logica_conflictiva')

    # El marcador inicial y el final deben concordar con un ganador explícito.
    resultado_valido = identidad_valida & (F.col('numero_equipos') == 2) & (F.col('ganadores') == 1) & (F.col('perdedores') == 1) & (F.col('ataques') == 1) & (F.col('defensas') == 1) & (F.col('marcadores_invalidos') == 0)

    controles = controles.withColumn('apto_resultados', resultado_valido).withColumn('apto_composiciones', resultado_valido & (F.col('equipos_sin_cinco') == 0) & (F.col('equipos_operadores_invalidos') == 0) & (F.col('participaciones_invalidas') == 0) & (F.col('referencias_invalidas') == 0)).withColumn('apto_mapa_zona', resultado_valido & F.col('mapa_id').isNotNull() & F.col('site').isNotNull() & (F.length(F.trim('site')) > 0))

    # Las incidencias conservan la ronda aunque no sea apta para una métrica.
    reglas = [
        ('DQ-002', 'CRITICA', F.col('matchID').isNull() | (F.length(F.trim('matchID')) == 0)),
        ('DQ-003', 'CRITICA', F.col('roundNumber').isNull() | F.col('overtimeRoundNumber').isNull()),
        ('INC-006', 'CRITICA', F.col('identidad_logica_conflictiva')),
        ('DQ-004', 'CRITICA', F.col('numero_equipos') != 2),
        ('DQ-005', 'CRITICA', (F.col('numero_equipos') != 2) | (F.col('equipos_sin_cinco') > 0)),
        ('DQ-006', 'CRITICA', (F.col('ganadores') != 1) | (F.col('perdedores') != 1)),
        ('DQ-007', 'CRITICA', (F.col('numero_equipos') != 2) | (F.col('equipos_operadores_invalidos') > 0)),
        ('DQ-008', 'ADVERTENCIA', F.col('site').isNull() | (F.length(F.trim('site')) == 0)),
        ('DQ-009', 'ADVERTENCIA', F.col('cantidad_eventos').isNull() | (F.col('cantidad_eventos') <= 0)),
        ('DQ-010', 'ADVERTENCIA', F.col('ids_repetidos')),
        ('EVENTO_INCOHERENTE', 'ADVERTENCIA', F.col('eventos_invalidos')),
        ('DQ-011', 'CRITICA', F.col('marcadores_invalidos') > 0),
        ('ROLES_INVALIDOS', 'CRITICA', (F.col('ataques') != 1) | (F.col('defensas') != 1)),
        ('INTEGRIDAD_EQUIPO', 'CRITICA', F.col('referencias_invalidas') > 0),
        ('PARTICIPACION_NO_UNICA', 'CRITICA', F.col('participaciones_invalidas') > 0),
    ]

    incidencias = None
    for codigo, gravedad, condicion in reglas:
        actual = controles.where(condicion).select('sha256_rec', F.lit(codigo).alias('regla'), F.lit('ronda').alias('entidad'), F.lit(gravedad).alias('gravedad'))

        incidencias = actual if incidencias is None else incidencias.unionByName(actual)

    rondas = controles.select('sha256_rec', 'matchID', 'roundNumber', 'overtimeRoundNumber', 'timestamp', 'gameVersion', 'codeVersion', 'mapa_id', 'mapa', 'site', 'cantidad_eventos', 'identidad_logica_conflictiva', 'apto_resultados', 'apto_composiciones', 'apto_mapa_zona')
    
    # La agregación conserva los valores contradictorios y no presupone cobertura completa.
    partidas = consolidar_partidas(rondas)
    return {'metadatos_partida_replay': metadatos, 'partidas': partidas, 'rondas': rondas, 'equipos_ronda': equipos, 'jugadores_ronda': jugadores, 'eventos': eventos, 'incidencias_calidad': incidencias}


def consolidar_partidas(rondas):
    """Agrupa rondas por identificador de origen sin resolver contradicciones."""
    validas = rondas.where(
        F.col('matchID').isNotNull() & (F.length(F.trim('matchID')) > 0)
    )
    clave_ronda = F.when(
        F.col('roundNumber').isNotNull() & F.col('overtimeRoundNumber').isNotNull(),
        F.struct('roundNumber', 'overtimeRoundNumber'),
    )
    resumen = validas.groupBy('matchID').agg(
        F.count('*').alias('rondas_fisicas'),
        F.countDistinct(clave_ronda).alias('rondas_logicas_distintas'),
        F.min('roundNumber').alias('primera_ronda_observada'),
        F.max('roundNumber').alias('ultima_ronda_observada'),
        F.sort_array(F.collect_set('roundNumber')).alias('numeros_ronda_observados'),
        F.sort_array(F.collect_set('overtimeRoundNumber')).alias('prorrogas_observadas'),
        F.sum(F.when(F.col('overtimeRoundNumber').isNull(), 1).otherwise(0)).alias('rondas_sin_dato_prorroga'),
        F.sum(F.when(F.col('roundNumber').isNull(), 1).otherwise(0)).alias('rondas_sin_numero'),
        F.sum(F.when(F.col('identidad_logica_conflictiva'), 1).otherwise(0)).alias('rondas_con_colision'),
        F.sum(F.when(F.col('apto_resultados'), 1).otherwise(0)).alias('rondas_aptas_resultados'),
        F.sum(F.when(F.col('apto_composiciones'), 1).otherwise(0)).alias('rondas_aptas_composiciones'),
        F.sum(F.when(F.col('apto_mapa_zona'), 1).otherwise(0)).alias('rondas_aptas_mapa_zona'),
        F.sort_array(F.collect_set('mapa_id')).alias('mapas_id_observados'),
        F.sort_array(F.collect_set('mapa')).alias('mapas_observados'),
        F.sort_array(F.collect_set('gameVersion')).alias('versiones_juego_observadas'),
        F.sort_array(F.collect_set('codeVersion')).alias('versiones_codigo_observadas'),
        F.sum(F.when(F.col('mapa_id').isNull(), 1).otherwise(0)).alias('rondas_sin_mapa_id'),
        F.sum(F.when(F.col('mapa').isNull(), 1).otherwise(0)).alias('rondas_sin_mapa'),
    )
    return (resumen
        .withColumn('mapa_id', F.when((F.size('mapas_id_observados') == 1) & (F.col('rondas_sin_mapa_id') == 0), F.element_at('mapas_id_observados', 1)))
        .withColumn('mapa', F.when((F.size('mapas_observados') == 1) & (F.col('rondas_sin_mapa') == 0), F.element_at('mapas_observados', 1)))
        .withColumn('mapa_id_consistente', (F.size('mapas_id_observados') == 1) & (F.col('rondas_sin_mapa_id') == 0))
        .withColumn('mapa_consistente', (F.size('mapas_observados') == 1) & (F.col('rondas_sin_mapa') == 0))
        .withColumn('cobertura_completa_acreditada', F.lit(None).cast('boolean')))


