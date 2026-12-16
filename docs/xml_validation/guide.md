# Validação de XML SPS: como usar

Este guia mostra como chamar as validações de `packtools.sps.validation` numa
aplicação e como ler o resultado, inclusive a chave `guide`. Como as
aplicações da SciELO fazem isso hoje, e a comparação entre elas, está em
[examples.md](examples.md).

- [Uso recomendado](#uso-recomendado)
- [O resultado](#o-resultado)
- [A chave `guide`](#a-chave-guide)

## Uso recomendado

É a forma usada pelo Upload, acrescida de `set_locale` (veja
[examples.md](examples.md)):

```python
from packtools.sps import i18n
from packtools.sps.pid_provider.xml_sps_lib import XMLWithPre
from packtools.sps.validation import xml_validator
from packtools.sps.validation.xml_node import with_file_lines

# 1. idioma de message, advice e guide: "pt_BR", "es" ou "en" (padrão)
i18n.set_locale("pt_BR")

for xml_with_pre in XMLWithPre.create(path="pacote.zip"):
    # 2. linhas contadas desde o início do arquivo (inclui <?xml?> e <!DOCTYPE>)
    xmltree = with_file_lines(xml_with_pre)

    # 3. dados do periódico vindos do cadastro, nunca do próprio XML
    params = {
        "journal_data": {
            "license_code": "by",
            "abbrev_journal_title": "Braz. J. Example",
            "publisher_name_list": ["Sociedade Exemplo"],
            "toc_sections": {"pt": ["Artigos"], "en": ["Articles"]},
            "issues": [{"volume": "10", "number": "2", "supplement": None}],
        },
        # níveis próprios da coleção, se houver (veja "Regras" abaixo)
    }

    # 4. resultados agrupados; uma exceção num grupo não interrompe os demais
    for group in xml_validator.validate_xml_content(xmltree, params):
        try:
            for result in group["items"]:
                if not result:
                    continue
                guardar(group["group"], result)   # guarde o dicionário inteiro
        except Exception as exc:
            registrar_excecao(group["group"], exc)  # exceção e traceback originais
```

1. **`set_locale` antes de validar.** `message`, `advice` e `guide` já saem
   traduzidos; não há tradução depois. Numa aplicação web, chame a cada
   requisição. Numa tarefa assíncrona (Celery), chame dentro da tarefa, com o
   idioma do usuário ou da coleção.
2. **`with_file_lines`**, para que `line` e o "Linha N:" da mensagem sejam a
   linha do arquivo.
3. **`journal_data` do cadastro.** As validações que comparam o XML com o
   periódico (licença, título abreviado, editora, seções, fascículo) só
   funcionam com dados de fora do XML. Extraídos do próprio XML, elas sempre
   passam. Sem `journal_data`, essas validações não geram resultado.
4. **`validate_xml_content`** devolve um gerador por grupo. Se uma validação
   falhar, a aplicação recebe a exceção com o traceback.
   `get_validation_results` também funciona, mas transforma a exceção num item
   `{"response": "exception", "error": str(e)}`, sem o traceback.
5. **Guarde o dicionário inteiro.** Chaves novas, como `guide`, chegam sem
   mudança na aplicação.

Os resultados de nível não reportado (hoje `IGNORED`) já vêm filtrados
(`error_level_rules.unreported_error_levels`).

### Saída

Para este XML (`artigo.xml`), com `journal_data = {"license_code": "by"}`:

```xml
<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE article PUBLIC "-//NLM//DTD JATS (Z39.96) Journal Publishing DTD v1.3 20210610//EN" "JATS-journalpublishing1-3.dtd">
<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="research-article" dtd-version="1.3" specific-use="sps-1.10" xml:lang="pt">
<front>
<article-meta>
<article-id pub-id-type="doi">10.1590/1234-5678.ação.2025</article-id>
<permissions>
<license license-type="open-access" xlink:href="https://creativecommons.org/licenses/by-nc/4.0/" xml:lang="pt">
<license-p>Licença CC-BY-NC</license-p>
</license>
</permissions>
</article-meta>
</front>
</article>
```

dois dos resultados, com `set_locale("pt_BR")`:

```json
{
    "title": "DOI format",
    "parent": "article",
    "parent_id": null,
    "parent_article_type": "research-article",
    "parent_lang": "pt",
    "item": "article-id",
    "sub_item": null,
    "validation_type": "format",
    "response": "CRITICAL",
    "error_level": "CRITICAL",
    "expected_value": "10.XXXX/suffix (suffix with only letters, digits and - . _ ; : ( ) /)",
    "got_value": "10.1590/1234-5678.ação.2025",
    "message": "Linha 6: O conteúdo \"10.1590/1234-5678.ação.2025\" de <article-id pub-id-type=\"doi\"> não segue o formato 10.XXXX/suffix (suffix with only letters, digits and - . _ ; : ( ) /)",
    "advice": "Corrija \"10.1590/1234-5678.ação.2025\" seguindo o formato 10.XXXX/suffix (suffix with only letters, digits and - . _ ; : ( ) /). Exemplo: 10.1590/0103-5053.20140192",
    "guide": "O SPS restringe o sufixo do DOI a letras sem acento, algarismos e alguns sinais de pontuação (veja o formato esperado na mensagem). Letras acentuadas, espaços e outros caracteres podem impedir o registro ou a resolução do DOI: o link não funciona, e o documento fica sem endereço permanente. (SciELO Publishing Schema 1.10: <article-id>; Critérios SciELO Brasil 2024-09: 5.2.9.2)"
    "xpath": "/article/front/article-meta/article-id",
    "line": 6,
    "xml": "<article-id pub-id-type=\"doi\">",
    "related": []
}
```

```json
{
    "title": "license code",
    "parent": "article",
    "parent_id": null,
    "parent_article_type": "research-article",
    "parent_lang": "pt",
    "item": "license",
    "sub_item": "@xlink:href",
    "validation_type": "match",
    "response": "CRITICAL",
    "error_level": "CRITICAL",
    "expected_value": "by",
    "got_value": "by-nc",
    "message": "Linha 8: O endereço \"https://creativecommons.org/licenses/by-nc/4.0/\" de <license license-type=\"open-access\" xlink:href=\"https://creativecommons.org/licenses/by-nc/4.0/\" xml:lang=\"pt\"> indica a licença \"by-nc\", mas a licença do periódico é \"by\"",
    "advice": "Verifique qual licença se aplica ao documento. Se for a licença do periódico, substitua o endereço por https://creativecommons.org/licenses/by/4.0/",
    "guide": "O código da licença em @xlink:href (by, by-nc...) deve ser o da licença adotada pelo periódico. Uma licença diferente gera condições de reúso diferentes entre documentos do mesmo periódico. Na coleção SciELO Brasil, os Critérios exigem CC-BY (ou CC0, quando os autores pedem), portanto a própria licença do periódico deve ser uma delas. (SciELO Publishing Schema 1.10: <permissions>; Critérios SciELO Brasil 2024-09: 2.3, 5.2.6.4.5, 5.2.10.1)"
    "xpath": "/article/front/article-meta/permissions/license",
    "line": 8,
    "xml": "<license license-type=\"open-access\" xlink:href=\"https://creativecommons.org/licenses/by-nc/4.0/\" xml:lang=\"pt\">",
    "related": []
}
```

O mesmo resultado de licença em outros idiomas (só `message`, `advice` e
`guide`):

```json
{
    "message": "Línea 8: La dirección \"https://creativecommons.org/licenses/by-nc/4.0/\" de <license ...> indica la licencia \"by-nc\", pero la licencia de la revista es \"by\"",
    "advice": "Verifique qué licencia se aplica al documento. Si es la licencia de la revista, sustituya la dirección por https://creativecommons.org/licenses/by/4.0/",
    "guide": "El código de la licencia en @xlink:href (by, by-nc...) debe ser el de la licencia adoptada por la revista. [...] (SciELO Publishing Schema 1.10: <permissions>; Criterios SciELO Brasil 2024-09: 2.3, 5.2.6.4.5, 5.2.10.1)"
}
```

```json
{
    "message": "Line 8: The address \"https://creativecommons.org/licenses/by-nc/4.0/\" of <license ...> indicates the license \"by-nc\", but the journal license is \"by\"",
    "advice": "Check which license applies to the document. If it is the journal license, replace the address with https://creativecommons.org/licenses/by/4.0/",
    "guide": "The license code in @xlink:href (by, by-nc...) must be the code of the license adopted by the journal. [...] (SciELO Publishing Schema 1.10: <permissions>; SciELO Brazil Criteria 2024-09: 2.3, 5.2.6.4.5, 5.2.10.1)"
}
```

## O resultado

| Chave | Conteúdo |
|---|---|
| `title`, `item`, `sub_item`, `validation_type` | identificam a verificação |
| `response` | `OK` ou o nível do problema (`INFO`, `WARNING`, `ERROR`, `CRITICAL`) |
| `error_level` | o nível configurado, mesmo quando `response` é `OK` |
| `parent`, `parent_id`, `parent_article_type`, `parent_lang` | o documento (`<article>`, `<sub-article>`, `<response>`) a que o nó pertence |
| `expected_value`, `got_value` | valor esperado e valor encontrado |
| `message` | o problema, começando pela linha, no idioma ativo |
| `advice` | como corrigir, no idioma ativo; `None` nos `OK` |
| `guide` | por que a regra importa e o que se perde se ela for descumprida, com as fontes, no idioma ativo; `None` nos `OK` e nas regras ainda sem texto |
| `xpath`, `line`, `xml` | o nó com problema: caminho, linha e marca de abertura |
| `related` | lista de `{"xpath", "line", "xml"}` dos outros nós envolvidos |

`validate_xml_content` devolve `{"group": ..., "items": ...}`;
`get_validation_results` devolve os itens um a um, com a chave `group`.

## A chave `guide`

- Explica ao usuário por que corrigir: o que o dado garante e o que se perde
  quando falta ou está errado (indexação, DOI, citações, acesso aberto...).
- Vem do SciELO Publishing Schema 1.10 e dos Critérios SciELO Brasil
  (2024-09) e termina com as fontes.
- É `None` nos resultados `OK` e nas regras que ainda não têm texto. Os textos
  são escritos um grupo de regras por vez; hoje: `permissions_rules`,
  `license_rules` e `article_doi_rules`.
- Fora de um resultado:

  ```python
  from packtools.sps.validation_guide.rendering import guide, sources

  guide("permissions", "license_presence")

  # fontes da regra, com o link no idioma ativo (pt_BR -> pt; senão, en)
  sources("permissions", "license_presence")
  # [{"name": "sps", "version": "1.10", "label": "SciELO Publishing Schema",
  #   "reference": ["<permissions>"], "url": "https://docs.google.com/..."},
  #  {"name": "criteria", "version": "2024-09", "label": "Critérios SciELO Brasil",
  #   "reference": ["2.3", "5.2.9.1", "5.2.10.1"], "url": "https://www.scielo.br/..."}]
  ```

Sugestão de exibição: `message` e `advice` na linha do erro; `guide` num
"Por que corrigir?" que o usuário abre quando quiser.

### Regras

Os níveis ficam em `packtools/sps/validation_rules/*_rules.json`. Uma regra com
texto é um objeto:

```json
"license_presence": {
    "error_level": "CRITICAL",
    "guide": "The Creative Commons license in <license> is mandatory. [...]",
    "sources": [
        {"name": "sps", "version": "1.10", "reference": ["<permissions>"]},
        {"name": "criteria", "version": "2024-09", "reference": ["2.3", "5.2.9.1", "5.2.10.1"]}
    ]
}
```

A aplicação continua passando e recebendo o formato antigo
(`"license_presence_error_level": "CRITICAL"`). `validate_xml_content` também
aceita o formato novo nas regras recebidas. As traduções de `guide` ficam em
`packtools/sps/validation_guide/locale`; para mudar um texto, veja os alvos
`guide_*` do `Makefile`.
