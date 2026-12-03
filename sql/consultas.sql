SELECT fonte, count(*) AS total FROM nasa.eventos GROUP BY fonte;
SELECT dia, fonte, total_eventos FROM nasa.atividade_diaria ORDER BY dia, fonte;
SELECT dia, kp_maximo FROM nasa.atividade_diaria WHERE fonte = 'GST' ORDER BY dia;
SELECT dia, velocidade_maxima FROM nasa.atividade_diaria WHERE fonte = 'CME' ORDER BY dia;
SELECT fonte, evento_id, count(*) AS total FROM nasa.eventos GROUP BY fonte, evento_id HAVING count(*) > 1;
