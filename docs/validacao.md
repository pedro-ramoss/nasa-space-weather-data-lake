# Checklist de validação

- [ ] Instalar dependências em Python 3.12 e Java 17.
- [ ] Executar pytest com PySpark instalado; nenhum teste ignorado.
- [ ] Executar coleta real de dois dias e registrar resumo.
- [ ] Confirmar objetos JSON e checkpoints no S3.
- [ ] Reexecutar o mesmo intervalo e verificar que não surgem novas chaves.
- [ ] Executar transformação e verificar Parquet Silver e Gold.
- [ ] Conferir rejeições e ausência de IDs duplicados na consulta SQL.
- [ ] Conferir agregações Gold contra Silver.
- [ ] Gerar dashboard e abrir HTML.
- [ ] Validar Lambda e agendamento, se ativados.
- [ ] Conferir custos e logs.
- [ ] Executar git status e git diff; confirmar ausência de .env e credenciais.
- [ ] Publicar apenas arquivos revisados e registrar evidências reais no README.

Para publicar: `git status`, `git diff`, `git add src tests docs sql scripts infra .github README.md requirements.txt .gitignore`, `git diff --cached`, `git commit -m "Complete space weather data pipeline"`, `git push origin main`.
