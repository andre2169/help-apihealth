# Auditoria de requirements.txt - 2026-12-15

Este documento preserva o baseline anterior de 44 avisos. A validacao apos os
pins aprovados esta registrada na secao "Pos-correcao", ao final, sem apagar
os IDs e as recomendacoes historicas.

## Escopo e reproducao do baseline

- Ferramenta: pip-audit 2.10.1; fonte de vulnerabilidades: PyPI (padrao).
- Entrada: requirements.txt, manifesto com versoes fixadas. Nao e um lockfile com hashes.
- SHA-256 da entrada: `33FD9DF0A34F835A6C0166B2A8BDB1A4F8C278788FD2D6AECEE29BF3C65CE83F`.
- `-r` selecionou apenas os pacotes do manifesto, nao todo o ambiente .venv.
- `--no-deps --disable-pip` impediram resolucao/instalacao de dependencias; transitivas so entram se estiverem listadas.
- Timeout de socket: 15 segundos; processo limitado a 180 segundos.
- Nenhuma versao instalada, requirements, .env ou banco existente foi alterado.
- Resultado: 31 pacotes consultados; 44 registros de vulnerabilidades em 2 pacotes; exit code 1.
- Aliases identificam o mesmo aviso, nao sao somados como avisos adicionais.
- Os avisos nao constituem prova de explorabilidade nesta aplicacao; exploits nao foram executados.

```powershell
.\.venv\Scripts\python.exe -m pip_audit -r requirements.txt --no-deps --disable-pip --timeout 15 --format json --desc off --aliases on
```

## Resultado exato por pacote e aviso

### dnspython 2.8.0

2 registros retornados.

| ID retornado | Aliases retornados | Versoes corrigidas informadas |
| --- | --- | --- |
| `CVE-2026-114605` | [GHSA-45c3-73f7-pv4m](https://github.com/advisories/GHSA-45c3-73f7-pv4m) | `2.9.0` |
| `CVE-2026-128089` | [GHSA-vvf4-9x63-8xvv](https://github.com/advisories/GHSA-vvf4-9x63-8xvv) | `2.9.2` |

### pillow 12.3.0

42 registros retornados.

| ID retornado | Aliases retornados | Versoes corrigidas informadas |
| --- | --- | --- |
| `PYSEC-2026-4327` | [GHSA-4558-3h8r-v8xp](https://github.com/advisories/GHSA-4558-3h8r-v8xp), `CVE-2026-112394` | `13.0.0` |
| `PYSEC-2026-4328` | [GHSA-4rr5-89j8-mwwm](https://github.com/advisories/GHSA-4rr5-89j8-mwwm), `CVE-2026-112396` | `13.0.0` |
| `PYSEC-2026-4326` | `CVE-2026-112392`, [GHSA-27h8-gf7j-v5hc](https://github.com/advisories/GHSA-27h8-gf7j-v5hc) | `13.0.0` |
| `PYSEC-2026-4339` | `CVE-2026-96639`, [GHSA-v9pv-5gc8-w2m6](https://github.com/advisories/GHSA-v9pv-5gc8-w2m6) | `13.0.0` |
| `PYSEC-2026-4340` | [GHSA-4rm8-3hmm-39fg](https://github.com/advisories/GHSA-4rm8-3hmm-39fg), `CVE-2026-96641` | `13.0.0` |
| `PYSEC-2026-4343` | `CVE-2026-96644`, [GHSA-9v9v-9qvf-h2hj](https://github.com/advisories/GHSA-9v9v-9qvf-h2hj) | `13.0.0` |
| `PYSEC-2026-4334` | `CVE-2026-112896`, [GHSA-pchr-8j38-3x4p](https://github.com/advisories/GHSA-pchr-8j38-3x4p) | `13.0.0` |
| `PYSEC-2026-4337` | [GHSA-p8hx-v2p6-rp84](https://github.com/advisories/GHSA-p8hx-v2p6-rp84), `CVE-2026-96636` | `13.0.0` |
| `PYSEC-2026-4341` | [GHSA-3j72-p6qg-6xp7](https://github.com/advisories/GHSA-3j72-p6qg-6xp7), `CVE-2026-96642` | `13.0.0` |
| `PYSEC-2026-4330` | [GHSA-5x8w-8jj5-q52h](https://github.com/advisories/GHSA-5x8w-8jj5-q52h), `CVE-2026-112398` | `13.0.0` |
| `PYSEC-2026-4338` | [GHSA-g842-9rc4-69pw](https://github.com/advisories/GHSA-g842-9rc4-69pw), `CVE-2026-96637` | `13.0.0` |
| `PYSEC-2026-4335` | `CVE-2026-112901`, [GHSA-xgh8-jp6q-p5x8](https://github.com/advisories/GHSA-xgh8-jp6q-p5x8) | `13.0.0` |
| `PYSEC-2026-4336` | [GHSA-654x-cwwv-5j9c](https://github.com/advisories/GHSA-654x-cwwv-5j9c), `CVE-2026-114501` | `13.0.0` |
| `PYSEC-2026-4331` | `CVE-2026-112402`, [GHSA-7mwm-ghpf-9vrm](https://github.com/advisories/GHSA-7mwm-ghpf-9vrm) | `13.0.0` |
| `PYSEC-2026-4332` | `CVE-2026-112403`, [GHSA-8g5g-8vmr-9782](https://github.com/advisories/GHSA-8g5g-8vmr-9782) | `13.0.0` |
| `PYSEC-2026-4329` | `CVE-2026-112397`, [GHSA-58r4-6rv3-gfh8](https://github.com/advisories/GHSA-58r4-6rv3-gfh8) | `13.0.0` |
| `PYSEC-2026-4333` | [GHSA-cp9v-662q-vvx9](https://github.com/advisories/GHSA-cp9v-662q-vvx9), `CVE-2026-112405` | `13.0.0` |
| `PYSEC-2026-4342` | `CVE-2026-96643`, [GHSA-g4qv-2jxx-769h](https://github.com/advisories/GHSA-g4qv-2jxx-769h) | `13.0.0` |
| `PYSEC-2026-4363` | `CVE-2026-112902`, [GHSA-xvh5-g6gv-559v](https://github.com/advisories/GHSA-xvh5-g6gv-559v) | `13.0.0` |
| `CVE-2026-112895` | [GHSA-p4wg-p73j-c528](https://github.com/advisories/GHSA-p4wg-p73j-c528) | `13.0.0` |
| `CVE-2026-112400` | [GHSA-65qm-jvmh-6pqg](https://github.com/advisories/GHSA-65qm-jvmh-6pqg) | `13.0.0` |
| `CVE-2026-112897` | [GHSA-q45j-58j2-45rg](https://github.com/advisories/GHSA-q45j-58j2-45rg) | `13.0.0` |
| `CVE-2026-112395` | [GHSA-462x-pgg6-55fp](https://github.com/advisories/GHSA-462x-pgg6-55fp) | `13.0.0` |
| `CVE-2026-112404` | [GHSA-c6hw-5grf-ff96](https://github.com/advisories/GHSA-c6hw-5grf-ff96) | `13.0.0` |
| `CVE-2026-112899` | [GHSA-vx6w-vv9f-6gvg](https://github.com/advisories/GHSA-vx6w-vv9f-6gvg) | `13.0.0` |
| `CVE-2026-112900` | [GHSA-w889-685w-c8fh](https://github.com/advisories/GHSA-w889-685w-c8fh) | `13.0.0` |
| `CVE-2026-112893` | [GHSA-j4m9-6w36-pw47](https://github.com/advisories/GHSA-j4m9-6w36-pw47) | `13.0.0` |
| `CVE-2026-112891` | [GHSA-fc9g-5qg7-mf45](https://github.com/advisories/GHSA-fc9g-5qg7-mf45) | `13.0.0` |
| `CVE-2026-112390` | [GHSA-22hg-r758-rrw9](https://github.com/advisories/GHSA-22hg-r758-rrw9) | `13.0.0` |
| `CVE-2026-112401` | [GHSA-74r2-7ff9-mjj2](https://github.com/advisories/GHSA-74r2-7ff9-mjj2) | `13.0.0` |
| `CVE-2026-112391` | [GHSA-254f-3936-288h](https://github.com/advisories/GHSA-254f-3936-288h) | `13.0.0` |
| `CVE-2026-112894` | [GHSA-jg86-v3jv-hrpm](https://github.com/advisories/GHSA-jg86-v3jv-hrpm) | `13.0.0` |
| `CVE-2026-112406` | [GHSA-f2g6-542v-9j58](https://github.com/advisories/GHSA-f2g6-542v-9j58) | `13.0.0` |
| `CVE-2026-112399` | [GHSA-5xm2-6676-qcp9](https://github.com/advisories/GHSA-5xm2-6676-qcp9) | `13.0.0` |
| `CVE-2026-112892` | [GHSA-gg2r-wvfm-q9rx](https://github.com/advisories/GHSA-gg2r-wvfm-q9rx) | `13.0.0` |
| `CVE-2026-112393` | [GHSA-332p-7hrc-92wf](https://github.com/advisories/GHSA-332p-7hrc-92wf) | `13.0.0` |
| `CVE-2026-96638` | [GHSA-24rc-8hj2-v98c](https://github.com/advisories/GHSA-24rc-8hj2-v98c) | `13.0.0` |
| `CVE-2026-96640` | [GHSA-mrfp-p49p-3hf2](https://github.com/advisories/GHSA-mrfp-p49p-3hf2) | `13.0.0` |
| `CVE-2026-96778` | [GHSA-g7cr-3p24-7wf7](https://github.com/advisories/GHSA-g7cr-3p24-7wf7) | `13.0.0` |
| `GHSA-78g4-xqwv-q3g8` | (nenhum) | `13.0.0` |
| `CVE-2026-128067` | [GHSA-xcvg-w56q-r89m](https://github.com/advisories/GHSA-xcvg-w56q-r89m) | `13.0.0` |
| `CVE-2026-128066` | [GHSA-wqgw-9xfh-qf2g](https://github.com/advisories/GHSA-wqgw-9xfh-qf2g) | `13.0.0` |

## Pacotes sem avisos nesta consulta

| Pacote | Versao |
| --- | --- |
| alembic | 1.17.2 |
| bcrypt | 4.0.1 |
| email-validator | 2.3.0 |
| fastapi | 0.139.2 |
| passlib | 1.7.4 |
| pyjwt | 2.15.1 |
| pydantic | 2.12.5 |
| pydantic-settings | 2.14.2 |
| psycopg2-binary | 2.9.11 |
| python-dotenv | 1.2.2 |
| reportlab | 4.5.1 |
| sqlalchemy | 2.0.45 |
| starlette | 1.3.1 |
| uvicorn | 0.40.0 |
| redis | 5.2.1 |
| annotated-doc | 0.0.4 |
| annotated-types | 0.7.0 |
| anyio | 4.14.2 |
| charset-normalizer | 3.4.9 |
| click | 8.3.3 |
| colorama | 0.4.6 |
| greenlet | 3.3.0 |
| h11 | 0.16.0 |
| idna | 3.20 |
| mako | 1.3.12 |
| markupsafe | 3.0.3 |
| pydantic-core | 2.41.5 |
| typing-inspection | 0.4.2 |
| typing-extensions | 4.15.0 |

## Remediacao proposta, sem aplicar alteracoes

- dnspython: candidato de menor impacto `2.9.2`, ainda na serie 2.x e cobrindo os dois avisos. A serie 2.9 exige Python >=3.11; o ambiente observado usa 3.11.9 e o README indica 3.11/3.12. Validar cadastro/validacao de email e DNS em ambiente isolado antes de trocar o pin.
- Pillow: todos os 42 registros indicam `13.0.0`; esta consulta nao oferece correcao 12.x. Nao e correto prometer remediacao completa sem mudanca de major: Pillow 13 remove APIs e suporte ao Python 3.10.
- Metadados locais: email-validator 2.3.0 permite `dnspython>=2.0.0`; ReportLab 4.5.1 permite `pillow>=9.0.0`. Assim, os candidatos nao conflitam com essas restricoes declaradas, mas isso nao comprova compatibilidade de execucao.
- A API nao importa PIL diretamente; Pillow e necessario por ReportLab. Remover somente o pin de Pillow nao elimina a dependencia. Priorizar teste isolado com Python >=3.11, PDF/ReportLab, imagens e suite completa antes de aprovar o upgrade para 13.
- Nao usar `--fix`, ignorar avisos ou alterar dependencias de producao sem aprovacao. Nao foi aplicado nenhum upgrade nesta tarefa.

Fontes oficiais para requisitos e mudancas de compatibilidade:
- [dnspython 2.9.x](https://dnspython.readthedocs.io/en/stable/whatsnew.html)
- [Pillow 13.0.0](https://pillow.readthedocs.io/en/stable/releasenotes/13.0.0.html)
- [Politica de versoes e backports de Pillow](https://pillow.readthedocs.io/en/stable/releasenotes/index.html)

## Pos-correcao aprovada - 2026-12-15

O parent atualizou os pins para `dnspython==2.9.2` e `Pillow==13.0.0`.
Pillow mudou de major; a aprovacao nao foi tratada como upgrade automaticamente
compativel. A validacao abaixo usa um ambiente novo, sem alterar a .venv antiga,
arquivos .env, bancos do usuario, backups ou ZIPs existentes.

- Ambiente: `C:\Users\CLIENTE\AppData\Local\Temp\helphealth-security-5626e19eeafe496cac6a99e40baf0b7a`.
- Python: 3.11.9, Windows x64.
- Instalacao: `python -m pip install --disable-pip-version-check --timeout 30 --retries 1 -r requirements-dev.txt`, concluida com codigo 0.
- Versoes confirmadas: dnspython 2.9.2, Pillow 13.0.0, ReportLab 4.5.1, email-validator 2.3.0, pytest 9.2.0, httpx2 2.18.1, pip-audit 2.10.1.
- SHA-256 atual de requirements.txt: `C58014FE5A0FCAAF2E47C20845EB483E79DB2C318AB67B33E5C4CDD1207EB198`.
- SHA-256 de requirements-dev.txt: `027C08E3F23467A9F5AE04A918ADD6217661C7BD6E6FA7F7826B4B2CB6AC6D62`.
- `python -m pip check`: codigo 0, `No broken requirements found.`
- Testes dirigidos: `python -m pytest tests/test_dependency_compatibility.py tests/test_email_verification_resend.py -o addopts= -q --tb=short`: 17 passaram em 17.85s.
- Inclui PNG gerado/decodificado em memoria por Pillow e embutido em PDF pelo canvas de ReportLab; MX e NXDOMAIN com resolver falso offline; cadastro e reenvio/expiracao de confirmacao de email.
- Suite completa no ambiente novo: `python -m pytest -o addopts= -q --tb=short`, codigo 0; **324 passaram, 1 aviso em 344.04s (5min44s)**.
- Contagem: 306 casos anteriores + 14 de reenvio de email + 3 de compatibilidade + 1 de DDL PostgreSQL offline adicionado pelo parent = 324.
- Inclui os dois testes de migracao: SQLite temporario desde `j0k1l2m3n4o5` e DDL PostgreSQL sem conexao a banco.
- Reproducao dirigida da ordem migracao -> email -> compatibilidade: 19 passaram em 14.36s. A captura de logs foi isolada no teste com `monkeypatch` de `logger.disabled=False`, `logger.propagate=True` e `caplog` em WARNING; nenhuma configuracao de logging de producao foi alterada.
- Aviso nao bloqueante: plugin AnyIO importa `CallSpec2`, que sera removido no pytest 10. O manifesto ja restringe pytest a `<10`; nao e aviso de vulnerabilidade.

Auditoria pos-correcao executada com o Python do ambiente temporario:

```powershell
python -m pip_audit -r requirements-dev.txt --timeout 15 --format json --desc off --aliases on --progress-spinner off
```

- Limite total do processo: 180 segundos. A execucao terminou dentro do limite.
- Resultado: 64 pacotes resolvidos, zero registros de vulnerabilidade, codigo 0: `No known vulnerabilities found`.
- Sem `--fix`, `--ignore-vuln`, `--no-deps` ou `--disable-pip`: este scan resolveu tambem as dependencias de desenvolvimento e suas transitivas.
- Nao e um scan indiscriminado do ambiente nem de lockfile; a entrada foi requirements-dev.txt, que inclui requirements.txt e faixas de ferramentas de desenvolvimento.
- Os 44 avisos do baseline deixam de ocorrer com os pins aprovados. Isso nao elimina a necessidade de novas auditorias e testes em futuras atualizacoes.
- O ambiente temporario foi mantido para reproducao. Esta validacao nao iniciou servidor e nao usou bancos do usuario; a suite utiliza bancos temporarios definidos em tests/conftest.py.

