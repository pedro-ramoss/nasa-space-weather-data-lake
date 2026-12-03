import json
from pathlib import Path
from tempfile import TemporaryDirectory


def transformar(storage):
    from pyspark.sql import SparkSession, functions as F, Window
    from pyspark.sql.types import StructType, StructField, StringType, DoubleType

    spark = SparkSession.builder.master('local[2]').appName('NASA Space Weather').config('spark.sql.session.timeZone', 'UTC').getOrCreate()
    schema = StructType([StructField(n, StringType()) for n in ['fonte', 'evento_id', 'data_evento', 'classe', 'data_coleta', 'json_original']] + [StructField('velocidade', DoubleType()), StructField('kp', DoubleType())])
    campos = {'FLR': ('flrID', 'beginTime'), 'CME': ('activityID', 'startTime'), 'GST': ('gstID', 'startTime')}
    registros = []
    rejeitados = []
    try:
        for chave in storage.listar('bronze/'):
            if not chave.endswith('.json'):
                continue
            _, fonte, nome = chave.split('/')
            id_campo, tempo_campo = campos[fonte]
            for evento in json.loads(storage.ler(chave)):
                if not evento.get(id_campo) or not evento.get(tempo_campo):
                    rejeitados.append({'chave': chave, 'evento': evento})
                    continue
                analises = evento.get('cmeAnalyses') or []
                velocidades = [a['speed'] for a in analises if a.get('isMostAccurate') and isinstance(a.get('speed'), (int, float))]
                indices = [a['kpIndex'] for a in evento.get('allKpIndex') or [] if isinstance(a.get('kpIndex'), (int, float))]
                registros.append((fonte, evento[id_campo], evento[tempo_campo], evento.get('classType'), nome[:-5], json.dumps(evento, sort_keys=True), float(max(velocidades)) if velocidades else None, float(max(indices)) if indices else None))
        df = spark.createDataFrame(registros, schema).withColumn('data_evento', F.try_to_timestamp('data_evento', F.lit("yyyy-MM-dd'T'HH:mm[:ss][.SSS]X")))
        invalidos = df.filter(F.col('data_evento').isNull())
        rejeitados.extend({'evento': json.loads(r.json_original)} for r in invalidos.select('json_original').collect())
        ordem = Window.partitionBy('fonte', 'evento_id').orderBy(F.desc('data_coleta'), F.desc('json_original'))
        silver = df.filter(F.col('data_evento').isNotNull()).withColumn('ordem', F.row_number().over(ordem)).filter('ordem = 1').drop('ordem')
        gold = silver.groupBy(F.to_date('data_evento').alias('dia'), 'fonte').agg(F.count('*').alias('total_eventos'), F.max('velocidade').alias('velocidade_maxima'), F.max('kp').alias('kp_maximo'))
        with TemporaryDirectory() as pasta:
            for camada, tabela, dados in [('silver', 'eventos', silver), ('gold', 'atividade_diaria', gold)]:
                destino = Path(pasta) / camada
                dados.coalesce(1).write.mode('overwrite').parquet(str(destino))
                arquivo = next(destino.glob('*.parquet'))
                storage.gravar(f'{camada}/{tabela}/dados.parquet', arquivo.read_bytes())
        storage.gravar('qualidade/rejeitados.json', json.dumps(rejeitados).encode())
        return {'eventos': silver.count(), 'rejeitados': len(rejeitados)}
    finally:
        spark.stop()
