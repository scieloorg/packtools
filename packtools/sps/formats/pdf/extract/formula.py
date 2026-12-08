"""
Fórmulas: conversão MathML -> OMML, ``<inline-formula>``/``<mml:math>`` e
``<disp-formula>``.
"""

import copy
import logging
import re

import mathml2omml
from mathml2omml.op_dict import OP_DICT

from lxml import etree

from packtools.sps.formats.pdf.extract.flow import flow, paragraph
from packtools.sps.formats.pdf.extract.graphic import best, figure_block, graphics, handle_inline
from packtools.sps.formats.pdf.extract.inline import inlines
from packtools.sps.formats.pdf.extract.registry import block_handler, inline_handler
from packtools.sps.formats.pdf.extract.runs import MATHML, tag, text_runs
from packtools.sps.formats.pdf.extract.title import after_runs, caption_runs

logger = logging.getLogger(__name__)


# -----------------
# MathML -> OMML (o formato de fórmula do Word)
# -----------------


_OMML_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
_W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

# com <m:nor/> o LibreOffice escreve parêntese e chave com barra: "\(", "\{"
_BRACKETS = re.compile(r"([(){}]+)")

# número de <mn>: dígitos com separador decimal ou de milhar ("1.96", "1,5")
_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")

# mathml2omml 0.0.2 fecha <m:groupChrPr> com </m:groupChr> (XML inválido)
_UNCLOSED_GROUP_CHR_PR = re.compile(
    r'(<m:groupChrPr><m:chr m:val="[^"]*"/><m:pos m:val="(?:top|bot)"/>)</m:groupChr>'
)

# caracteres que o LibreOffice desenha certo em <m:bar>/<m:acc>; "˜", "∼" e "·" sairiam como apóstrofo
_BAR_CHARS = {"¯", "ˉ", "―", "-", "−", "_", "̅"}
_ACCENT_CHARS = {
    "→": "→",
    "^": "^",
    "̂": "̂",
    "~": "~",
    "̃": "̃",
    "˜": "~",
    "∼": "~",
    "̇": "̇",
    "˙": "˙",
    "·": "˙",
    "̈": "̈",
    "¨": "¨",
    "`": "`",
    "´": "´",
}


def detached_copy(element):
    """
    Cópia independente de um elemento, sem o tail.

    Parâmetros
    ----------
    element : lxml.etree._Element
        Elemento do XML do artigo.

    Retorna
    -------
    lxml.etree._Element
        Nova árvore com o mesmo conteúdo. A conversão de fórmula precisa
        alterar o MathML (normalizações abaixo) e o XML do artigo não pode
        mudar; esta é a única cópia feita na extração.
    """
    return etree.fromstring(etree.tostring(element, with_tail=False))


def normalize_empty_base_superscripts(math_element):
    """Funde um `<msup>` de base vazia (`<mrow/>`) com o irmão anterior, evitando um glyph de caixa vazia na conversão.

    Args:
        math_element (lxml.etree._Element): The `<mml:math>` node.

    Returns:
        lxml.etree._Element: A copy of `math_element` (see detached_copy)
        with the fix applied wherever the pattern is found.
    """
    root = detached_copy(math_element)
    # lista materializada antes de mutar: iterar e mover na mesma passada pula item alternado
    candidate_msups = [
        el
        for el in root.iter()
        if isinstance(el.tag, str) and etree.QName(el).localname == "msup"
    ]
    for msup in candidate_msups:
        children = list(msup)
        if len(children) != 2:
            continue
        base = children[0]
        if (
            etree.QName(base).localname != "mrow"
            or len(base)
            or (base.text or "").strip()
        ):
            continue
        previous = msup.getprevious()
        if previous is None:
            continue
        parent = msup.getparent()
        parent.remove(previous)
        msup.replace(base, previous)
    return root


# elementos em que os filhos ficam lado a lado, como numa linha
_ROW_TAGS = ("math", "mrow", "mtd", "mstyle", "mpadded", "mphantom", "menclose", "msqrt")


def _is_empty_mrow(element):
    return (
        etree.QName(element).localname == "mrow"
        and len(element) == 0
        and not (element.text or "").strip()
    )


def _subscript_holder(msub):
    """O nó que põe ``msub`` como índice de ``<msub>``/``<msubsup>``, ou None.

    É o próprio ``msub`` ou um ``<mrow>`` que só o contém."""
    node = msub
    parent = node.getparent()
    while parent is not None and etree.QName(parent).localname == "mrow" and len(parent) == 1:
        node, parent = parent, parent.getparent()
    if (
        parent is not None
        and etree.QName(parent).localname in ("msub", "msubsup")
        and parent.index(node) == 1
    ):
        return node
    return None


def normalize_empty_base_subscripts(math_element):
    """Trata, no lugar, o ``<msub>`` de base vazia (``<mrow/>``), que o
    mathml2omml converte numa caixa vazia (❑).

    Índice de outro ``<msub>``/``<msubsup>`` (ψ̃ com índice ``{}_{m,g,j}``):
    o ``<msub>`` dá lugar ao próprio índice.

    Numa linha, depois de outro elemento (σ_{yy} seguido de ``{}_e``): o
    elemento anterior vira a base, como em normalize_empty_base_superscripts.

    Nos demais casos (base de ``<msup>`` ou de ``<mover>``, expoente de
    ``<msup>``, começo da linha): a base vira um ``<mtext>`` só com
    ZERO WIDTH SPACE, que não aparece e não deixa a base vazia.

    Args:
        math_element (lxml.etree._Element):
            A cópia do ``<mml:math>`` feita por normalize_empty_base_superscripts,
            alterada no lugar.

    Returns:
        lxml.etree._Element: o próprio ``math_element``.
    """
    # lista materializada antes de mutar (ver normalize_empty_base_superscripts)
    empty_base_msubs = [
        el
        for el in math_element.iter()
        if isinstance(el.tag, str)
        and etree.QName(el).localname == "msub"
        and len(el) == 2
        and _is_empty_mrow(el[0])
    ]
    for msub in empty_base_msubs:
        holder = _subscript_holder(msub)
        if holder is not None:
            holder.getparent().replace(holder, msub[1])
            continue
        previous = msub.getprevious()
        if previous is not None and etree.QName(msub.getparent()).localname in _ROW_TAGS:
            msub.getparent().remove(previous)
            msub.replace(msub[0], previous)
            continue
        invisible_base = etree.Element(etree.QName(etree.QName(msub).namespace, "mtext"))
        invisible_base.text = "\u200b"
        msub.replace(msub[0], invisible_base)
    return math_element


def _is_empty_script(element):
    """``<none/>`` ou ``<mrow/>`` sem conteúdo: posição vazia de ``<mmultiscripts>``."""
    name = etree.QName(element).localname
    return name == "none" or (
        name == "mrow" and len(element) == 0 and not (element.text or "").strip()
    )


def normalize_multiscripts(math_element):
    """
    Reescreve cada ``<mmultiscripts>`` com ``msub``, ``msup`` e ``msubsup``, no lugar.

    Parâmetros
    ----------
    math_element : lxml.etree._Element
        A cópia do ``<mml:math>`` feita por normalize_empty_base_superscripts,
        alterada no lugar.

    Retorna
    -------
    lxml.etree._Element
        O mesmo ``math_element``.

    Notas
    -----
    O mathml2omml converte ``<mmultiscripts>`` em ``<m:sPre>`` com
    ``<m:sSubSup>`` aninhados; cada posição vazia (``<none/>``, ``<mrow/>``)
    vira uma caixa e os índices à direita somem: "k² = □□" no lugar de
    "k² = k_x² + k_y² + k_z²" (rbef-48-e20250547). Cada par (subscrito,
    sobrescrito) é uma coluna, e os pares se aninham em ordem para que a
    coluna de cada índice se mantenha: os pares à direita passam para
    ``msub``/``msup``/``msubsup`` (``T_i{}^j`` não vira ``T_i^j``), sem a
    posição vazia; os pares à esquerda continuam em ``<mmultiscripts>``,
    um por par, com ``<mtext/>`` (que o LibreOffice não desenha) na
    posição vazia. Base vazia com índice à
    esquerda logo depois de outro elemento é índice desse elemento: "p"
    seguido de ``<mmultiscripts><mrow/><mprescripts/><mi>f</mi>`` é "p_f"
    (lajss-23-9-e9098).
    """
    namespace = etree.QName(math_element).namespace

    def make(name):
        return etree.Element(f"{{{namespace}}}{name}" if namespace else name)

    def attach(base, sub, sup):
        if sub is not None and sup is not None:
            name, scripts = "msubsup", [sub, sup]
        elif sub is not None:
            name, scripts = "msub", [sub]
        elif sup is not None:
            name, scripts = "msup", [sup]
        else:
            return base
        element = make(name)
        element.extend([base] + scripts)
        return element

    def pairs(scripts):
        """Pares (subscrito, sobrescrito), com None na posição vazia; pares vazios saem."""
        found = []
        for sub, sup in zip(scripts[0::2], scripts[1::2]):
            sub = None if _is_empty_script(sub) else sub
            sup = None if _is_empty_script(sup) else sup
            if sub is not None or sup is not None:
                found.append((sub, sup))
        return found

    # lista materializada antes de mutar (ver normalize_empty_base_superscripts)
    candidates = [
        el
        for el in math_element.iter()
        if isinstance(el.tag, str) and etree.QName(el).localname == "mmultiscripts"
    ]
    for multi in candidates:
        children = [c for c in multi if isinstance(c.tag, str)]
        if not children:
            continue
        base, rest = children[0], children[1:]
        names = [etree.QName(c).localname for c in rest]
        cut = names.index("mprescripts") if "mprescripts" in names else len(rest)
        post, pre = pairs(rest[:cut]), pairs(rest[cut + 1 :])
        if _is_empty_script(base):
            previous = multi.getprevious()
            if not post and previous is not None and isinstance(previous.tag, str):
                multi.getparent().remove(previous)
                previous.tail = None
                base, post, pre = previous, pre, []
            else:
                base = make("mtext")
        new = base
        for sub, sup in post:
            new = attach(new, sub, sup)
        for sub, sup in reversed(pre):
            prescripted = make("mmultiscripts")
            prescripted.extend(
                [
                    new,
                    make("mprescripts"),
                    make("mtext") if sub is None else sub,
                    make("mtext") if sup is None else sup,
                ]
            )
            new = prescripted
        new.tail = multi.tail
        multi.getparent().replace(multi, new)
    return math_element


def _strip_namespace(element):
    """
    Remove o prefixo de namespace de cada tag, no lugar.

    O parser SAX do mathml2omml espera nomes locais puros (`math`, não
    `{...}math`). Recebe a cópia feita por normalize_empty_base_superscripts,
    então pode alterá-la sem copiar de novo.
    """
    for el in element.iter():
        if isinstance(el.tag, str) and "}" in el.tag:
            el.tag = el.tag.split("}", 1)[1]
    etree.cleanup_namespaces(element)
    return element


def _normalize_plain_style_runs(omml_element):
    """LibreOffice não quebra linha entre linhas de m:m/m:eqArr quando o
    último run de uma linha tem `<m:sty m:val="p"/>`, e troca "-", "[",
    "|", "*" e outros por um glyph inválido; troca por `<m:nor/>` (mesmo
    significado - texto normal, sem itálico) em todo o documento.

    Parênteses e chaves são a exceção: com `<m:nor/>` o LibreOffice os
    escreve com barra, "ln \\( P R R \\)" (vem de `<mo stretchy="false">`)
    e "concentration \\(mg/L\\)" (vem de `<mtext>`, que o mathml2omml já
    gera com `<m:nor/>`); com `m:sty p` saem certos, também no fim da
    linha. O run de texto que os contém é dividido, e só eles ficam com
    `m:sty p`.

    Números (`<mn>`) também ficam com `m:sty p`: o LibreOffice alinha à
    esquerda o numerador, o denominador ou a célula de matriz que começa
    com um run `<m:nor/>` (#1489), e os dígitos não sofrem dos defeitos
    acima.
    """
    m = f"{{{_OMML_NS}}}"
    for run in list(omml_element.iter(f"{m}r")):
        rpr = run.find(f"{m}rPr")
        if rpr is None:
            continue
        sty = rpr.find(f"{m}sty")
        text = "".join(t.text or "" for t in run.iter(f"{m}t"))
        if sty is not None and sty.get(f"{m}val") == "p" and not _NUMBER.fullmatch(text):
            rpr.remove(sty)
            etree.SubElement(rpr, f"{m}nor")
        if rpr.find(f"{m}nor") is not None:
            _split_brackets(run)
    return omml_element


def _split_brackets(run):
    """Divide um run `<m:nor/>` para que parênteses e chaves fiquem em runs `m:sty p` (ver _normalize_plain_style_runs)."""
    m = f"{{{_OMML_NS}}}"
    text = "".join(t.text or "" for t in run.iter(f"{m}t"))
    if not _BRACKETS.search(text):
        return
    parts = []
    for piece in _BRACKETS.split(text):
        if not piece:
            continue
        part = etree.Element(f"{m}r")
        rpr = copy.deepcopy(run.find(f"{m}rPr"))
        for style in rpr.findall(f"{m}sty") + rpr.findall(f"{m}nor"):
            rpr.remove(style)
        part.append(rpr)
        if _BRACKETS.fullmatch(piece):
            etree.SubElement(rpr, f"{m}sty").set(f"{m}val", "p")
        else:
            etree.SubElement(rpr, f"{m}nor")
        t = etree.SubElement(part, f"{m}t")
        t.text = piece
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        parts.append(part)
    parent = run.getparent()
    index = parent.index(run)
    parent.remove(run)
    for offset, part in enumerate(parts):
        parent.insert(index + offset, part)


def _is_accent(mover, overscript):
    """
    Se o índice de ``<mover>`` é acento, e não anotação.

    O ``@accent`` do ``<mover>`` decide; sem ele, o do ``<mo>`` do índice;
    sem nenhum dos dois, o dicionário de operadores (o do mathml2omml),
    como manda a especificação MathML. ``<mtext>`` e ``<mi>`` são anotação.
    """
    if mover.get("accent") is not None:
        return mover.get("accent") == "true"
    if etree.QName(overscript).localname != "mo":
        return False
    if overscript.get("accent") is not None:
        return overscript.get("accent") == "true"
    # sem @form, postfix primeiro: é nessa forma que o dicionário marca acento ("^" infixo não é)
    char = (overscript.text or "").strip()
    forms = ["postfix", "infix", "prefix"]
    if overscript.get("form") in forms:
        forms.remove(overscript.get("form"))
        forms.insert(0, overscript.get("form"))
    for form in forms:
        if (char, form) in OP_DICT:
            return OP_DICT[(char, form)].get("accent") is True
    return False


def normalize_mover_accents(math_element):
    """
    Marca o índice de barra ou acento de cada ``<mover>`` para o mathml2omml, no lugar.

    Parâmetros
    ----------
    math_element : lxml.etree._Element
        A cópia do ``<mml:math>`` feita por normalize_empty_base_superscripts,
        alterada no lugar.

    Retorna
    -------
    lxml.etree._Element
        O mesmo ``math_element``.

    Notas
    -----
    O mathml2omml escolhe entre ``<m:groupChr>`` e ``<m:limUpp>`` pelo
    ``<mo>`` do índice (esticável e acento no dicionário de operadores) e
    ignora o ``@accent`` do ``<mover>``; o OMML que sai não diz mais se o
    índice era acento ou anotação. Aqui, só para os caracteres de
    _BAR_CHARS e _ACCENT_CHARS: o acento vira ``<mo stretchy="true"
    accent="true">`` (sai ``<m:groupChr>``, que _normalize_group_chars
    troca por ``<m:bar>`` ou ``<m:acc>``) e o ``<mo>`` da anotação ganha
    ``accent="false"`` (sai ``<m:limUpp>``, com o sinal acima da base,
    como em ``<mover accent="false"><mi>x</mi><mo>−</mo></mover>``).
    """
    chars = _BAR_CHARS | _ACCENT_CHARS.keys()
    for mover in list(math_element.iter()):
        if not isinstance(mover.tag, str) or etree.QName(mover).localname != "mover":
            continue
        children = [c for c in mover if isinstance(c.tag, str)]
        if len(children) != 2:
            continue
        overscript = children[1]
        if len(overscript) or (overscript.text or "").strip() not in chars:
            continue
        if _is_accent(mover, overscript):
            overscript.tag = etree.QName(etree.QName(overscript).namespace, "mo").text
            overscript.set("stretchy", "true")
            overscript.set("accent", "true")
        elif etree.QName(overscript).localname == "mo":
            overscript.set("accent", "false")
    return math_element


def _close_group_chr_pr(omml_str):
    """Fecha o ``<m:groupChrPr>`` que o mathml2omml deixa aberto (ver _UNCLOSED_GROUP_CHR_PR)."""
    return _UNCLOSED_GROUP_CHR_PR.sub(r"\1</m:groupChrPr>", omml_str)


def _normalize_group_chars(omml_element):
    """
    Troca o ``<m:groupChr>`` de barra ou acento acima da base por ``<m:bar>`` ou ``<m:acc>``.

    Parâmetros
    ----------
    omml_element : lxml.etree._Element
        O ``<m:oMath>``, alterado no lugar.

    Retorna
    -------
    lxml.etree._Element
        O mesmo ``omml_element``.

    Notas
    -----
    O mathml2omml converte ``<mover>`` de acento em ``<m:groupChr>``
    quando o ``<mo>`` é esticável e em ``<m:limUpp>`` quando não é;
    normalize_mover_accents leva para ``<m:groupChr>`` todo acento cujo
    caractere está em _BAR_CHARS ou _ACCENT_CHARS. No LibreOffice, "P̄R"
    (a24.xml, Eq. 5) sai com um traço curto acima do centro, e o acento
    combinante ("̃", "̇") de ``<m:limUpp>`` sai sobre um círculo
    pontilhado (aabc-98-02-e20250518); com ``<m:bar>`` e ``<m:acc>`` saem
    sobre a base inteira.
    """
    m = f"{{{_OMML_NS}}}"
    val = f"{m}val"
    for element in list(omml_element.iter(f"{m}groupChr")):
        base = element.find(f"{m}e")
        char = element.find(f"{m}groupChrPr/{m}chr")
        pos = element.find(f"{m}groupChrPr/{m}pos")
        if base is None or char is None or pos is None or pos.get(val) != "top":
            continue
        char = char.get(val)
        if char in _BAR_CHARS:
            new = etree.Element(f"{m}bar")
            etree.SubElement(etree.SubElement(new, f"{m}barPr"), f"{m}pos").set(val, "top")
        elif char in _ACCENT_CHARS:
            new = etree.Element(f"{m}acc")
            etree.SubElement(etree.SubElement(new, f"{m}accPr"), f"{m}chr").set(
                val, _ACCENT_CHARS[char]
            )
        else:
            continue
        new.append(base)
        element.getparent().replace(element, new)
    return omml_element


def _normalize_radicals(omml_element):
    """
    Completa cada ``<m:rad>`` sem ``<m:deg>``, como o mathml2omml gera para ``<msqrt>``.

    Parâmetros
    ----------
    omml_element : lxml.etree._Element
        O ``<m:oMath>``, alterado no lugar.

    Retorna
    -------
    lxml.etree._Element
        O mesmo ``omml_element``.

    Notas
    -----
    O schema OMML exige ``<m:deg>`` (índice da raiz) antes de ``<m:e>``;
    raiz quadrada leva ``<m:deg/>`` vazio e ``<m:radPr><m:degHide m:val="1"/>``.
    Sem eles o LibreOffice desenha um índice vazio e não mostra o radicando:
    "U = ⁿ√□" no lugar de "U = √(Σ nᵢ²)" (a1.xml, Table S1).
    """
    deg_tag = f"{{{_OMML_NS}}}deg"
    rad_pr_tag = f"{{{_OMML_NS}}}radPr"
    for rad in omml_element.iter(f"{{{_OMML_NS}}}rad"):
        if rad.find(deg_tag) is not None:
            continue
        rad_pr = rad.find(rad_pr_tag)
        if rad_pr is None:
            rad_pr = etree.Element(rad_pr_tag)
            rad.insert(0, rad_pr)
        etree.SubElement(rad_pr, f"{{{_OMML_NS}}}degHide").set(
            f"{{{_OMML_NS}}}val", "1"
        )
        rad_pr.addnext(etree.Element(deg_tag))
    return omml_element


def _hide_empty_nary_limits(omml_element):
    """
    Esconde o limite vazio de cada ``<m:nary>`` (somatório, integral) com um só limite.

    Parâmetros
    ----------
    omml_element : lxml.etree._Element
        O ``<m:oMath>``, alterado no lugar.

    Retorna
    -------
    lxml.etree._Element
        O mesmo ``omml_element``.

    Notas
    -----
    De ``<munder>``, ``<mover>``, ``<msub>`` e ``<msup>`` com operador
    n-ário como base, o mathml2omml gera ``<m:nary>`` com o outro limite
    vazio (``<m:sup>`` ou ``<m:sub>``), sem ``<m:supHide>``/``<m:subHide>``
    no ``<m:naryPr>``. O LibreOffice desenha o limite vazio como "❑"
    acima ou abaixo do operador (a26.xml, Eqs. 10 e 11).

    Só o limite sem texto e sem elementos filhos é escondido: um limite
    sem texto pode desenhar algo, como os parênteses de ``<m:d>`` vindos
    de ``<mfenced/>``.
    """
    m = f"{{{_OMML_NS}}}"
    for nary in omml_element.iter(f"{m}nary"):
        nary_pr = nary.find(f"{m}naryPr")
        if nary_pr is None:
            nary_pr = etree.Element(f"{m}naryPr")
            nary.insert(0, nary_pr)
        # ordem do schema em naryPr: chr, limLoc, grow, subHide, supHide, ctrlPr
        for limit, hide in (("sub", "subHide"), ("sup", "supHide")):
            element = nary.find(f"{m}{limit}")
            if element is None or len(element) or "".join(element.itertext()).strip():
                continue
            if nary_pr.find(f"{m}{hide}") is not None:
                continue
            flag = etree.Element(f"{m}{hide}")
            flag.set(f"{m}val", "1")
            ctrl_pr = nary_pr.find(f"{m}ctrlPr")
            if ctrl_pr is None:
                nary_pr.append(flag)
            else:
                ctrl_pr.addprevious(flag)
    return omml_element


def _fill_empty_matrix_cells(omml_element):
    """
    Põe um espaço de largura zero em cada célula sem texto de ``<m:m>``.

    Parâmetros
    ----------
    omml_element : lxml.etree._Element
        O ``<m:oMath>``, alterado no lugar.

    Retorna
    -------
    lxml.etree._Element
        O mesmo ``omml_element``.

    Notas
    -----
    ``<mtd/>`` vazio (a 1ª coluna das linhas de continuação de uma equação
    alinhada) vira ``<m:e>`` sem texto. O LibreOffice descarta essa célula
    ao montar a matriz: a linha fica com uma coluna a menos e a matriz
    inteira sai com "¿", o marcador de erro de sintaxe (aabc-98-02-e20250518).
    Espaço comum, não separável ou fino e ``<m:phant>`` também são
    descartados; o espaço de largura zero em run ``m:nor`` fica, sem ocupar
    lugar.
    """
    m = f"{{{_OMML_NS}}}"
    for row in omml_element.iter(f"{m}mr"):
        for cell in row.findall(f"{m}e"):
            if "".join(cell.itertext()).strip():
                continue
            target = cell.find(f"{m}box/{m}e")
            run = etree.SubElement(cell if target is None else target, f"{m}r")
            etree.SubElement(etree.SubElement(run, f"{m}rPr"), f"{m}nor")
            etree.SubElement(run, f"{m}t").text = "\u200b"
    return omml_element


def match_paragraph_font(omml_element, size_pt, font_name):
    """Define w:sz/w:szCs/w:rFonts em cada run do OMML, a partir do estilo do parágrafo.

    Args:
        omml_element (lxml.etree._Element): The `<m:oMath>` node, mutated in place.
        size_pt (float): Target font size in points (e.g. `paragraph.style.font.size.pt`).
        font_name (str): Target font family (e.g. `paragraph.style.font.name`).

    Returns:
        lxml.etree._Element: The same `omml_element`, for chaining.
    """
    half_points = str(int(round(size_pt * 2)))
    r_tag = f"{{{_OMML_NS}}}r"
    rpr_tag = f"{{{_OMML_NS}}}rPr"
    w_val_attr = f"{{{_W_NS}}}val"
    for run in omml_element.iter(r_tag):
        # w:rPr é irmão de m:rPr dentro de m:r (schema CT_R), não filho dele
        w_rpr = etree.Element(f"{{{_W_NS}}}rPr", nsmap={"w": _W_NS})
        etree.SubElement(w_rpr, f"{{{_W_NS}}}sz").set(w_val_attr, half_points)
        etree.SubElement(w_rpr, f"{{{_W_NS}}}szCs").set(w_val_attr, half_points)
        rfonts = etree.SubElement(w_rpr, f"{{{_W_NS}}}rFonts")
        for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
            rfonts.set(f"{{{_W_NS}}}{attr}", font_name)

        m_rpr = run.find(rpr_tag)
        insert_at = list(run).index(m_rpr) + 1 if m_rpr is not None else 0
        run.insert(insert_at, w_rpr)
    return omml_element


def _formula_id(math_element):
    """``@id`` do ``<mml:math>`` ou do elemento que o contém (``<disp-formula>``, ``<inline-formula>``), para o log."""
    for element in (math_element, math_element.getparent()):
        if element is not None and element.get("id"):
            return element.get("id")
    return "sem id"


def mathml_to_omml(math_element):
    """Converte um nó `<mml:math>` em `<m:oMath>` (OOXML), pronto para `paragraph._p.append(...)`.

    Args:
        math_element (lxml.etree._Element): The `<mml:math>` node to convert.

    Returns:
        lxml.etree._Element, or None if the MathML uses a construct
        mathml2omml doesn't support - callers should fall back to
        flattened text instead of propagating the exception. The failure
        is logged as a warning, since the formula then prints as text.
    """
    try:
        normalized = normalize_mover_accents(
            normalize_multiscripts(
                normalize_empty_base_subscripts(
                    normalize_empty_base_superscripts(math_element)
                )
            )
        )
        stripped = _strip_namespace(normalized)
        mathml_str = etree.tostring(stripped, encoding="unicode", with_tail=False)
        omml_str = mathml2omml.convert(mathml_str)
    except Exception as exc:
        logger.warning(
            "fórmula %s renderizada como texto: o mathml2omml não a converte (%s: %s)",
            _formula_id(math_element),
            type(exc).__name__,
            exc,
        )
        return None

    omml_str = _close_group_chr_pr(omml_str)
    omml_str = omml_str.replace("<m:oMath>", f'<m:oMath xmlns:m="{_OMML_NS}">', 1)
    try:
        omml = etree.fromstring(omml_str.encode("utf-8"))
    except etree.XMLSyntaxError as exc:
        logger.warning(
            "fórmula %s renderizada como texto: o mathml2omml gera OMML inválido (%s)",
            _formula_id(math_element),
            exc,
        )
        return None
    omml = _normalize_group_chars(omml)
    omml = _normalize_radicals(_normalize_plain_style_runs(omml))
    return _fill_empty_matrix_cells(_hide_empty_nary_limits(omml))


# -----------------
# ``<inline-formula>`` e ``<mml:math>``: fórmula no meio do texto.
# -----------------
# `formula_runs` é reaproveitado por ``<disp-formula>`` (abaixo).


@inline_handler("inline-formula", "math")
def formula_runs(node, fmt=frozenset()):
    """
    Converte uma fórmula em runs.

    Parâmetros
    ----------
    node : lxml.etree._Element
        ``<inline-formula>``, ``<disp-formula>`` ou o próprio ``<mml:math>``.
    fmt : frozenset of str, opcional
        Formatos ativos (usados só no texto de reserva).

    Retorna
    -------
    list of dict
        ``[{"omml": ...}]`` quando o MathML converte; senão o texto do
        ``<tex-math>`` ou do próprio MathML (nunca vazio por falha de
        conversão); sem MathML nem TeX com texto, uma única imagem, a
        melhor das representações (ver graphic.best); sem imagem, o
        conteúdo genérico.
    """
    math = node if tag(node) == "math" else next(node.iter(MATHML + "math"), None)
    if math is not None:
        omml = mathml_to_omml(math)
        if omml is not None:
            return [{"omml": omml}]
    tex = next((e for e in node.iter() if tag(e) == "tex-math"), None)
    for source in (tex, math):
        text = _formula_text(source)
        if text:
            return text_runs(text, fmt)
    image = best(e for e in node.iter() if tag(e) in ("graphic", "inline-graphic"))
    if image is not None:
        return handle_inline(image, fmt)
    return inlines(node, fmt)


def _formula_text(element):
    """Texto de ``<tex-math>`` ou ``<mml:math>``, com os espaços normalizados; "" se não houver elemento."""
    return " ".join("".join(element.itertext()).split()) if element is not None else ""


def _has_formula(node):
    """True se ``<disp-formula>`` tem ``<mml:math>`` ou ``<tex-math>`` com conteúdo."""
    return any(tag(e) in ("math", "tex-math") and _formula_text(e) for e in node.iter())


# -----------------
# ``<disp-formula>``: fórmula em destaque.
# -----------------


# dentro de texto (título, célula de tabela) a fórmula em destaque vira fórmula inline
inline_handler("disp-formula")(formula_runs)


@block_handler("disp-formula")
def handle_disp_formula(node, ctx):
    """
    Converte uma fórmula em destaque.

    Parâmetros
    ----------
    node : lxml.etree._Element
        ``<disp-formula>``.
    ctx : dict
        Contexto.

    Retorna
    -------
    list of dict
        Conforme o conteúdo:

        - MathML convertido: bloco ``formula`` (OMML) com o rótulo depois;
        - MathML/TeX sem conversão: parágrafo com o texto da fórmula e o rótulo;
        - só imagem (ou MathML/TeX vazio e imagem): figura com o rótulo como legenda;
        - outro conteúdo: fluxo genérico.
    """
    if _has_formula(node):
        runs = formula_runs(node, ctx["fmt"])
        if "omml" in runs[0]:
            return [{"type": "formula", "runs": runs + after_runs(node)}]
        return paragraph(runs + after_runs(node), ctx)
    images = graphics(node)
    if images:
        return [figure_block(node, images[0], caption=caption_runs(node))]
    return flow(node, ctx)
