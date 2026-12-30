"""
XML SPS -> PDF de cada idioma (DOCX do pipeline, convertido pelo
LibreOffice), com uma segunda tentativa quando a conversão trava.

O LibreOffice pode entrar em laço com tabela flutuante (#1402), e os
espaços maiores em volta de tabelas e figuras (#1686) aumentaram esses
casos. Quando a conversão de um idioma estoura o tempo, o DOCX daquele
idioma é gerado de novo com os espaços compactos
(``config.customization.COMPACT_SPACING``) e convertido mais uma vez,
para o artigo não ficar sem PDF. Se a segunda também estourar, o erro
sobe para quem chamou.

Uso de recursos: um idioma que trava custa até duas vezes o tempo limite
de conversão; os que convertem na primeira não mudam.
"""

import logging
import os

from packtools.sps.formats.pdf import convert
from packtools.sps.formats.pdf.pipeline import pipeline_docx, pipeline_docx_by_language

logger = logging.getLogger(__name__)


def generate_pdfs(
    xml_tree,
    data,
    output_dir,
    name,
    libreoffice_binary=None,
    timeout=convert.DEFAULT_CONVERSION_TIMEOUT,
):
    """
    Gera o DOCX e o PDF de cada idioma do texto.

    Parâmetros
    ----------
    xml_tree : lxml.etree._ElementTree or lxml.etree._Element
        Artigo SPS.
    data : dict
        Opções de ``pipeline.pipeline_docx``.
    output_dir : str
        Pasta dos arquivos gerados.
    name : str
        Nome do principal (sem extensão); cada tradução recebe o idioma no
        nome (``artigo.en.pdf``), como no htmlgenerator.
    libreoffice_binary, timeout
        Como em ``convert.convert_docx_to_pdf``.

    Retorna
    -------
    generator of dict
        Por idioma, o principal primeiro: ``lang``, ``docx`` e ``pdf``
        (caminhos) e ``compact_spacing`` (True se saiu na segunda tentativa).

    Levanta
    -------
    convert.ConversionTimeoutError
        Se também a segunda tentativa estourar o tempo.
    """
    for index, (lang, document) in enumerate(pipeline_docx_by_language(xml_tree, data)):
        stem = name if index == 0 else f"{name}.{lang}"
        docx_path = os.path.join(output_dir, f"{stem}.docx")
        document.save(docx_path)
        compact = False
        try:
            pdf_path = convert.convert_docx_to_pdf(docx_path, libreoffice_binary, timeout)
        except convert.ConversionTimeoutError:
            logger.warning(
                "conversão de %s estourou %ss; gerando de novo com os espaços "
                "compactos de tabelas e figuras", docx_path, timeout,
            )
            # o principal é gerado com lang=None, como em pipeline_docx_by_language
            retry = pipeline_docx(xml_tree, {**data, "compact_spacing": True}, lang if index else None)
            retry.save(docx_path)
            pdf_path = convert.convert_docx_to_pdf(docx_path, libreoffice_binary, timeout)
            compact = True
        yield {"lang": lang, "docx": docx_path, "pdf": pdf_path, "compact_spacing": compact}
