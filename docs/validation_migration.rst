Validações: guia de migração
============================

A partir desta versão, as validações de ``packtools.sps.validation`` percorrem
diretamente a árvore XML, sem ``packtools.sps.models``. Cada resultado aponta
o nó com problema, a linha do XML e os nós relacionados, e traz a descrição do
problema e a orientação de correção em linguagem simples (inglês, português e
espanhol).

Este guia é para quem usa as validações em outras aplicações (ex.: scms-upload)
e lista o que muda no resultado, na configuração e na API.


O que não muda
--------------

- Os pontos de entrada: ``xml_validator.get_validation_results(xmltree,
  params)``, ``xml_validator.validate_xml_content(xmltree, rules)``, as
  funções ``xml_validations.validate_*`` e as classes ``XML*Validation`` /
  ``Article*Validation`` usadas por elas (construção e ``.validate()``).
- Todas as chaves do resultado: ``title``, ``parent``, ``parent_id``,
  ``parent_article_type``, ``parent_lang``, ``item``, ``sub_item``,
  ``validation_type``, ``response``, ``expected_value``, ``got_value``,
  ``message``, ``msg_text``, ``msg_params``, ``advice``, ``adv_text``,
  ``adv_params``, ``data``.
- Os níveis de erro (``OK``, ``INFO``, ``WARNING``, ``ERROR``, ``CRITICAL``)
  e as chaves de regras já existentes nos JSON de ``validation_rules``, salvo
  as exceções listadas em `Configuração (regras)`_.


Linha do arquivo XML: use ``with_file_lines``
---------------------------------------------

``XMLWithPre`` lê o XML a partir de ``<article>``, separando a declaração
``<?xml ...?>`` e o ``<!DOCTYPE ...>``. Na árvore lida, as linhas são contadas
a partir de ``<article>``. Para que ``line`` seja a linha do arquivo, passe a
árvore por ``with_file_lines`` antes de validar::

    from packtools.sps.validation.xml_node import with_file_lines
    from packtools.sps.validation import xml_validator

    xmltree = with_file_lines(xml_with_pre)
    for group in xml_validator.validate_xml_content(xmltree, params):
        ...

``with_file_lines`` só altera os números de linha (o conteúdo da árvore não
muda) e é aplicada uma vez por ``XMLWithPre``. Limitações: linhas em branco
antes da declaração não são contadas, e nós depois da linha 65535 ficam com a
linha contada a partir de ``<article>`` (limite do lxml).


O resultado
-----------

Chaves novas
~~~~~~~~~~~~

``xpath``
    caminho do nó com problema, por exemplo ``/article/sub-article/body/fig``.
    Quando falta um elemento, é o caminho do elemento onde ele deveria estar.
``line``
    linha do nó no XML.
``xml``
    marca de abertura do nó, por exemplo ``<fig id="f3">``.
``related``
    lista de ``{"xpath", "line", "xml"}`` dos outros nós envolvidos: o outro
    ``@id`` repetido, o destino de um ``@rid``, o original de uma tradução,
    o elemento que contém o problema etc.

Mensagens
~~~~~~~~~

- ``message``: em inglês, começa pela linha e descreve o problema, por exemplo
  ``Line 57: <fig id="f3"> does not have <graphic>``. Nos resultados ``OK``:
  ``Line 57: Got <valor>, expected <esperado>``.
- ``advice``: em inglês, diz como corrigir, muitas vezes com um exemplo de XML,
  por exemplo ``Add <graphic xlink:href="image.jpg"/> inside <fig id="f3">``.
  É ``None`` nos resultados ``OK``.
- ``msg_text`` + ``msg_params`` e ``adv_text`` + ``adv_params``: as mesmas
  mensagens no idioma ativo (``packtools.sps.i18n.set_locale``), a serem
  formatadas com ``msg_text.format(**msg_params)``. A aplicação deve exibir
  essas, e não ``message``/``advice``, para o usuário ver o texto traduzido.
- O texto das mensagens mudou em todos os módulos. Não dependa do texto de
  ``message``/``advice`` para identificar uma verificação: use ``title``,
  ``item``, ``sub_item`` e ``validation_type``.
- As mensagens não trazem mais listas e dicionários Python, ``None``, o
  elemento inteiro serializado nem "Consult SPS documentation".

Outras mudanças
~~~~~~~~~~~~~~~

- ``data``: na maioria das verificações passa a ser ``{"xml": <marca de
  abertura do nó>}``, em vez dos dados extraídos pelos models.
- ``expected_value`` e ``got_value``: valores simples (texto, número, lista
  curta), em vez de dicionários ou do XML serializado.
- ``parent``/``parent_id``/``parent_article_type``/``parent_lang``: vêm do
  documento a que o nó pertence (``<article>``, ``<sub-article>`` ou
  ``<response>``). Antes, problemas de ``<sub-article>`` às vezes apareciam
  como do artigo, e ``<sub-article>`` aninhado era informado duas vezes.
- ``title``: alguns títulos mudaram (ex.: ``"@ext-link-type attribute"`` →
  ``"@ext-link-type"``); veja a seção de cada módulo abaixo.


Grupos de ``validate_xml_content``
----------------------------------

- Novo grupo ``"alternatives"`` (``xml_validations.validate_alternatives``):
  ``alternatives.py`` não era chamado pelo validador.
- ``<media>`` e ``<graphic>`` de ``<supplementary-material>``: passam do grupo
  ``"supplementary-material"`` para ``"media"`` e ``"graphic"``.
- Datas de ``<history>``: saem de ``"article dates"`` e ficam em
  ``"history"``.
- Código da licença: sai de ``"open science"`` e fica em ``"permissions"``.
- Verificações que se repetiam em mais de um grupo passam a ser informadas
  só pelo módulo dono do elemento (ex.: ``fig`` × ``graphic`` ×
  ``accessibility_data``, ``history`` × ``dates`` × ``peer_review``,
  ``permissions`` × ``article_license``, ``sec`` × ``article_data_availability``,
  ``fn`` × ``author_notes``).


Configuração (regras)
---------------------

- Nenhuma função ``validate_*`` altera mais o ``params`` recebido (antes
  várias juntavam ``article_type_rules`` às regras compartilhadas).
- Cada módulo tem um ``DEFAULT_RULES``; as regras recebidas são mescladas a
  ele, então chaves ausentes não causam mais ``KeyError``.
- Avisos de "elemento ausente" que saíam em todo documento (``fig``,
  ``table-wrap``, ``disp-formula``, ``inline-formula``, ``app``) só saem para
  os tipos de documento listados na nova regra ``article_types_requires``
  (vazia por padrão).
- ``article_doi_rules["skip_doi_check"]`` (``true`` no JSON) passa a ser
  respeitado: o Crossref só é consultado se ``params["doi_api_get"]`` for
  informado ou se ``skip_doi_check`` for ``false``. **Antes o Crossref era
  consultado em toda validação**, porque a regra era ignorada.
- Arquivo novo: ``alternatives_rules.json``.
- Arquivo removido: ``bibliographic_strip_rules.json`` (repetia as chaves de
  ``front_articlemeta_issue_rules.json``).
- Chave removida: ``license_rules["expected_data"]`` (nunca era usada).
- ``valid_license_url_patterns`` usa ``{code}`` no lugar do código fixo
  ``by``: o endereço da licença é conferido quanto à forma e à versão 4.0, e o
  código é comparado uma vez, com ``journal_data["license_code"]``.
- Chaves novas, todas com valor padrão, foram acrescentadas aos JSON de cada
  módulo. Algumas chaves antigas deixaram de ser usadas (ex.:
  ``decorative_alt_text_error_level``, ``missing_title_error_level``,
  ``corresp_label_error_level``, ``unexpected_events_error_level``); continuam
  nos JSON e são ignoradas.


API: classes e funções
----------------------

As classes que validavam um item a partir do dicionário extraído pelos models
foram substituídas por funções que recebem o nó. Nenhuma delas era usada fora
do packtools (verificado no scms-upload).

- ``FigValidation`` → ``fig.validate_fig(fig, rules)``
- ``GraphicValidation`` → ``graphic.validate_graphic(node, rules)``
- ``MediaValidation`` → ``media.validate_media(node, rules)``
- ``VisualResourceBaseValidation`` → ``visual_resource_base.validate_xlink_href``
- ``SupplementaryMaterialValidation`` → ``supplementary_material.validate_supplementary_material``
- ``TableWrapValidation`` → ``tablewrap.validate_table_wrap``
- ``DispFormulaValidation``, ``InlineFormulaValidation`` → ``formula.validate_formula``
- ``AlternativeValidation``, ``AlternativesValidation`` → ``alternatives.XMLAlternativesValidation``, ``alternatives.validate_alternatives``
- ``AccessibilityDataValidation`` → funções de ``accessibility_data``
- ``ListValidation`` → ``list.validate_list``
- ``ProductValidation`` → ``product.validate_product``
- ``SecValidation`` → ``sec.validate_sec``
- ``FnValidation``, ``AuthorNotesFnValidation``, ``CorrespValidation`` → ``fn.validate_fn``, ``author_notes.validate_author_notes_fn``
- ``ReferenceValidation`` → ``references.validate_ref``
- ``AffiliationValidation`` → ``aff.validate_aff``
- ``ContribValidation`` e demais classes de ``article_contribs`` → ``article_contribs.validate_contrib``, ``validate_document`` etc.
- classes de ``journal_meta`` → ``journal_meta.XMLJournalMetaValidation``
- ``AbstractValidation`` e demais → funções de ``article_abstract``
- ``SubjectValidation`` → ``article_toc_sections.validate_document``
- ``DateValidation`` → ``dates.validate_date_parts``
- ``RelatedArticleValidation``, ``FulltextRelatedArticlesValidation`` → ``related_articles.validate_related_article``
- ``CustomMetaPeerReviewValidation`` → ``peer_review.validate_custom_meta``

Métodos ``validate_*`` intermediários de várias classes ``XML*Validation``
(ex.: ``ExtLinkValidation``, ``ArticleDoiValidation``,
``FundingGroupValidation``, ``ResponseValidation``) foram substituídos por
``validate()``.

Módulos removidos (usados só pelos testes): ``validation/article.py``,
``validation/article_license.py`` (a licença é validada em
``permissions.py``), ``validation/journal.py``, ``validation/preprint.py``,
``validation/basefn.py``. Removida também
``exceptions.ValidationAlternativesException``.

Obsoletas (emitem ``DeprecationWarning`` e serão removidas numa próxima
versão): ``validation.utils.build_response``, ``format_response`` e
``format_advice``. Para novas validações, use
``packtools.sps.validation.result.result`` e ``packtools.sps.validation.checks``.


Base comum para novas validações
--------------------------------

- ``validation/xml_node.py``: documentos (``documents``, ``own``,
  ``metadata``, ``article_type``), contexto e localização dos nós,
  ``with_file_lines``.
- ``validation/result.py``: ``result(node, ...)`` monta o resultado.
- ``validation/checks.py``: verificações comuns (atributo/elemento
  obrigatório, valor permitido, formato, unicidade, ``rid``→``id``, no máximo
  um, elemento proibido).


Como migrar uma aplicação
-------------------------

1. Validar ``with_file_lines(xml_with_pre)`` em vez de ``xml_with_pre.xmltree``.
2. Exibir ``msg_text.format(**msg_params)`` e
   ``adv_text.format(**adv_params)`` (idioma ativo), junto com ``line``, e
   guardar ``xpath``/``related`` se for útil localizar o nó.
3. Não depender do texto de ``message``/``advice`` nem do conteúdo de
   ``data``.
4. Decidir sobre a consulta ao Crossref: informar ``doi_api_get`` ou
   ``article_doi_rules["skip_doi_check"] = False`` para mantê-la.
5. Rever filtros por grupo, se houver (grupo novo ``"alternatives"`` e
   verificações que mudaram de grupo).
