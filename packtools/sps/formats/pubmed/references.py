"""<ReferenceList>: título e referências."""
from lxml import etree as ET

from packtools.sps.models import references


def xml_pubmed_title_reference_list(xml_pubmed, xml_tree):
    """
    <ReferenceList>
        <Title>REFERENCES</Title>
    </ReferenceList>
    """
    title = xml_tree.find("./back/ref-list/title")
    if title is not None:
        xml_pubmed.append(ET.Element("ReferenceList"))
        title_el = ET.Element("Title")
        title_el.text = title.text
        xml_pubmed.find("./ReferenceList").append(title_el)


def add_element_citation_id(ids):
    article_id_list = ET.Element("ArticleIdList")
    for key, value in ids.items():
        article_id = ET.Element("ArticleId")
        key = "pubmed" if key == "pmid" else key
        article_id.set("IdType", key)
        article_id.text = value
        article_id_list.append(article_id)
    return article_id_list


def xml_pubmed_citations(xml_pubmed, xml_tree):
    """
    <ReferenceList>
        <Title>REFERENCES</Title>
            <Reference>
                <Citation>British Lung Foundation Chronic obstructive
                pulmonary disease (COPD) statistics. [Accessed January 27,
                2017]. </Citation>
                <ArticleIdList>
                    <ArticleId IdType="pmcid">PMC4153410</ArticleId>
                    <ArticleId IdType="pubmed">24768240</ArticleId>
                </ArticleIdList>
            </Reference>
            <Reference>
                <Citation>Yohannes AM, Baldwin RC, Connolly MJ. Depression and
                anxiety in elderly patients with chronic obstructive pulmonary
                disease. Age Ageing. 2006;35(5):457–459. </Citation>
                <ArticleIdList>
                    <ArticleId IdType="pmcid">PMC3020244</ArticleId>
                    <ArticleId IdType="pubmed">20932581</ArticleId>
                </ArticleIdList>
            </Reference>
     </ReferenceList>
    """
    refs = list(references.XMLReferences(xml_tree).main_references)
    xml = xml_pubmed.find("./ReferenceList")
    if refs and xml is None:
        # ref-list sem <title>: xml_pubmed_title_reference_list não criou ReferenceList
        xml = ET.SubElement(xml_pubmed, "ReferenceList")
    for ref in refs:
        ref_el = ET.Element("Reference")
        citation = ET.Element("Citation")
        citation.text = ref.get("mixed_citation")
        ref_el.append(citation)
        ids = ref.get("citation_ids")
        if ids:
            ref_el.append(add_element_citation_id(ids))
        xml.append(ref_el)
