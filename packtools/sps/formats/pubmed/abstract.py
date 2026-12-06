"""<Abstract> e <OtherAbstract>."""
from lxml import etree as ET

from packtools.sps.models import article_abstract


def add_abstract_text(label, text):
    abstract_text = ET.Element("AbstractText")
    abstract_text.set("Label", label.upper()[:-1])
    abstract_text.text = text
    return abstract_text


def xml_pubmed_abstract(xml_pubmed, xml_tree):
    """
    <Abstract>
        To assess the effects...
        Patients attending lung...
        Twenty-five patients...
        The findings suggest...
    </Abstract>
    OR
    <Abstract>
        <AbstractText Label="OBJECTIVE">To assess the effects...</AbstractText>
        <AbstractText Label="METHODS">Patients attending lung...</AbstractText>
        <AbstractText Label="RESULTS">Twenty-five patients...</AbstractText>
        <AbstractText Label="CONCLUSIONS">The findings suggest...</AbstractText>
    </Abstract>
    """
    try:
        abstract_el = ET.Element("Abstract")
        abstract = article_abstract.get_main_abstract(xml_tree).get('abstract')
        if abstract.get('sections'):
            for item in abstract.get('sections'):
                abstract_el.append(add_abstract_text(item.get('title'), item.get('p')))
        else:
            abstract_el.text = abstract.get('p')
        xml_pubmed.append(abstract_el)
    except AttributeError:
        pass


def xml_pubmed_other_abstract(xml_pubmed, xml_tree):
    """
    <OtherAbstract Language="fr">
      <AbstractText Label="TITRE">Meilleure estimation du fardeau que représentent les facteurs de risque de maladie chronique pour la santé et l’économie au Manitoba.</AbstractText>
      <AbstractText Label="INTRODUCTION">L’estimation du fardeau global que représentent les facteurs de risque multiples au sein d’une population présente certains défis d’ordre analytique. Nous décrivons une méthodologie permettant de tenir compte des facteurs de risque se chevauchant dans certaines sous-populations et entraînant un « double compte » des maladies et du fardeau économique qu’ils engendrent.</AbstractText>
      <AbstractText Label="MÉTHODOLOGIE">Notre démarche permet d’analyser avec précision le fardeau économique global des maladies chroniques dans un cadre multifactoriel tout en tenant compte de l’incidence du poids en tant qu’exposition continue ou polytomique (allant de l’absence d’excédent de poids au surpoids et à l’obésité). Nous appliquons cette méthode au tabagisme, à l’inactivité physique et au surpoids et à l’obésité à la province du Manitoba (Canada).</AbstractText>
      <AbstractText Label="RÉSULTATS">En 2008, le fardeau économique global annuel des facteurs de risque au Manitoba était d’environ 1,6 milliard de dollars (557 millions pour le tabagisme, 299 millions pour l’inactivité physique et 747 millions pour le surpoids et l’obésité). Le fardeau total représente un rajustement à la baisse de 12,6% lorsqu’on tient compte de l’effet des facteurs de risque multiples chez certaines personnes.</AbstractText>
      <AbstractText Label="CONCLUSION">Une meilleure estimation du fardeau économique global des facteurs de risque multiples au sein d’une population peut faciliter l’établissement des priorités et améliorer le soutien aux initiatives de prevention primaire. </AbstractText>
    </OtherAbstract>
    """
    try:
        main_lang = article_abstract.get_main_abstract(xml_tree).get('lang')
        abstracts = article_abstract.get_abstracts(xml_tree)
        for item in abstracts:
            abstract = item.get('abstract')
            lang = item.get('lang')
            if main_lang != lang:
                abstract_el = ET.Element("OtherAbstract")
                abstract_el.set("Language", lang)
                if abstract.get('sections'):
                    for section in abstract.get('sections'):
                        abstract_el.append(add_abstract_text(section.get('title'), section.get('p')))
                else:
                    abstract_el.text = abstract.get('p')

                xml_pubmed.append(abstract_el)
    except AttributeError:
        pass
