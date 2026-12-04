import json
from botocore.exceptions import ClientError, BotoCoreError
import os
from pathlib import Path
from tempfile import NamedTemporaryFile


class Local:
    def __init__(self, raiz):
        self.raiz = Path(raiz)

    def gravar(self, chave, dados):
        destino = self.raiz / chave
        destino.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=destino.parent, delete=False) as arquivo:
            temporario = arquivo.name
            try:
                arquivo.write(dados)
                arquivo.close()
                os.replace(temporario, destino)
            finally:
                Path(temporario).unlink(missing_ok=True)

    def ler(self, chave):
        return (self.raiz / chave).read_bytes()

    def listar(self, prefixo):
        return sorted(str(p.relative_to(self.raiz)) for p in (self.raiz / prefixo).rglob('*') if p.is_file())


class S3:
    def __init__(self, bucket, cliente=None):
        if cliente is None:
            import boto3
            cliente = boto3.client('s3')
        self.bucket = bucket
        self.cliente = cliente

    def gravar(self, chave, dados):
        try:
            self.cliente.put_object(Bucket=self.bucket, Key=chave, Body=dados)
        except (ClientError, BotoCoreError) as exc:
            raise OSError(f'Falha S3: {chave}') from exc

    def ler(self, chave):
        try:
            return self.cliente.get_object(Bucket=self.bucket, Key=chave)['Body'].read()
        except self.cliente.exceptions.NoSuchKey as exc:
            raise FileNotFoundError(chave) from exc
        except (ClientError, BotoCoreError) as exc:
            raise OSError(f'Falha S3: {chave}') from exc

    def listar(self, prefixo):
        paginas = self.cliente.get_paginator('list_objects_v2').paginate(Bucket=self.bucket, Prefix=prefixo)
        return sorted(item['Key'] for pagina in paginas for item in pagina.get('Contents', []))


def gravar_json(storage, chave, dados):
    storage.gravar(chave, json.dumps(dados, ensure_ascii=False, allow_nan=False).encode())


def ler_json(storage, chave):
    return json.loads(storage.ler(chave))
