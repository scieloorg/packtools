from copy import deepcopy

from lxml import etree as ET

from packtools.sps.models import article_abstract, article_and_subarticles


def xml_crossref_article_abstract_pipe(xml_crossref, xml_tree):
    """
    Adiciona o elemento 'abstract' ao xml_crossref.

    Parameters
    ----------
    xml_crossref : lxml.etree._Element
        Elemento XML no padrão CrossRef em construção

    xml_tree : lxml.etree._Element
        Elemento XML no padrão SciELO com os dados de origem

    Returns
    -------
    <?xml version="1.0" encoding="UTF-8"?>
    <doi_batch ...>
       <body>
          <journal>
             <journal_article language="pt" publication_type="research-article" reference_distribution_opts="any">
                <jats:abstract xml:lang="pt">
                   <jats:p>Resumo Objetivo Analisar o autocuidado e o conhecimento em pacientes com insuficiência cardíaca monitorados por contato telefônico e analisar a correlação do conhecimento com o autocuidado. Métodos Ensaio clínico randomizado, realizado em uma clínica especializada, no período de abril de 2015 a dezembro de 2015. Foram monitorados e randomizados 36 pacientes no Grupo Controle (17) ou no Grupo Intervenção (19). Ambos os grupos participaram do monitoramento convencional, compreendendo três atendimentos (Basal; 2° mês; 4° mês); no Grupo Intervenção houve associação do monitoramento telefônico por meio de um guia padronizado. Foram utilizados os Questionários de Conhecimento e de Autocuidado para avaliação dos desfechos primários e secundários. Resultados Houve diferença no conhecimento (12,7±1,7 vs. 10,8±2,2; p=0,009) e autocuidado (25,4±6,6 vs. 29,5±4,8; p=0,04) no 4° mês; correlação negativa entre os escores do conhecimento e autocuidado no 2° mês (r=-0,48; p=0,03). Conclusão O monitoramento convencional combinado ao monitoramento telefônico mostra-se eficaz no 4° mês com a melhoria do conhecimento e autocuidado de pacientes com insuficiência cardíaca e correlação significativa desses desfechos no 2° mês.</jats:p>
                </jats:abstract>
                <jats:abstract xml:lang="en">
                   <jats:p>Abstract Objective To analyze self-care and knowledge in patients with heart failure who were monitored telephonically, and to analyze the correlation of knowledge with self-care. Methods It was a randomized clinical trial, performed in a specialized clinic from April of 2015 to December of 2015. Thirty-six patients were monitored and randomized, with 17 in the control group and 19 in the intervention group. Both groups participated in the conventional monitoring, which included three visits (initial, second and fourth month); the intervention group was associated with telephone support by means of a standardized guide. The Knowledge and Self-Care Questionnaires were used to evaluate the primary and secondary outcomes. Results Difference in knowledge (12.7±1.7 vs. 10.8±2.2, p=0.009) and self-care (25.4±6.6 vs. 29.5±4.8, p=0. 04) were identified in the fourth month; and there was a negative correlation between knowledge and self-care scores in the second month (r =-0.48; p=0.03). Conclusion The conventional management combined with telephone monitoring was effective in the 4&lt;sup xmlns:mml="http://www.w3.org/1998/Math/MathML" xmlns:xlink="http://www.w3.org/1999/xlink"&gt;th&lt;/sup&gt; month with improved knowledge and self-care of patients with heart failure and a significant correlation of these outcomes in the second month.</jats:p>
                </jats:abstract>
             </journal_article>
             <journal_article language="en" publication_type="translation" reference_distribution_opts="any">
                <jats:abstract xml:lang="pt">
                   <jats:p>Resumo Objetivo Analisar o autocuidado e o conhecimento em pacientes com insuficiência cardíaca monitorados por contato telefônico e analisar a correlação do conhecimento com o autocuidado. Métodos Ensaio clínico randomizado, realizado em uma clínica especializada, no período de abril de 2015 a dezembro de 2015. Foram monitorados e randomizados 36 pacientes no Grupo Controle (17) ou no Grupo Intervenção (19). Ambos os grupos participaram do monitoramento convencional, compreendendo três atendimentos (Basal; 2° mês; 4° mês); no Grupo Intervenção houve associação do monitoramento telefônico por meio de um guia padronizado. Foram utilizados os Questionários de Conhecimento e de Autocuidado para avaliação dos desfechos primários e secundários. Resultados Houve diferença no conhecimento (12,7±1,7 vs. 10,8±2,2; p=0,009) e autocuidado (25,4±6,6 vs. 29,5±4,8; p=0,04) no 4° mês; correlação negativa entre os escores do conhecimento e autocuidado no 2° mês (r=-0,48; p=0,03). Conclusão O monitoramento convencional combinado ao monitoramento telefônico mostra-se eficaz no 4° mês com a melhoria do conhecimento e autocuidado de pacientes com insuficiência cardíaca e correlação significativa desses desfechos no 2° mês.</jats:p>
                </jats:abstract>
                <jats:abstract xml:lang="en">
                   <jats:p>Abstract Objective To analyze self-care and knowledge in patients with heart failure who were monitored telephonically, and to analyze the correlation of knowledge with self-care. Methods It was a randomized clinical trial, performed in a specialized clinic from April of 2015 to December of 2015. Thirty-six patients were monitored and randomized, with 17 in the control group and 19 in the intervention group. Both groups participated in the conventional monitoring, which included three visits (initial, second and fourth month); the intervention group was associated with telephone support by means of a standardized guide. The Knowledge and Self-Care Questionnaires were used to evaluate the primary and secondary outcomes. Results Difference in knowledge (12.7±1.7 vs. 10.8±2.2, p=0.009) and self-care (25.4±6.6 vs. 29.5±4.8, p=0. 04) were identified in the fourth month; and there was a negative correlation between knowledge and self-care scores in the second month (r =-0.48; p=0.03). Conclusion The conventional management combined with telephone monitoring was effective in the 4&lt;sup xmlns:mml="http://www.w3.org/1998/Math/MathML" xmlns:xlink="http://www.w3.org/1999/xlink"&gt;th&lt;/sup&gt; month with improved knowledge and self-care of patients with heart failure and a significant correlation of these outcomes in the second month.</jats:p>
                </jats:abstract>
             </journal_article>
          </journal>
       </body>
    </doi_batch>
    """
    abstracts = article_abstract.get_abstracts(xml_tree)
    articles = article_and_subarticles.ArticleAndSubArticles(xml_tree).data

    for article in articles:
        for abstract, lang in [(item.get("abstract"), item.get("lang")) for item in abstracts]:
            if abstract:
                jats = ET.Element("{http://www.ncbi.nlm.nih.gov/JATS1}abstract")
                jats.set("{http://www.w3.org/XML/1998/namespace}lang", lang)
                jats_p = ET.Element("{http://www.ncbi.nlm.nih.gov/JATS1}p")
                text = [abstract.get("title")] if abstract.get("title") else []
                try:
                    for item in abstract.get("sections"):
                        text.append(item.get("title"))
                        text.append(item.get("p"))
                except TypeError:
                    text.append(abstract.get("title"))
                    text.append(abstract.get("p"))
                jats_p.text = " ".join([item for item in text if item])
                jats.append(jats_p)
                xml_crossref.find(
                    f"./body/journal/journal_article[@language='{article['lang']}']"
                ).append(deepcopy(jats))
