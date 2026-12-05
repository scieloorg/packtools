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
- As chaves ``title``, ``parent``, ``parent_id``, ``parent_article_type``,
  ``parent_lang``, ``item``, ``sub_item``, ``validation_type``, ``response``,
  ``expected_value``, ``got_value``, ``message`` e ``advice`` (o conteúdo de
  algumas muda; veja `O resultado`_).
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

O resultado ficou mais enxuto. Todo resultado tem exatamente estas chaves:

=========================  ==================================================
``title``, ``item``,       identificam a verificação
``sub_item``,
``validation_type``
``response``               ``OK``, ``INFO``, ``WARNING``, ``ERROR`` ou
                           ``CRITICAL``
``parent``, ``parent_id``, o documento (``<article>``, ``<sub-article>``,
``parent_article_type``,   ``<response>``) a que o nó pertence
``parent_lang``
``xpath``                  **nova**: caminho do nó com problema (se falta um
                           elemento, o do elemento onde ele deveria estar)
``line``                   **nova**: linha do nó no arquivo XML (veja
                           ``with_file_lines``)
``xml``                    **nova**: marca de abertura do nó, ex.:
                           ``<fig id="f3">``
``related``                **nova**: lista de ``{"xpath", "line", "xml"}`` dos
                           outros nós envolvidos (o outro ``@id`` repetido, o
                           destino de um ``@rid``, o original de uma
                           tradução...)
``expected_value``,        valor esperado e valor encontrado (valores simples:
``got_value``              texto, número, lista curta)
``message``                o problema, começando pela linha, no idioma ativo
``advice``                 como corrigir, no idioma ativo; ``None`` nos ``OK``
=========================  ==================================================

Chaves removidas
~~~~~~~~~~~~~~~~

``msg_text``, ``msg_params``, ``adv_text``, ``adv_params``
    ``message`` e ``advice`` já vêm traduzidos e formatados no idioma ativo
    (``packtools.sps.i18n.set_locale("pt_BR")``, ``"es"`` ou ``"en"``; sem
    ``set_locale``, em inglês). Chame ``set_locale`` antes de validar e
    exiba ``message``/``advice``.
``data``
    Era ``{"xml": <marca de abertura>}``, repetindo ``xml``. Para localizar o
    nó, use ``xpath``, ``line``, ``xml`` e ``related``. Nas verificações de
    registro (ORCID, DOI), o status obtido está em ``got_value``.

Mensagens
~~~~~~~~~

- ``message`` começa pela linha e descreve o problema, ex.:
  ``Line 57: <fig id="f3"> does not have <graphic>`` (em português:
  ``Linha 57: <fig id="f3"> não tem <graphic>``). Nos resultados ``OK``:
  ``Line 57: Got <valor>, expected <esperado>``.
- ``advice`` diz como corrigir, muitas vezes com um exemplo de XML, ex.:
  ``Add <graphic xlink:href="image.jpg"/> inside <fig id="f3">``.
- O texto mudou em todos os módulos. Não dependa do texto de
  ``message``/``advice`` para identificar uma verificação: use ``title``,
  ``item``, ``sub_item``, ``validation_type`` e o grupo.
- As mensagens não trazem mais listas e dicionários Python, ``None``, o
  elemento inteiro serializado nem "Consult SPS documentation".

Outras mudanças
~~~~~~~~~~~~~~~

- ``expected_value`` e ``got_value``: valores simples, em vez de dicionários
  ou do XML serializado.
- ``parent``/``parent_id``/``parent_article_type``/``parent_lang``: vêm do
  documento a que o nó pertence. Antes, problemas de ``<sub-article>`` às
  vezes apareciam como do artigo, e ``<sub-article>`` aninhado era informado
  duas vezes.
- ``title``: muitos títulos mudaram; veja a seção seguinte.

Títulos (``title``)
~~~~~~~~~~~~~~~~~~~~

Muitos títulos mudaram. Se a aplicação filtra resultados ou registra exceções
pelo ``title``, atualize-a com a tabela abaixo.

- As verificações comuns (``checks``) usam como título o nome do atributo ou
  do elemento verificado (``@id``, ``@xlink:href``, ``<label>``,
  ``<license>``). Para distinguir verificações com o mesmo título, combine
  ``title`` com ``item`` (o elemento) e com o grupo de ``validate_xml_content``.
- Os títulos não trazem mais o ``@id`` do elemento nem o id do documento:
  ``<ref id="B12"> is linked to <xref>`` → ``<ref> is linked to <xref>``;
  ``TRen language`` → ``sub-article language``; ``s1 article-type`` →
  ``sub-article article-type``. O nó está em ``xpath``/``line``/``xml``.
- "—": a verificação foi removida ou incorporada a outra, sem título
  equivalente; veja o PR do módulo.

A lista foi levantada rodando os testes e os XML de ``tests/samples`` com o
código anterior e com o atual. Títulos que não aparecem aqui não mudaram.

``accessibility_data`` (grupo ``accessibility``)

- ``<long-desc> minimum length`` → ``<long-desc> length``
- ``Decorative figure`` → —
- ``structure`` → —

``aff`` (grupo ``aff``)

- ``country name`` → ``country``
- ``id`` → ``@id``
- ``label`` → ``<label>``

``article_contribs`` (grupo ``contrib``)

- ``@contrib-type attribute`` → ``@contrib-type``
- ``@contrib-type mandatory value`` → ``@contrib-type``
- ``@contrib-type value`` → ``@contrib-type``
- ``ORCID format - URL detected`` → ``ORCID format``
- ``collab member ORCID`` → —
- ``collaboration @id uniqueness in sub-article`` → ``contrib @id uniqueness in sub-article``
- ``collaboration @rid uniqueness in sub-article`` → ``contrib @rid uniqueness in sub-article``
- ``contributor role type value`` → ``contributor role type``

``article_doi`` (grupo ``article-id``)

- ``uniqueness of DOI`` → ``unique DOI``

``article_xref`` (grupo ``id and rid``)

- ``<xref> is linked to <tipo>`` → ``xref @rid id correspondence``
- ``xref aff self-closing`` → —
- ``xref for transcript section`` → ``<xref> to transcript section`` (grupo ``accessibility``)

``author_notes`` (grupo ``author-notes``)

- ``@fn-type value in author-notes`` → ``@fn-type attribute presence`` ou ``unexpected <tipo>``
- ``corresp element recommendation`` → ``unexpected corresp``

``dates`` (grupo ``article dates``)

- ``pub-date day value`` → ``day value``
- ``pub-date month value`` → ``month value``
- ``missing events`` → ``required date: <tipo>``
- ``unexpected events`` → —
- ``received date`` → —
- ``valid date`` → —

``ext_link`` (grupo ``ext-link``)

- ``@ext-link-type attribute`` → ``@ext-link-type``
- ``@ext-link-type value`` → ``@ext-link-type``
- ``@xlink:href attribute`` → ``@xlink:href``
- ``@xlink:title for generic/URL text`` → ``@xlink:title for URL text`` ou ``descriptive link text``

``fig`` (grupo ``fig``)

- ``@xlink:href`` → ``@xlink:href`` (grupo ``graphic``)
- ``file extension`` → ``@xlink:href`` (grupo ``graphic``)
- ``accessibility`` → ``<alt-text>`` (grupo ``accessibility``)
- ``alt-text length`` → ``<alt-text> length`` (grupo ``accessibility``)

``formula`` (grupo ``disp-formula / inline-formula``)

- ``label`` → ``<label>``

``front_articlemeta_issue`` (grupo ``bibliographic strip``)

- ``issue number format`` → ``issue format``
- ``issue special nomenclature`` → ``issue format``
- ``issue supplement nomenclature`` → ``issue format``
- ``issue value without punctuation`` → ``issue format``
- ``issue value without uppercase`` → ``issue format``
- ``special or supplement`` → ``issue format``
- ``supplement format`` → ``issue format``

``funding_group`` (grupo ``funding data``)

- ``Required funding-group/award-group with award-id and funding-source`` → ``award-id``
- ``award-id and funding-source`` → ``award-id and funding-source consistency``
- ``funding-group uniqueness`` → ``<funding-group> occurrence``
- ``funding-source in award-group`` → ``<funding-source>``
- ``funding-statement presence`` → ``<funding-statement>``
- ``label absence in funding-group`` → ``forbidden <label>``
- ``title absence in funding-group`` → ``forbidden <title>``

``graphic`` (grupo ``graphic``)

- ``@xlink:href validation`` → ``@xlink:href``

``journal_meta`` (grupo ``journal-meta``)

- ``Journal meta presence`` → ``<journal-meta>``
- ``Journal meta uniqueness`` → ``<journal-meta> occurrence``
- ``Journal publisher ID presence`` → ``journal-id publisher-id``
- ``Journal ID type attribute`` → ``@journal-id-type``
- ``Journal ID`` → ``nlm-ta value``
- ``Journal title presence`` → ``journal-title``
- ``Journal title`` → —
- ``Abbreviated journal title presence`` → ``abbrev-journal-title``
- ``Abbreviated journal title element validation`` → ``abbrev-journal-title value``
- ``ISSN presence`` → ``issn``
- ``ISSN pub-type attribute`` → ``@pub-type``
- ``ISSN type uniqueness`` → ``unique ISSN @pub-type``
- ``Journal ISSN`` → —
- ``Journal acronym`` → —
- ``Publisher name presence`` → ``publisher-name``
- ``Publisher name`` → ``publisher-name value``

``list`` (grupo ``list``)

- ``list title recommendation`` → —

``media`` (grupo ``media``)

- ``@xlink:href validation`` → ``@xlink:href``

``metadata_langs`` (grupo ``article languages``)

- ``abstract element lang attribute`` → ``abstract in the language of the keywords``
- ``article title element lang attribute`` → ``title in the language of the metadata``
- ``kwd-group element lang attribute`` → ``keywords in the language of the abstract``

``peer_review`` (grupo ``reviewer-report``)

- ``Required history date`` → ``required date: <tipo>`` (grupo ``history``)
- ``article type`` → —

``permissions`` (grupo ``permissions``)

- ``Permissions presence`` → ``<permissions>``
- ``Permissions uniqueness`` → ``<permissions> occurrence``
- ``License presence`` → ``<license>``
- ``License type`` → ``@license-type``
- ``License xlink:href presence`` → ``@xlink:href``
- ``License xml:lang presence`` → ``@xml:lang``
- ``License text presence`` → ``<license-p>``
- ``License URL`` → ``license URL``
- ``License language and URL consistency`` → ``license language and URL``
- ``Article license code validation`` → ``license code``
- ``Article license validation`` → —
- ``Copyright year`` → ``copyright year``

``references`` (grupo ``reference``)

- ``reference publication_type`` → ``@publication-type``
- ``reference person-group//name or person-group//collab`` → ``reference authors``
- ``mixed-citation ext-link count`` → —

``related_articles`` (grupo ``related-article``)

- ``Related article type presence`` → ``@related-article-type``
- ``Related article type value`` → ``@related-article-type``
- ``Related article id`` → ``@id``
- ``Related article xlink:href presence`` → ``@xlink:href``
- ``Related article ext-link-type`` → ``@ext-link-type``
- ``Related article ext-link-type presence`` → ``@ext-link-type``
- ``Related article ext-link-type value`` → ``@ext-link-type``
- ``Related article doi`` → —
- ``Related article link`` → —

``response`` (grupo ``response``)

- ``response @response-type presence`` → ``@response-type``
- ``response @response-type value`` → ``@response-type``
- ``response @id presence`` → ``@id``
- ``response @id uniqueness`` → ``unique @id``
- ``response @xml:lang presence`` → ``@xml:lang``
- ``response front-stub presence`` → ``<front-stub>``
- ``response body presence`` → ``<body>``

``sec`` (grupo ``sec``)

- ``data availability section`` → ``data availability statement`` (grupo ``open science``)

``supplementary_material`` (grupo ``supplementary-material``)

- ``label`` → ``<label>``

``tablewrap`` (grupo ``table-wrap``)

- ``id`` → ``@id``
- ``table`` → ``<table>``
- ``tbody`` → ``<tbody>``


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

Nomes das funções de validação
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Cada módulo valida um elemento XML. O método ``validate()`` da classe do módulo
(a que ``xml_validations.py`` usa) é o orquestrador: percorre os nós e chama,
uma a uma, funções cujo nome diz o elemento, o aspecto e a regra verificados:

- presença: ``validate_<elemento>_has_<x>`` (ex.: ``validate_fig_has_id``,
  ``validate_table_has_tbody``, ``validate_document_has_author``);
- valor permitido: ``validate_<elemento>_<atributo>_is_allowed`` (ex.:
  ``validate_fig_type_is_allowed``, ``validate_media_mime_type_is_allowed``);
- formato: ``validate_<elemento>_<atributo>_format`` (ex.:
  ``validate_issn_format``, ``validate_orcid_format``);
- unicidade/ocorrência: ``_is_unique``, ``_occurs_once``,
  ``_occurs_at_most_once`` (ex.: ``validate_doi_is_unique``,
  ``validate_fn_group_occurs_at_most_once``);
- posição: ``_is_inside_<container>``, ``_not_in_<container>`` (ex.:
  ``validate_app_is_inside_app_group``);
- proibição: ``_has_no_<x>`` (ex.: ``validate_funding_group_has_no_label``);
- correspondência: ``_matches_<outro>``, ``_consistent_with_<outro>`` (ex.:
  ``validate_xref_rid_matches_element_id``);
- dados externos: ``_is_registered`` (ex.: ``validate_doi_is_registered``,
  ``validate_orcid_is_registered``).

Todas recebem o nó e as regras (``validate_x(node, rules)``) e geram resultados;
podem ser usadas isoladamente. Funções que não validam (extraem nós) não
começam com ``validate_`` (ex.: ``fig_nodes``). Em alguns módulos uma função
``validate_<elemento>(node, rules)`` agrupa as verificações de um nó (ex.:
``list.validate_list``, ``references.validate_ref``,
``article_contribs.validate_contrib``, ``fn.validate_fn``).

Mantiveram o nome, por compatibilidade, os métodos públicos que já existiam
(ex.: ``ReferencesValidation.validate_ref_list_presence``,
``validate_edited_by``, ``XMLSecValidation.validate_secs``,
``validate_data_availability``, ``validate_bibr_presence``,
``validate_crossref_max_length``, ``validate_doi_format``,
``validate_language``, ``validate_article_type``).

Classes substituídas
~~~~~~~~~~~~~~~~~~~~

As classes que validavam um item a partir do dicionário extraído pelos models
foram substituídas pelas funções acima, que recebem o nó. Nenhuma delas era
usada fora do packtools (verificado no scms-upload). Para validar o documento,
use a classe do módulo (coluna da direita) e o seu ``validate()``.

- ``FigValidation`` → ``fig.ArticleFigValidation``; ``validate_fig_*``
- ``GraphicValidation`` → ``graphic.XMLGraphicValidation``; ``validate_graphic_*``
- ``MediaValidation`` → ``media.XMLMediaValidation``; ``validate_media_*``
- ``VisualResourceBaseValidation`` → ``visual_resource_base.validate_xlink_href_file_extension``
- ``SupplementaryMaterialValidation`` → ``supplementary_material.XmlSupplementaryMaterialValidation``; ``validate_supplementary_material_*``
- ``TableWrapValidation`` → ``tablewrap.ArticleTableWrapValidation``; ``validate_table_wrap_*``, ``validate_table_*``
- ``DispFormulaValidation``, ``InlineFormulaValidation`` → ``formula.ArticleDispFormulaValidation``, ``formula.ArticleInlineFormulaValidation``; ``validate_formula_*``, ``validate_mml_math_*``
- ``AlternativeValidation``, ``AlternativesValidation`` → ``alternatives.XMLAlternativesValidation``; ``validate_alternatives_*``
- ``AccessibilityDataValidation`` → funções de ``accessibility_data`` (``validate_graphic_has_alt_text``, ``validate_alt_text_length`` etc.)
- ``ListValidation`` → ``list.validate_list``; ``validate_list_*``
- ``ProductValidation`` → ``product.validate_product``; ``validate_product_*``
- ``SecValidation`` → ``sec.validate_sec``; ``validate_sec_*``
- ``FnValidation``, ``AuthorNotesFnValidation``, ``CorrespValidation`` → ``fn.validate_fn``, ``author_notes.validate_author_notes_fn``
- ``ReferenceValidation`` → ``references.validate_ref``; ``validate_element_citation_*``
- ``AffiliationValidation`` → ``aff.FulltextAffiliationsValidation``; ``validate_aff_*``
- ``ContribValidation`` e demais classes de ``article_contribs`` → ``article_contribs.XMLContribsValidation``, ``validate_contrib``; ``validate_contrib_*``
- classes de ``journal_meta`` → ``journal_meta.XMLJournalMetaValidation``; ``validate_journal_meta_*``, ``validate_issn_*``
- ``AbstractValidation`` e demais → funções de ``article_abstract`` (``validate_abstract``, ``validate_abstract_*``)
- ``SubjectValidation`` → ``article_toc_sections.validate_document_toc_section``; ``validate_subj_group_*``
- ``DateValidation`` → ``dates.validate_date_parts_format_and_value``; ``validate_pub_date_*``
- ``RelatedArticleValidation``, ``FulltextRelatedArticlesValidation`` → ``related_articles.validate_related_article``; ``validate_related_article_*``
- ``CustomMetaPeerReviewValidation`` → ``peer_review.validate_custom_meta_*``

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
2. Chamar ``packtools.sps.i18n.set_locale(<idioma do usuário>)`` antes de
   validar e exibir ``message`` e ``advice``, junto com ``line``; guardar
   ``xpath``/``xml``/``related`` se for útil localizar o nó.
3. Deixar de ler ``msg_text``, ``msg_params``, ``adv_text``, ``adv_params`` e
   ``data`` (removidas) e de depender do texto de ``message``/``advice``.
4. Decidir sobre a consulta ao Crossref: informar ``doi_api_get`` ou
   ``article_doi_rules["skip_doi_check"] = False`` para mantê-la.
5. Rever filtros por grupo, se houver (grupo novo ``"alternatives"`` e
   verificações que mudaram de grupo).


Impacto nas aplicações conhecidas
---------------------------------

Levantado nos repositórios em 2026-12-05.

scms-upload (branch ``rc-v4``, ``upload/validation/xml_data_checker.py``)
    Usa ``response``, ``message``/``advice``, ``title``, ``item``,
    ``sub_item``, ``parent``, ``parent_id``, ``parent_article_type``,
    ``validation_type``, ``expected_value``, ``got_value``: continuam.
    Ajustar: chamar ``set_locale`` para guardar a mensagem no idioma do
    usuário; validar ``with_file_lines(xml_with_pre)``; em
    ``upload/views/reports.py``, ``data["data"]["contrib_full_name"]``,
    ``data["data"]["ref_id"]`` e ``data["apparent_line"]`` não existem mais:
    usar ``xml`` (traz o ``@id``), ``line`` e ``related``.
scielo-tools (``xml_manager/utils.py``)
    Usa as mesmas chaves de identificação e ``advice``: continuam.
    Ajustar: o filtro ``has_aff_xref`` lê ``data["contrib_xref"]``, que não
    existe mais (a verificação de afiliação agora considera o ``<xref
    ref-type="aff">`` do ``<contrib>``); ``is_unresolved_doi_check`` compara o
    texto de ``advice`` com ``"Unable to check if "``, que mudou: sem
    ``doi_api_get`` o Crossref não é consultado (``skip_doi_check`` é ``True``
    por padrão).
spsvalidator (``domain/validation.py``)
    ``_localized_field`` usa ``msg_text``/``adv_text`` e, sem eles, cai em
    ``message``/``advice``, que já vêm no idioma de ``set_locale`` (chamado
    em ``app.py``): funciona sem mudança, mas ``_localized_field`` pode ser
    removida. Os detalhes técnicos (``item``, ``sub_item``,
    ``validation_type``, ``expected_value``, ``got_value``) continuam.
    O teste ``test_packtools_locale_sync`` usa um msgid antigo do catálogo
    (``"Missing <alt-text>. ..."``), que não é mais usado pelas validações.

