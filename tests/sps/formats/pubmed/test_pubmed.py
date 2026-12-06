import unittest
from lxml import etree as ET
from packtools.sps.utils import xml_utils

from packtools.sps.formats.pubmed import (
    xml_pubmed_object_list,
    xml_pubmed_title_reference_list,
    xml_pubmed_citations,
    xml_pubmed_abstract,
    xml_pubmed_other_abstract,
)


class PipelinePubmed(unittest.TestCase):
    maxDiff = None

    def test_xml_pubmed_object_list_keyword(self):
        expected = (
            '<Article>'
            '<ObjectList>'
            '<Object Type="keyword">'
            '<Param Name="value">Arteries Dissection</Param>'
            '</Object>'
            '<Object Type="keyword">'
            '<Param Name="value">Acute Coronary Syndrome</Param>'
            '</Object>'
            '</ObjectList>'
            '</Article>'
        )
        xml_pubmed = ET.fromstring(
            '<Article/>'
        )
        xml_tree = ET.fromstring(
            '<article xmlns:mml="http://www.w3.org/1998/Math/MathML" '
            'xmlns:xlink="http://www.w3.org/1999/xlink" article-type="letter" dtd-version="1.1" s'
            'pecific-use="sps-1.9" xml:lang="pt">'
            '<front>'
            '<article-meta>'
            '<kwd-group xml:lang="pt">'
            '<kwd>Dissecção das Artérias</kwd>'
            '<kwd>Síndrome Coronariana Aguda</kwd>'
            '</kwd-group>'
            '</article-meta>'
            '</front>'
            '<sub-article article-type="translation" id="TRen" xml:lang="en">'
            '<front-stub>'
            '<kwd-group xml:lang="en">'
            '<kwd>Arteries Dissection</kwd>'
            '<kwd>Acute Coronary Syndrome</kwd>'
            '</kwd-group>'
            '</front-stub>'
            '</sub-article>'
            '</article>'
        )

        xml_pubmed_object_list(xml_pubmed, xml_tree)

        obtained = ET.tostring(xml_pubmed, encoding="utf-8").decode("utf-8")

        self.assertEqual(obtained, expected)

    def test_xml_pubmed_title_reference_list(self):
        expected = (
            '<Article>'
            '<ReferenceList>'
            '<Title>REFERENCES</Title>'
            '</ReferenceList>'
            '</Article>'
        )
        xml_pubmed = ET.fromstring(
            '<Article />'
        )
        xml_tree = ET.fromstring(
            '<article xmlns:mml="http://www.w3.org/1998/Math/MathML" '
            'xmlns:xlink="http://www.w3.org/1999/xlink" '
            'article-type="research-article" dtd-version="1.1" specific-use="sps-1.9" xml:lang="en">'
            '<back>'
            '<ref-list>'
            '<title>REFERENCES</title>'
            '</ref-list>'
            '</back>'
            '</article>'
        )

        xml_pubmed_title_reference_list(xml_pubmed, xml_tree)

        obtained = ET.tostring(xml_pubmed, encoding="utf-8").decode("utf-8")

        self.assertEqual(obtained, expected)

    def test_xml_pubmed_without_title_reference_list(self):
        expected = (
            '<Article/>'
        )
        xml_pubmed = ET.fromstring(
            '<Article/>'
        )
        xml_tree = ET.fromstring(
            '<article xmlns:mml="http://www.w3.org/1998/Math/MathML" '
            'xmlns:xlink="http://www.w3.org/1999/xlink" '
            'article-type="research-article" dtd-version="1.1" specific-use="sps-1.9" xml:lang="en">'
            '<back>'
            '<ref-list/>'
            '</back>'
            '</article>'
        )

        xml_pubmed_title_reference_list(xml_pubmed, xml_tree)

        obtained = ET.tostring(xml_pubmed, encoding="utf-8").decode("utf-8")

        self.assertEqual(obtained, expected)

    def test_xml_pubmed_citations(self):
        self.maxDiff = None
        expected = (
            '<Article>'
            '<ReferenceList>'
            '<Reference>'
            '<Citation>'
            'ALLAN JD. 1976. The University of Chicago life history patterns in zooplankton. Am Nat 110: 165-180. '
            'https://10.2307/2459885.'
            '</Citation>'
            '<ArticleIdList>'
            '<ArticleId IdType="pubmed">00000000</ArticleId>'
            '<ArticleId IdType="pmcid">11111111</ArticleId>'
            '</ArticleIdList>'
            '</Reference>'
            '<Reference>'
            '<Citation>'
            '2. Kwon JA, Jeon W, Park EC, Kim JH, Kim SJ, Yoo KB, et al. Effects of disease detection on changes in '
            'smoking behavior. '
            'Yonsei Med J. 2015;56(4): 1143-9. DOI:https://doi.org/10.3349/ymj.2015.56.4.1143'
            '</Citation>'
            '<ArticleIdList>'
            '<ArticleId IdType="pubmed">22222222</ArticleId>'
            '<ArticleId IdType="pmcid">33333333</ArticleId>'
            '</ArticleIdList>'
            '</Reference>'
            '</ReferenceList>'
            '</Article>'
        )
        xml_pubmed = ET.fromstring(
            '<Article>'
            '<ReferenceList/>'
            '</Article>'
        )
        xml_tree = ET.fromstring(
            '<article xmlns:mml="http://www.w3.org/1998/Math/MathML" '
            'xmlns:xlink="http://www.w3.org/1999/xlink" '
            'article-type="research-article" dtd-version="1.1" specific-use="sps-1.9" xml:lang="en">'
            '<back>'
            '<ref-list>'
            '<title>REFERENCES</title>'
            '<ref id="B1">'
            '<label>1.</label>'
            '<mixed-citation>ALLAN JD. 1976. The University of Chicago life history patterns in zooplankton. Am Nat 110: 165-180. https://10.2307/2459885.</mixed-citation>'
            '<element-citation publication-type="journal">'
            '<person-group person-group-type="author">'
            '<name>'
            '<surname>ALLAN</surname>'
            '<given-names>JD</given-names>'
            '</name>'
            '</person-group>'
            '<article-title>The University of Chicago life history patterns in zooplankton</article-title>'
            '<source>Am Nat</source>'
            '<year>1976</year>'
            '<volume>110</volume>'
            '<page-range>165-180</page-range>'
            '<pub-id pub-id-type="pmid">00000000</pub-id>'
            '<pub-id pub-id-type="pmcid">11111111</pub-id>'
            '</element-citation>'
            '</ref>'
            '<ref id="B2">'
            '<label>2.</label>'
            '<mixed-citation>'
            '2. Kwon JA, Jeon W, Park EC, Kim JH, Kim SJ, Yoo KB, et al. Effects of disease detection on changes in smoking behavior. Yonsei Med J. 2015;56(4): 1143-9. DOI:'
            '<ext-link ext-link-type="uri" xlink:href="https://doi.org/10.3349/ymj.2015.56.4.1143">https://doi.org/10.3349/ymj.2015.56.4.1143</ext-link>'
            '</mixed-citation>'
            '<element-citation publication-type="journal">'
            '<person-group person-group-type="author">'
            '<name>'
            '<surname>Kwon</surname>'
            '<given-names>JA</given-names>'
            '</name>'
            '<name>'
            '<surname>Jeon</surname>'
            '<given-names>W</given-names>'
            '</name>'
            '<name>'
            '<surname>Park</surname>'
            '<given-names>EC</given-names>'
            '</name>'
            '<name>'
            '<surname>Kim</surname>'
            '<given-names>JH</given-names>'
            '</name>'
            '<name>'
            '<surname>Kim</surname>'
            '<given-names>SJ</given-names>'
            '</name>'
            '<name>'
            '<surname>Yoo</surname>'
            '<given-names>KB</given-names>'
            '</name>'
            '<etal/>'
            '</person-group>'
            '<article-title>Effects of disease detection on changes in smoking behavior</article-title>'
            '<source>Yonsei Med J.</source>'
            '<year>2015</year>'
            '<volume>56</volume>'
            '<issue>4</issue>'
            '<fpage>1143</fpage>'
            '<lpage>9</lpage>'
            '<pub-id pub-id-type="pmid">22222222</pub-id>'
            '<pub-id pub-id-type="pmcid">33333333</pub-id>'
            '<comment>'
            'DOI:'
            '<ext-link ext-link-type="uri" xlink:href="https://doi.org/10.3349/ymj.2015.56.4.1143">https://doi.org/10.3349/ymj.2015.56.4.1143</ext-link>'
            '</comment>'
            '</element-citation>'
            '</ref>'
            '</ref-list>'
            '</back>'
            '</article>'
        )

        xml_pubmed_citations(xml_pubmed, xml_tree)

        obtained = ET.tostring(xml_pubmed, encoding="utf-8").decode("utf-8")

        self.assertEqual(obtained, expected)

    def test_xml_pubmed_without_citations(self):
        expected = (
            '<Article>'
            '<ReferenceList/>'
            '</Article>'
        )
        xml_pubmed = ET.fromstring(
            '<Article>'
            '<ReferenceList/>'
            '</Article>'
        )
        xml_tree = ET.fromstring(
            '<article xmlns:mml="http://www.w3.org/1998/Math/MathML" '
            'xmlns:xlink="http://www.w3.org/1999/xlink" '
            'article-type="research-article" dtd-version="1.1" specific-use="sps-1.9" xml:lang="en">'
            '<back/>'
            '</article>'
        )

        xml_pubmed_citations(xml_pubmed, xml_tree)

        obtained = ET.tostring(xml_pubmed, encoding="utf-8").decode("utf-8")

        self.assertEqual(obtained, expected)

    def test_xml_pubmed_citations_without_article_list_id(self):
        expected = (
            '<Article>'
            '<ReferenceList>'
            '<Reference>'
            '<Citation>'
            'ALLAN JD. 1976. The University of Chicago life history patterns in zooplankton. Am Nat 110: 165-180. '
            'https://10.2307/2459885.'
            '</Citation>'
            '</Reference>'
            '<Reference>'
            '<Citation>'
            '2. Kwon JA, Jeon W, Park EC, Kim JH, Kim SJ, Yoo KB, et al. Effects of disease detection on changes in '
            'smoking behavior. '
            'Yonsei Med J. 2015;56(4): 1143-9. DOI:https://doi.org/10.3349/ymj.2015.56.4.1143'
            '</Citation>'
            '</Reference>'
            '</ReferenceList>'
            '</Article>'
        )
        xml_pubmed = ET.fromstring(
            '<Article>'
            '<ReferenceList/>'
            '</Article>'
        )
        xml_tree = ET.fromstring(
            '<article xmlns:mml="http://www.w3.org/1998/Math/MathML" '
            'xmlns:xlink="http://www.w3.org/1999/xlink" '
            'article-type="research-article" dtd-version="1.1" specific-use="sps-1.9" xml:lang="en">'
            '<back>'
            '<ref-list>'
            '<title>REFERENCES</title>'
            '<ref id="B1">'
            '<label>1.</label>'
            '<mixed-citation>ALLAN JD. 1976. The University of Chicago life history patterns in zooplankton. Am Nat 110: 165-180. https://10.2307/2459885.</mixed-citation>'
            '<element-citation publication-type="journal">'
            '<person-group person-group-type="author">'
            '<name>'
            '<surname>ALLAN</surname>'
            '<given-names>JD</given-names>'
            '</name>'
            '</person-group>'
            '<article-title>The University of Chicago life history patterns in zooplankton</article-title>'
            '<source>Am Nat</source>'
            '<year>1976</year>'
            '<volume>110</volume>'
            '<page-range>165-180</page-range>'
            '</element-citation>'
            '</ref>'
            '<ref id="B2">'
            '<label>2.</label>'
            '<mixed-citation>'
            '2. Kwon JA, Jeon W, Park EC, Kim JH, Kim SJ, Yoo KB, et al. Effects of disease detection on changes in smoking behavior. Yonsei Med J. 2015;56(4): 1143-9. DOI:'
            '<ext-link ext-link-type="uri" xlink:href="https://doi.org/10.3349/ymj.2015.56.4.1143">https://doi.org/10.3349/ymj.2015.56.4.1143</ext-link>'
            '</mixed-citation>'
            '<element-citation publication-type="journal">'
            '<person-group person-group-type="author">'
            '<name>'
            '<surname>Kwon</surname>'
            '<given-names>JA</given-names>'
            '</name>'
            '<name>'
            '<surname>Jeon</surname>'
            '<given-names>W</given-names>'
            '</name>'
            '<name>'
            '<surname>Park</surname>'
            '<given-names>EC</given-names>'
            '</name>'
            '<name>'
            '<surname>Kim</surname>'
            '<given-names>JH</given-names>'
            '</name>'
            '<name>'
            '<surname>Kim</surname>'
            '<given-names>SJ</given-names>'
            '</name>'
            '<name>'
            '<surname>Yoo</surname>'
            '<given-names>KB</given-names>'
            '</name>'
            '<etal/>'
            '</person-group>'
            '<article-title>Effects of disease detection on changes in smoking behavior</article-title>'
            '<source>Yonsei Med J.</source>'
            '<year>2015</year>'
            '<volume>56</volume>'
            '<issue>4</issue>'
            '<fpage>1143</fpage>'
            '<lpage>9</lpage>'
            '<comment>'
            'DOI:'
            '<ext-link ext-link-type="uri" xlink:href="https://doi.org/10.3349/ymj.2015.56.4.1143">https://doi.org/10.3349/ymj.2015.56.4.1143</ext-link>'
            '</comment>'
            '</element-citation>'
            '</ref>'
            '</ref-list>'
            '</back>'
            '</article>'
        )

        xml_pubmed_citations(xml_pubmed, xml_tree)

        obtained = ET.tostring(xml_pubmed, encoding="utf-8").decode("utf-8")

        self.assertEqual(obtained, expected)

    def test_xml_pubmed_abstract_without_sections(self):
        self.maxDiff = None
        expected = (
            '<Article>'
            '<Abstract>'
            'Patterns of beta diversity of plankton communities in rivers have been mainly determined by '
            'hydrological factors that alter the dispersion and composition of species and traits. Rotifers in the '
            'Guamá River (eastern Amazonian River) were sampled (monthly between October 2017 and June 2019) to '
            'analyze the temporal variation of taxonomic and functional beta diversity and its partitions (turnover '
            'and nestedness) as well as the effects of temporal, environmental, and seasonal dissimilarities. '
            'Taxonomic turnover and functional nestedness over time were observed as well as functional '
            'homogenization, which was arguably due to the hypereutrophic condition of the river. There were no '
            'seasonal differences in taxonomic and functional beta diversity probably due the low environmental '
            'dissimilarity. This study demonstrated that this Guamá River stretch presented low environmental '
            'dissimilarity and hypereutrophic waters, which benefited the establishment of a community of species '
            'with high taxonomic turnover over time, but with low functional dissimilarity and loss of some functions '
            'related to the functional traits evaluated in the ecosystem. It is important to point out that temporal '
            'studies should evaluate both taxonomic and functional aspects of communities, mainly because the effect '
            'of environmental changes may be more noticeable at the functional level of communities.'
            '</Abstract>'
            '</Article>'
        )
        xml_pubmed = ET.fromstring(
            '<Article/>'
        )
        xml_tree = ET.fromstring(
            '<article xmlns:mml="http://www.w3.org/1998/Math/MathML" xmlns:xlink="http://www.w3.org/1999/xlink" '
            'article-type="research-article" dtd-version="1.1" specific-use="sps-1.9" xml:lang="en"> '
            '<front>'
            '<article-meta>'
            '<abstract>'
            '<title>Abstract</title>'
            '<p>Patterns of beta diversity of plankton communities in rivers have been mainly determined by '
            'hydrological factors that alter the dispersion and composition of species and traits. Rotifers in the '
            'Guamá River (eastern Amazonian River) were sampled (monthly between October 2017 and June 2019) to '
            'analyze the temporal variation of taxonomic and functional beta diversity and its partitions (turnover '
            'and nestedness) as well as the effects of temporal, environmental, and seasonal dissimilarities. '
            'Taxonomic turnover and functional nestedness over time were observed as well as functional '
            'homogenization, which was arguably due to the hypereutrophic condition of the river. There were no '
            'seasonal differences in taxonomic and functional beta diversity probably due the low environmental '
            'dissimilarity. This study demonstrated that this Guamá River stretch presented low environmental '
            'dissimilarity and hypereutrophic waters, which benefited the establishment of a community of species '
            'with high taxonomic turnover over time, but with low functional dissimilarity and loss of some functions '
            'related to the functional traits evaluated in the ecosystem. It is important to point out that temporal '
            'studies should evaluate both taxonomic and functional aspects of communities, mainly because the effect '
            'of environmental changes may be more noticeable at the functional level of communities. </p> '
            '</abstract>'
            '</article-meta>'
            '</front>'
            '</article>'
        )

        xml_pubmed_abstract(xml_pubmed, xml_tree)

        obtained = ET.tostring(xml_pubmed, encoding="utf-8").decode("utf-8")

        self.assertEqual(obtained, expected)

    def test_xml_pubmed_abstract_with_sections(self):
        expected = (
            '<Article>'
            '<Abstract>'
            '<AbstractText Label="BACKGROUND">Hydatid disease, a parasitic infestation caused by Echinococcus granulosus larvae, is an infectious disease endemic in different areas, such as India, Australia, and South America. The liver is well known as the organ most commonly affected by hydatid disease and may present a wide variety of complications such as hepatothoracic hydatid transit, cyst superinfection, intra-abdominal dissemination, and communication of the biliary cyst with extravasation of parasitic material into the bile duct, also called cholangiohydatidosis. Humans are considered an intermediate host, exposed to these larvae by hand-to-mouth contamination of the feces of infected dogs.</AbstractText>'
            '<AbstractText Label="AIM">This study aimed to highlight the role of endoscopic retrograde cholangiopancreatography in patients with acute cholangitis secondary to cholangiohydatidosis.</AbstractText>'
            '<AbstractText Label="METHODS">Considering the imaging findings in a 36-year-old female patient with computed tomography and magnetic resonance imaging showing a complex cystic lesion in liver segment VI, with multiple internal vesicles and a wall defect cyst that communicates with the intrahepatic biliary tree, endoscopic biliary drainage was performed by endoscopic retrograde cholangiopancreatography with papillotomy, leading to the discharge of multiple obstructive cysts and hydatid sand from the main bile duct.</AbstractText>'
            '<AbstractText Label="RESULTS">Clinical and laboratory findings improved after drainage, with hospital discharge under oral antiparasitic treatment before complete surgical resection of the hepatic hydatid cyst.</AbstractText>'
            '<AbstractText Label="CONCLUSIONS">Endoscopic retrograde cholangiopancreatography is a safe and useful method for the treatment of biliary complications of hepatic hydatid disease and should be considered the first-line procedure for biliary drainage in cases of cholangiohydatid disease involving secondary acute cholangitis.</AbstractText>'
            '</Abstract>'
            '</Article>'
        )
        xml_pubmed = ET.fromstring(
            '<Article/>'
        )
        xml_tree = ET.fromstring(
            '<article xmlns:mml="http://www.w3.org/1998/Math/MathML" xmlns:xlink="http://www.w3.org/1999/xlink" '
            'article-type="research-article" dtd-version="1.1" specific-use="sps-1.9" xml:lang="en"> '
            '<front>'
            '<article-meta>'
            '<abstract>'
            '<title>ABSTRACT</title>'
            '<sec>'
            '<title>BACKGROUND:</title>'
            '<p>Hydatid disease, a parasitic infestation caused by Echinococcus granulosus larvae, is an infectious disease endemic in different areas, such as India, Australia, and South America. The liver is well known as the organ most commonly affected by hydatid disease and may present a wide variety of complications such as hepatothoracic hydatid transit, cyst superinfection, intra-abdominal dissemination, and communication of the biliary cyst with extravasation of parasitic material into the bile duct, also called cholangiohydatidosis. Humans are considered an intermediate host, exposed to these larvae by hand-to-mouth contamination of the feces of infected dogs.</p>'
            '</sec>'
            '<sec>'
            '<title>AIM:</title>'
            '<p>This study aimed to highlight the role of endoscopic retrograde cholangiopancreatography in patients with acute cholangitis secondary to cholangiohydatidosis.</p>'
            '</sec>'
            '<sec>'
            '<title>METHODS:</title>'
            '<p>Considering the imaging findings in a 36-year-old female patient with computed tomography and magnetic resonance imaging showing a complex cystic lesion in liver segment VI, with multiple internal vesicles and a wall defect cyst that communicates with the intrahepatic biliary tree, endoscopic biliary drainage was performed by endoscopic retrograde cholangiopancreatography with papillotomy, leading to the discharge of multiple obstructive cysts and hydatid sand from the main bile duct.</p>'
            '</sec>'
            '<sec>'
            '<title>RESULTS:</title>'
            '<p>Clinical and laboratory findings improved after drainage, with hospital discharge under oral antiparasitic treatment before complete surgical resection of the hepatic hydatid cyst.</p>'
            '</sec>'
            '<sec>'
            '<title>CONCLUSIONS:</title>'
            '<p>Endoscopic retrograde cholangiopancreatography is a safe and useful method for the treatment of biliary complications of hepatic hydatid disease and should be considered the first-line procedure for biliary drainage in cases of cholangiohydatid disease involving secondary acute cholangitis.</p>'
            '</sec>'
            '</abstract>'
            '<trans-abstract xml:lang="pt">'
            '<title>RESUMO</title>'
            '<sec>'
            '<title>RACIONAL:</title>'
            '<p>A doença hidática, uma infestação parasitária causada pelas larvas de Echinococcus granulosus, é uma doença infecciosa endêmica em diferentes áreas como Índia, Austrália e América do Sul. O fígado é conhecido como o órgão mais comumente afetado pela hidatidose, podendo apresentar uma grande variedade de complicações como trânsito hidático hepato-torácico, superinfecção do cisto, disseminação intra-abdominal e comunicação do cisto biliar com extravasamento de material parasitário para o ducto biliar ou também chamada de colangio-hidatidose O ser humano é considerado um hospedeiro intermediário, exposto a essas larvas pela contaminação mão-boca das fezes de cães infectados.</p>'
            '</sec>'
            '<sec>'
            '<title>OBJETIVO:</title>'
            '<p>Destacar o papel da endoscópica por colangiopancreatografia retrógrada em pacientes com colangite aguda secundária à colangio-hidatidose.</p>'
            '</sec>'
            '<sec>'
            '<title>MÉTODOS:</title>'
            '<p>Considerando os achados de imagem, em paciente feminina de 36 anos de idade, com imagens de tomografia computadorizada e ressonância magnética mostrando uma lesão cística complexa no segmento hepático VI, com múltiplas vesículas internas e um defeito de parede cística que se comunica com a árvore biliar intra-hepática foi realizada drenagem biliar endoscópica por colangiopancreatografia retrógrada com papilotomia, levando à descarga de múltiplos cistos obstrutivos e areia hidática da via biliar principal.</p>'
            '</sec>'
            '<sec>'
            '<title>RESULTADOS:</title>'
            '<p>Os achados clínicos e laboratoriais melhoraram após a drenagem, com alta hospitalar sob tratamento antiparasitário oral antes da ressecção cirúrgica completa do cisto hidático hepático.</p>'
            '</sec>'
            '<sec>'
            '<title>CONCLUSÕES:</title>'
            '<p>A endoscópica por colangiopancreatografia retrógrada é um método seguro e útil para o tratamento das complicações biliares da hidatidose hepática, devendo ser considerado o procedimento de primeira linha para drenagem biliar nos casos de colangio-hidatidose que envolve colangite aguda secundária.</p>'
            '</sec>'
            '</trans-abstract>'
            '</article-meta>'
            '</front>'
            '</article>'
        )

        xml_pubmed_abstract(xml_pubmed, xml_tree)

        obtained = ET.tostring(xml_pubmed, encoding="utf-8").decode("utf-8")

        self.assertEqual(obtained, expected)

    def test_xml_pubmed_abstract_without_abstract(self):
        expected = (
            '<Article/>'
        )
        xml_pubmed = ET.fromstring(
            '<Article/>'
        )
        xml_tree = ET.fromstring(
            '<article xmlns:mml="http://www.w3.org/1998/Math/MathML" xmlns:xlink="http://www.w3.org/1999/xlink" '
            'article-type="research-article" dtd-version="1.1" specific-use="sps-1.9" xml:lang="en"> '
            '<front>'
            '<article-meta>'
            '</article-meta>'
            '</front>'
            '</article>'
        )

        xml_pubmed_abstract(xml_pubmed, xml_tree)

        obtained = ET.tostring(xml_pubmed, encoding="utf-8").decode("utf-8")

        self.assertEqual(obtained, expected)

    def test_xml_pubmed_other_abstract(self):
        expected = (
            '<Article>'
            '<OtherAbstract Language="pt">'
            '<AbstractText Label="RACIONAL">A doença hidática, uma infestação parasitária causada pelas larvas de Echinococcus granulosus, é uma doença infecciosa endêmica em diferentes áreas como Índia, Austrália e América do Sul. O fígado é conhecido como o órgão mais comumente afetado pela hidatidose, podendo apresentar uma grande variedade de complicações como trânsito hidático hepato-torácico, superinfecção do cisto, disseminação intra-abdominal e comunicação do cisto biliar com extravasamento de material parasitário para o ducto biliar ou também chamada de colangio-hidatidose O ser humano é considerado um hospedeiro intermediário, exposto a essas larvas pela contaminação mão-boca das fezes de cães infectados.</AbstractText>'
            '<AbstractText Label="OBJETIVO">Destacar o papel da endoscópica por colangiopancreatografia retrógrada em pacientes com colangite aguda secundária à colangio-hidatidose.</AbstractText>'
            '<AbstractText Label="MÉTODOS">Considerando os achados de imagem, em paciente feminina de 36 anos de idade, com imagens de tomografia computadorizada e ressonância magnética mostrando uma lesão cística complexa no segmento hepático VI, com múltiplas vesículas internas e um defeito de parede cística que se comunica com a árvore biliar intra-hepática foi realizada drenagem biliar endoscópica por colangiopancreatografia retrógrada com papilotomia, levando à descarga de múltiplos cistos obstrutivos e areia hidática da via biliar principal.</AbstractText>'
            '<AbstractText Label="RESULTADOS">Os achados clínicos e laboratoriais melhoraram após a drenagem, com alta hospitalar sob tratamento antiparasitário oral antes da ressecção cirúrgica completa do cisto hidático hepático.</AbstractText>'
            '<AbstractText Label="CONCLUSÕES">A endoscópica por colangiopancreatografia retrógrada é um método seguro e útil para o tratamento das complicações biliares da hidatidose hepática, devendo ser considerado o procedimento de primeira linha para drenagem biliar nos casos de colangio-hidatidose que envolve colangite aguda secundária.</AbstractText>'
            '</OtherAbstract>'
            '</Article>'
        )
        xml_pubmed = ET.fromstring(
            '<Article/>'
        )
        xml_tree = ET.fromstring(
            '<article xmlns:mml="http://www.w3.org/1998/Math/MathML" xmlns:xlink="http://www.w3.org/1999/xlink" '
            'article-type="research-article" dtd-version="1.1" specific-use="sps-1.9" xml:lang="en"> '
            '<front>'
            '<article-meta>'
            '<abstract>'
            '<title>ABSTRACT</title>'
            '<sec>'
            '<title>BACKGROUND:</title>'
            '<p>Hydatid disease, a parasitic infestation caused by Echinococcus granulosus larvae, is an infectious disease endemic in different areas, such as India, Australia, and South America. The liver is well known as the organ most commonly affected by hydatid disease and may present a wide variety of complications such as hepatothoracic hydatid transit, cyst superinfection, intra-abdominal dissemination, and communication of the biliary cyst with extravasation of parasitic material into the bile duct, also called cholangiohydatidosis. Humans are considered an intermediate host, exposed to these larvae by hand-to-mouth contamination of the feces of infected dogs.</p>'
            '</sec>'
            '<sec>'
            '<title>AIM:</title>'
            '<p>This study aimed to highlight the role of endoscopic retrograde cholangiopancreatography in patients with acute cholangitis secondary to cholangiohydatidosis.</p>'
            '</sec>'
            '<sec>'
            '<title>METHODS:</title>'
            '<p>Considering the imaging findings in a 36-year-old female patient with computed tomography and magnetic resonance imaging showing a complex cystic lesion in liver segment VI, with multiple internal vesicles and a wall defect cyst that communicates with the intrahepatic biliary tree, endoscopic biliary drainage was performed by endoscopic retrograde cholangiopancreatography with papillotomy, leading to the discharge of multiple obstructive cysts and hydatid sand from the main bile duct.</p>'
            '</sec>'
            '<sec>'
            '<title>RESULTS:</title>'
            '<p>Clinical and laboratory findings improved after drainage, with hospital discharge under oral antiparasitic treatment before complete surgical resection of the hepatic hydatid cyst.</p>'
            '</sec>'
            '<sec>'
            '<title>CONCLUSIONS:</title>'
            '<p>Endoscopic retrograde cholangiopancreatography is a safe and useful method for the treatment of biliary complications of hepatic hydatid disease and should be considered the first-line procedure for biliary drainage in cases of cholangiohydatid disease involving secondary acute cholangitis.</p>'
            '</sec>'
            '</abstract>'
            '<trans-abstract xml:lang="pt">'
            '<title>RESUMO</title>'
            '<sec>'
            '<title>RACIONAL:</title>'
            '<p>A doença hidática, uma infestação parasitária causada pelas larvas de Echinococcus granulosus, é uma doença infecciosa endêmica em diferentes áreas como Índia, Austrália e América do Sul. O fígado é conhecido como o órgão mais comumente afetado pela hidatidose, podendo apresentar uma grande variedade de complicações como trânsito hidático hepato-torácico, superinfecção do cisto, disseminação intra-abdominal e comunicação do cisto biliar com extravasamento de material parasitário para o ducto biliar ou também chamada de colangio-hidatidose O ser humano é considerado um hospedeiro intermediário, exposto a essas larvas pela contaminação mão-boca das fezes de cães infectados.</p>'
            '</sec>'
            '<sec>'
            '<title>OBJETIVO:</title>'
            '<p>Destacar o papel da endoscópica por colangiopancreatografia retrógrada em pacientes com colangite aguda secundária à colangio-hidatidose.</p>'
            '</sec>'
            '<sec>'
            '<title>MÉTODOS:</title>'
            '<p>Considerando os achados de imagem, em paciente feminina de 36 anos de idade, com imagens de tomografia computadorizada e ressonância magnética mostrando uma lesão cística complexa no segmento hepático VI, com múltiplas vesículas internas e um defeito de parede cística que se comunica com a árvore biliar intra-hepática foi realizada drenagem biliar endoscópica por colangiopancreatografia retrógrada com papilotomia, levando à descarga de múltiplos cistos obstrutivos e areia hidática da via biliar principal.</p>'
            '</sec>'
            '<sec>'
            '<title>RESULTADOS:</title>'
            '<p>Os achados clínicos e laboratoriais melhoraram após a drenagem, com alta hospitalar sob tratamento antiparasitário oral antes da ressecção cirúrgica completa do cisto hidático hepático.</p>'
            '</sec>'
            '<sec>'
            '<title>CONCLUSÕES:</title>'
            '<p>A endoscópica por colangiopancreatografia retrógrada é um método seguro e útil para o tratamento das complicações biliares da hidatidose hepática, devendo ser considerado o procedimento de primeira linha para drenagem biliar nos casos de colangio-hidatidose que envolve colangite aguda secundária.</p>'
            '</sec>'
            '</trans-abstract>'
            '</article-meta>'
            '</front>'
            '</article>'
        )

        xml_pubmed_other_abstract(xml_pubmed, xml_tree)

        obtained = ET.tostring(xml_pubmed, encoding="utf-8").decode("utf-8")

        self.assertEqual(obtained, expected)


class PubmedCitationsNestedRefListTest(unittest.TestCase):
    def test_citations_from_nested_ref_list(self):
        xml_tree = ET.fromstring(
            '<article article-type="research-article" xml:lang="en"><back>'
            '<ref-list><title>References</title>'
            '<ref-list><ref id="B1"><mixed-citation>B1. Ref.</mixed-citation><element-citation publication-type="journal"><source>Source B1</source><year>2020</year></element-citation></ref><ref id="B2"><mixed-citation>B2. Ref.</mixed-citation><element-citation publication-type="journal"><source>Source B2</source><year>2020</year></element-citation></ref></ref-list>'
            '</ref-list>'
            '</back></article>'
        )
        xml_pubmed = ET.fromstring("<Article><ReferenceList/></Article>")

        xml_pubmed_citations(xml_pubmed, xml_tree)

        self.assertEqual(
            ["B1. Ref.", "B2. Ref."],
            [c.text for c in xml_pubmed.findall(".//Citation")],
        )


class PubmedRefListWithoutTitleTest(unittest.TestCase):
    def test_citations_without_ref_list_title(self):
        xml_tree = ET.fromstring(
            '<article xml:lang="en"><back><ref-list>'
            '<ref id="B1"><mixed-citation>B1. Ref.</mixed-citation></ref>'
            '</ref-list></back></article>'
        )
        xml_pubmed = ET.Element("Article")

        xml_pubmed_title_reference_list(xml_pubmed, xml_tree)
        xml_pubmed_citations(xml_pubmed, xml_tree)

        self.assertEqual(
            '<Article><ReferenceList><Reference><Citation>B1. Ref.</Citation>'
            '</Reference></ReferenceList></Article>',
            ET.tostring(xml_pubmed, encoding="unicode"),
        )


if __name__ == '__main__':
    unittest.main()
