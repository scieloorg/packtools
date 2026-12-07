# PMC: @id obrigatório em fn, mml:math, related-article e sub-article.
# https://pmc.ncbi.nlm.nih.gov/tagging-guidelines/article/tags/ (#el-fn, #el-math, #el-relart, #el-subart)
from itertools import count

MML_MATH = "{http://www.w3.org/1998/Math/MathML}math"
PREFIXES = {"fn": "fn", MML_MATH: "math", "related-article": "ra", "sub-article": "s"}


def xml_pmc_ids(xml_tree):
    """Dá um @id novo, que não repete os existentes, a cada um desses elementos sem @id."""
    used = set(xml_tree.xpath("//@id"))
    numbers = {prefix: count(1) for prefix in PREFIXES.values()}
    for node in xml_tree.iter(*PREFIXES):
        if not node.get("id"):
            prefix = PREFIXES[node.tag]
            new_id = next(f"{prefix}{n}" for n in numbers[prefix] if f"{prefix}{n}" not in used)
            used.add(new_id)
            node.set("id", new_id)
