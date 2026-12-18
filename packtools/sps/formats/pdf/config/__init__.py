"""
Configuração do gerador de PDF: o que se ajusta sem mexer no código.

- ``page``: página (margens, colunas, início do corpo) lida do JSON de
  layout (``default_layout.json``) e os nomes de layout de tabela/figura;
- ``styles``: papel -> nome do estilo SCL do layout.docx;
- ``labels``: textos fixos gerados pelo PDF (títulos padrão), por idioma;
- ``customization``: o que cada periódico pode ajustar (fontes, tamanhos,
  paleta, espaços, tabelas, página, logo), sempre limitado a faixas;
  esquema em ``customization.schema.json`` e exemplo em
  ``customization.example.json``;
- ``citation``: estilos CSL (``citation_styles/``) e frases que
  identificam a nota "como citar".
"""
