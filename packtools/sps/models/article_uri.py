class ArticleUri:
    def __init__(self, xmltree):
        self._xmltree = xmltree

    @property
    def all_uris(self):
        """{sci_arttext|sci_abstract|sci_pdf: xlink:href} dos <self-uri>"""
        uris = {}
        for node in self._xmltree.findall(".//self-uri"):
            href = node.attrib["{http://www.w3.org/1999/xlink}href"]
            uris.update({key: href for key in ("sci_arttext", "sci_abstract", "sci_pdf") if key in href})
        return uris
