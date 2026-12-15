def _get_texts(node):
    """Textos de node, dos descendentes e o tail de node, separados por espaço."""
    texts = [node.text.strip()] if node.text else []
    texts.extend(t for t in (_get_texts(child).strip() for child in node) if t)
    if node.tail:
        texts.append(node.tail.strip())
    return " ".join(texts)


class Body:
    def __init__(self, xmltree):
        self.xmltree = xmltree

    @property
    def main_body(self):
        return self.xmltree.find(".//body")

    @property
    def main_body_texts(self):
        return (_get_texts(node) for node in self.main_body.xpath("*"))
