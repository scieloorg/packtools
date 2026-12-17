"""
Escrita do DOCX (python-docx) a partir dos blocos já extraídos e diagramados.

Não decide medidas: larguras e alturas chegam prontas de ``layout`` (ver a
docstring de ``layout`` para o contrato e para as poucas exceções que
ficam aqui por dependerem do documento em construção).

O DOCX leva também a estrutura do PDF acessível (níveis de título, idioma,
texto alternativo, cabeçalho de tabela, itens de lista e propriedades do
documento): ver ``accessibility``. O PDF com tags é exportado por
``convert``.
"""
