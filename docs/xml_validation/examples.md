# Validação de XML SPS: como as aplicações usam

Como o Upload, o spsvalidator e o SciELO Tools chamam as validações, e a
comparação entre as abordagens. A forma recomendada está em
[guide.md](guide.md).

- [Como as aplicações usam](#como-as-aplicações-usam)
- [Comparação das abordagens](#comparação-das-abordagens)

## Como as aplicações usam

Trechos levantados em 2026-12-16.

### Upload (`scieloorg/scms-upload`, branch `rc-v4`, packtools 4.19.0)

`upload/tasks.py`:

```python
params = package.upload_validator.validation_params or {}
xml_data_checker = XMLDataChecker(package, journal, issue, params)
xml_data_checker.validate()
```

`upload/validation/xml_data_checker.py`:

```python
from packtools.sps.validation import xml_validator as packtools_xml_data_checker
from packtools.sps.validation.xml_node import with_file_lines

class XMLDataChecker:
    def __init__(self, package, journal, issue, params=None):
        ...
        self.xmltree = with_file_lines(package.xml_with_pre)
        self.params = {}
        self.params.update(params or {})
        self.params.update(self.get_journal_params())  # journal_data do cadastro

    def validate(self):
        ...
        for response in packtools_xml_data_checker.validate_xml_content(
            self.xmltree, self.params
        ):
            group = response["group"]
            results = response["items"]
            try:
                for index, result in enumerate(results):
                    if not result:
                        continue
                    self._handle_result(group, result, index)
            except Exception as exc:
                ...
                self._handle_exception({"group": group, "exception": exc, ...})

    def _handle_result(self, group, result, index):
        ...
        validation_result = report.ValidationResultClass(
            report=report,
            status=status_,
            message=result.get("message") or result.get("advice"),
            data=result,  # resultado inteiro
            ...
        )
```

### spsvalidator (`scieloorg/spsvalidator`, branch `main`, packtools 4.19.4)

`src/spsvalidator/app.py`:

```python
_PACKTOOLS_LOCALE_MAP = {"pt": "pt_BR", "en": "en", "es": "es"}

@app.before_request
def sync_packtools_locale():
    packtools_i18n.set_locale(_PACKTOOLS_LOCALE_MAP.get(str(get_locale()), "en"))
```

`src/spsvalidator/domain/validation.py`:

```python
from packtools.sps.validation.xml_node import with_file_lines
from packtools.sps.validation.xml_validator import get_validation_results

def validate_sps_xml_with_pre(xml_with_pre) -> dict:
    ...
    xmltree = with_file_lines(xml_with_pre)
    rules = {"journal_data": _extract_journal_data(xmltree)}  # extraído do próprio XML
    for result in get_validation_results(xmltree, rules):
        if not result:
            continue
        if result.get("response") == "exception":
            exceptions.append(result)
            continue
        if result.get("response") == "OK":
            continue
        rows.append({
            "package": package,
            "status": result.get("response"),
            "subject": result.get("group"),
            "message": result.get("message"),
            "advise": result.get("advice"),
            "data": dict(result),
        })
```

### SciELO Tools (`scieloorg/scielo-tools`, branch `main`, packtools 4.18.4)

`xml_manager/utils.py`:

```python
from packtools.sps.validation.xml_validator import get_validation_results
from packtools.sps.validation.xml_validator_rules import get_default_rules

def validate_zip(zip_path: str) -> tuple[list, list]:
    for xml_with_pre in XMLWithPre.create(path=zip_path):
        xmltree = xml_with_pre.xmltree                # sem with_file_lines
        rules = get_default_rules()
        rules["journal_data"] = _extract_journal_data(xmltree)  # extraído do próprio XML
        inline_rules = dict(rules.get("inline_formula_rules") or {})
        inline_rules["absent_error_level"] = None     # desliga validações no código
        rules["inline_formula_rules"] = inline_rules
        ...
        if article_doi_rules.get("skip_doi_check") and not rules.get("doi_api_get"):
            rules["doi_api_get"] = lambda doi_data: {"valid": True}
        for result in get_validation_results(xmltree, rules):
            ...
            rows.append({
                "group": group,
                "title": result.get("title"),
                ...
                "response": result.get("response"),
                "expected_value": result.get("expected_value"),
                "got_value": result.get("got_value"),
                "advice": result.get("advice"),       # sem message nem guide
            })
```

## Comparação das abordagens

| | Upload | spsvalidator | SciELO Tools |
|---|---|---|---|
| Função | `validate_xml_content` | `get_validation_results` | `get_validation_results` |
| `journal_data` | ✅ do cadastro do periódico | ❌ do próprio XML: as comparações com o periódico sempre passam | ❌ do próprio XML, como o spsvalidator |
| Níveis | ✅ por coleção (`validation_params`) | ✅ padrão do packtools | ⚠️ alterados no código (`absent_error_level = None`...) |
| Idioma (`set_locale`) | ❌ não chama: tudo em inglês | ✅ a cada requisição, no idioma da interface | ❌ não chama: tudo em inglês |
| Linha do arquivo (`with_file_lines`) | ✅ | ✅ | ❌ `line` conta a partir de `<article>` |
| Resultado guardado | ✅ inteiro (`data`): `guide` chega sem mudança | ⚠️ inteiro em `data`, mas o relatório só mostra `message`/`advise` | ❌ só colunas escolhidas: `guide` e `message` ficam de fora |
| Exceções | ✅ objeto e traceback | ⚠️ `str(e)` sem traceback | ⚠️ `str(e)` sem traceback |
| Resultados `OK` | ⚠️ gravados (relatório de informações) | ✅ descartados | ✅ descartados |
| Gravação | ⚠️ uma consulta e um `save()` por resultado | ✅ em memória | ✅ em memória (CSV) |
| Consulta do DOI no Crossref | conforme regras | conforme regras | ⚠️ substituída por `{"valid": True}` |

Para mostrar `guide` ao usuário:

- **Upload:** chamar `set_locale` dentro da tarefa e exibir `data["guide"]` no
  relatório.
- **spsvalidator:** exibir `row["data"]["guide"]` (o idioma já está certo).
- **SciELO Tools:** acrescentar `message` e `guide` a `FIELDNAMES` e às linhas,
  e chamar `set_locale`.
