"""
Customização do PDF: o que um periódico pode ajustar, sempre dentro de faixas.

Sem customização o PDF sai no padrão (os valores ``default`` abaixo e o
``layout.docx``). Com ela, cada valor é validado antes de ser usado:

- número fora da faixa: vai para o limite mais próximo (aviso no log);
- tipo errado, opção que não existe, cor inválida ou com pouco contraste:
  fica o padrão (aviso no log);
- chave desconhecida: ignorada (aviso no log);
- JSON ilegível (arquivo ausente, sintaxe inválida, vazio) ou que não é
  um objeto: customização inteira ignorada, PDF no padrão (aviso no log).
  A CLI, ao contrário, recusa o arquivo (ver ``read_json``).

Assim a geração em lote não para por um ajuste visual; o log diz o que
foi corrigido.

Entrada: ``data["customization"]`` no pipeline (dict ou caminho de um
JSON) ou ``--customization`` na CLI. ``json_schema()`` descreve todas as
chaves e faixas (JSON Schema), para quem monta a customização; o mesmo
esquema está em ``customization.schema.json``, nesta pasta.

Os padrões dos espaços entre blocos vêm de duas fontes:

- os estilos do layout.docx (5.65pt depois do SCL Paragraph, 2.85pt das
  referências/autores, 8.5pt antes do SCL Abstract Title, 11.35pt depois do
  SCL Paragraph Cite As);
- as medianas de 748 PDFs publicados de 315 periódicos SciELO, medidas como
  o espaço além do normal entre duas linhas (tabelas e figuras: 14pt antes,
  11pt depois da tabela, 16,5pt depois da figura, 6pt entre legenda e
  objeto; título de seção -> texto: 5,7pt). As faixas cobrem, com folga, do
  1º ao 3º quartil entre esses periódicos.
"""

import json
import logging
import re
from pathlib import Path

logger = logging.getLogger(__name__)

SCHEMA_PATH = Path(__file__).parent / "customization.schema.json"
SCHEMA_VERSION = 1

# Fontes oferecidas: as que acompanham o LibreOffice (que converte o DOCX em
# PDF). Uma fonte ausente no servidor seria trocada por outra sem aviso.
FONTS = (
    "Noto Serif",
    "Noto Sans",
    "Liberation Serif",
    "Liberation Sans",
    "DejaVu Serif",
    "DejaVu Sans",
)

# Contraste mínimo (WCAG 2.1, o PDF é acessível): texto 4.5:1 sobre o branco;
# elementos gráficos (réguas) 3:1; fundo do cabeçalho: texto preto sobre ele 4.5:1.
TEXT_CONTRAST = 4.5
GRAPHIC_CONTRAST = 3.0

HEX = re.compile(r"^#?([0-9A-Fa-f]{6})$")
# o mesmo padrão no esquema (o "#" é opcional nos dois)
HEX_PATTERN = "^#?[0-9A-Fa-f]{6}$"


class Number:
    """Número (pt ou razão) com faixa [low, high]; fora dela, vai ao limite."""

    def __init__(self, low, high, default, description, integer=False):
        self.low, self.high, self.default = low, high, default
        self.description = description
        self.integer = integer

    def clean(self, value, where):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            logger.warning("customização %s: %r não é número; fica o padrão", where, value)
            return self.default
        if self.integer and value != int(value):
            logger.warning("customização %s: %r não é inteiro; fica o padrão", where, value)
            return self.default
        clamped = min(max(value, self.low), self.high)
        if clamped != value:
            logger.warning(
                "customização %s: %r fora da faixa %s–%s; usado %s",
                where, value, self.low, self.high, clamped,
            )
        return int(clamped) if self.integer else clamped

    def schema(self):
        out = {
            "type": "integer" if self.integer else "number",
            "minimum": self.low,
            "maximum": self.high,
            "description": self.description,
        }
        if self.default is not None:
            out["default"] = self.default
        return out


class Choice:
    """Uma entre opções fixas; outra coisa fica o padrão."""

    def __init__(self, options, default, description):
        self.options, self.default, self.description = tuple(options), default, description

    def clean(self, value, where):
        if value in self.options:
            return value
        logger.warning(
            "customização %s: %r não é uma das opções %s; fica o padrão",
            where, value, ", ".join(map(str, self.options)),
        )
        return self.default

    def schema(self):
        if all(isinstance(o, bool) for o in self.options):
            out = {"type": "boolean", "description": self.description}
        else:
            out = {"enum": list(self.options), "description": self.description}
        if self.default is not None:
            out["default"] = self.default
        return out


class Color:
    """
    Cor "#RRGGBB" com contraste mínimo; devolve "RRGGBB" (sem #) ou o padrão.

    against: "white" mede o contraste da cor sobre o branco (texto, réguas);
    "black_text" mede o do texto preto sobre a cor (fundo).
    """

    def __init__(self, minimum, against, description, default=None):
        self.minimum, self.against = minimum, against
        self.description, self.default = description, default

    def clean(self, value, where):
        match = HEX.match(value) if isinstance(value, str) else None
        if not match:
            logger.warning("customização %s: %r não é cor #RRGGBB; fica o padrão", where, value)
            return self.default
        rgb = match.group(1).upper()
        other = "FFFFFF" if self.against == "white" else "000000"
        ratio = contrast(rgb, other)
        if ratio < self.minimum:
            logger.warning(
                "customização %s: #%s tem contraste %.1f:1 (mínimo %.1f:1); fica o padrão",
                where, rgb, ratio, self.minimum,
            )
            return self.default
        return rgb

    def schema(self):
        return {
            "type": "string",
            "pattern": HEX_PATTERN,
            "description": f"{self.description} Contraste mínimo {self.minimum}:1.",
        }


def contrast(rgb_a, rgb_b):
    """Razão de contraste WCAG entre duas cores "RRGGBB"."""
    la, lb = sorted((_luminance(rgb_a), _luminance(rgb_b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _luminance(rgb):
    def channel(value):
        c = int(value, 16) / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(rgb[i : i + 2]) for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


# Grupo -> chave -> regra. default None: mantém o que vem do layout.docx /
# default_layout.json. As chaves de "page" são as do default_layout.json.
SPEC = {
    "page": {
        "page_size": Choice(("A4", "Letter"), None, "Tamanho do papel."),
        "orientation": Choice(("portrait", "landscape"), None, "Orientação da página."),
        "top_margin_pt": Number(28.35, 113.4, None, "Margem superior (1–4 cm)."),
        "bottom_margin_pt": Number(28.35, 113.4, None, "Margem inferior (1–4 cm)."),
        "left_margin_pt": Number(28.35, 113.4, None, "Margem esquerda (1–4 cm)."),
        "right_margin_pt": Number(28.35, 113.4, None, "Margem direita (1–4 cm)."),
        "header_distance_pt": Number(14.2, 56.7, None, "Distância do cabeçalho à borda (0,5–2 cm)."),
        "footer_distance_pt": Number(14.2, 56.7, None, "Distância do rodapé à borda (0,5–2 cm)."),
        "default_column_count": Number(1, 2, None, "Colunas do corpo do texto.", integer=True),
        "column_spacing_pt": Number(8, 36, None, "Espaço entre as colunas."),
        "body_start_type": Choice(
            ("continuous", "new_page"), None,
            "Corpo logo abaixo dos resumos (continuous) ou em página nova (new_page).",
        ),
    },
    "fonts": {
        "text": Choice(
            FONTS, None,
            "Fonte do texto: substitui a família serifada do layout (corpo, resumo, referências, autores).",
        ),
        "headings": Choice(
            FONTS, None,
            "Fonte dos títulos: substitui a família sem serifa do layout (títulos, afiliações, "
            "legendas, tabelas, cabeçalho e rodapé).",
        ),
    },
    "sizes": {
        "body_pt": Number(
            8, 12, None,
            "Tamanho da fonte do corpo. Os demais tamanhos do layout mudam na mesma proporção.",
        ),
        "table_cell_ratio": Number(0.75, 1.0, 0.875, "Fonte das células e notas de tabela ÷ fonte do corpo."),
        "caption_ratio": Number(0.75, 1.0, None, "Fonte das legendas ÷ fonte do corpo."),
    },
    "colors": {
        "primary": Color(TEXT_CONTRAST, "white", "Cor dos títulos (artigo, seções, resumo, categoria)."),
        "accent": Color(TEXT_CONTRAST, "white", "Cor dos links."),
        "rules": Color(GRAPHIC_CONTRAST, "white", "Cor das réguas das tabelas.", default="000000"),
        "table_header_fill": Color(
            TEXT_CONTRAST, "black_text",
            "Fundo das células do cabeçalho das tabelas (o texto continua preto).",
        ),
    },
    "spacing": {
        "paragraph_pt": Number(0, 12, 5.65, "Espaço entre parágrafos do corpo."),
        "paragraph_indent_pt": Number(0, 28, None, "Recuo da 1ª linha dos parágrafos do corpo."),
        "before_table_pt": Number(8, 20, 14, "Do texto à legenda (ou à tabela)."),
        "after_table_pt": Number(6, 18, 11, "Da tabela (ou das notas) ao texto."),
        "before_figure_pt": Number(8, 22, 14, "Do texto à figura (ou à legenda acima dela)."),
        "after_figure_pt": Number(11, 24, 16, "Da figura (ou da legenda) ao texto."),
        "caption_gap_pt": Number(2, 12, 6, "Entre a legenda e a tabela ou figura."),
        "before_section_pt": Number(6, 18, 11.35, "Antes do título de seção."),
        "after_section_pt": Number(2, 13, 5.65, "Do título de seção (ou subseção) ao texto."),
    },
    "tables": {
        "rules": Choice(
            ("horizontal", "grid"), "horizontal",
            "Réguas: só horizontais (topo, sob o cabeçalho, base) ou grade completa.",
        ),
        "header_rule": Choice((True, False), True, "Régua sob o cabeçalho da tabela."),
    },
    "figures": {
        "caption_align": Choice(("justify", "center"), "justify", "Alinhamento da legenda das figuras."),
    },
}

# Espaços de tabela e figura da segunda tentativa de conversão (ver
# pdf.generate): com os padrões (14/11/14/16pt), o LibreOffice trava em
# alguns artigos com tabela flutuante (#1402), e com estes (os anteriores
# ao #1686) a conversão sai. Substituem os da customização só nessa
# tentativa; ficam dentro das faixas de SPEC.
COMPACT_SPACING = {
    "before_table_pt": 8.5,
    "after_table_pt": 8.5,
    "before_figure_pt": 8.5,
    "after_figure_pt": 11,
}

# "logo" segue as regras de layout.logo.normalize_logo_spec (que já valida
# tamanhos e posição); aqui só se aceita o dict e o repassa.
LOGO_KEY = "logo"


def load(value=None, base_dir=None):
    """
    Customização validada: dict com todos os grupos de SPEC (valor
    ajustado ou padrão de cada chave) e "logo" (dict ou None).

    value: None, dict ou caminho de um JSON. Caminhos dentro de "logo"
    (path, fallback_path) relativos são resolvidos a partir da pasta do
    JSON (ou de base_dir, para um dict).
    """
    raw = {}
    if isinstance(value, (str, Path)):
        try:
            raw = read_json(value)
        except ValueError as exc:
            logger.warning("customização ignorada, PDF no padrão: %s", exc)
        base_dir = Path(value).parent
    elif isinstance(value, dict):
        raw = value
    elif value is not None:
        logger.warning("customização: esperado dict ou caminho de JSON, recebido %r; fica o padrão", type(value).__name__)

    out = {group: {key: rule.default for key, rule in rules.items()} for group, rules in SPEC.items()}
    out[LOGO_KEY] = None
    for group, values in raw.items():
        if group == "schema_version":
            if values != SCHEMA_VERSION:
                logger.warning(
                    "customização: schema_version %r não reconhecida (esperada %s); "
                    "as chaves conhecidas são aplicadas", values, SCHEMA_VERSION,
                )
            continue
        if group == "$schema":
            continue
        if group == LOGO_KEY:
            out[LOGO_KEY] = _logo(values, base_dir)
            continue
        if group not in SPEC:
            logger.warning("customização: grupo desconhecido %r ignorado", group)
            continue
        if not isinstance(values, dict):
            logger.warning("customização %s: esperado objeto; grupo ignorado", group)
            continue
        for key, item in values.items():
            rule = SPEC[group].get(key)
            if rule is None:
                logger.warning("customização: chave desconhecida %s.%s ignorada", group, key)
                continue
            out[group][key] = rule.clean(item, f"{group}.{key}")
    return out


def read_json(path):
    """
    Objeto JSON do arquivo; ValueError (com o motivo) se o arquivo não
    puder ser lido, não for JSON válido ou não contiver um objeto.
    """
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(f"não foi possível ler {path}: {exc.strerror or exc}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path} não é JSON válido: {exc}") from exc
    if not isinstance(raw, dict):
        raise ValueError(f"{path} deve conter um objeto JSON, não {type(raw).__name__}")
    return raw


def _logo(values, base_dir):
    if not isinstance(values, dict):
        logger.warning("customização logo: esperado objeto; ignorado")
        return None
    logo = dict(values)
    for key in ("path", "fallback_path"):
        if base_dir and isinstance(logo.get(key), str) and not Path(logo[key]).is_absolute():
            logo[key] = str(Path(base_dir) / logo[key])
    return logo


def page_overrides(custom):
    """Valores de "page" informados, nas chaves do default_layout.json (page_size vira largura/altura)."""
    page = {k: v for k, v in custom["page"].items() if v is not None}
    size = page.pop("page_size", None)
    if size is not None:
        page["page_width_pt"], page["page_height_pt"] = PAGE_SIZES[size]
    return page


PAGE_SIZES = {"A4": (595.275591, 841.889764), "Letter": (612.0, 792.0)}


def json_schema():
    """JSON Schema (draft 2020-12) da customização, gerado de SPEC."""
    groups = {
        group: {
            "type": "object",
            "additionalProperties": False,
            "properties": {key: rule.schema() for key, rule in rules.items()},
        }
        for group, rules in SPEC.items()
    }
    groups[LOGO_KEY] = {
        "type": "object",
        "description": (
            "Logo do periódico: path, fallback_path, position (left, right, full_width), "
            "max_width_mm, max_height_mm, show_title. Caminhos relativos partem da pasta do JSON."
        ),
    }
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "Customização do PDF (packtools)",
        "description": (
            "Todas as chaves são opcionais; sem elas o PDF sai no padrão. Número fora da faixa "
            "vai ao limite mais próximo; valor inválido fica o padrão (aviso no log)."
        ),
        "type": "object",
        "additionalProperties": False,
        "properties": {"$schema": {"type": "string"}, "schema_version": {"const": SCHEMA_VERSION}, **groups},
    }


if __name__ == "__main__":
    # regenera customization.schema.json
    SCHEMA_PATH.write_text(json.dumps(json_schema(), ensure_ascii=False, indent=2) + "\n")
