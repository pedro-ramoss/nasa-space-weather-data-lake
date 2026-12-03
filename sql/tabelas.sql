CREATE DATABASE IF NOT EXISTS nasa;
CREATE EXTERNAL TABLE IF NOT EXISTS nasa.eventos (
 fonte string, evento_id string, data_evento timestamp, classe string,
 data_coleta string, json_original string, velocidade double, kp double
) STORED AS PARQUET LOCATION 's3://SEU_BUCKET/silver/eventos/';
CREATE EXTERNAL TABLE IF NOT EXISTS nasa.atividade_diaria (
 dia date, fonte string, total_eventos bigint, velocidade_maxima double, kp_maximo double
) STORED AS PARQUET LOCATION 's3://SEU_BUCKET/gold/atividade_diaria/';
