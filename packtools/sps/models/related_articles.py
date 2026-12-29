"""<related-article> do article (front, body, back) e dos sub-articles.

Módulo antigo, mantido para scms-upload; prefira
:mod:`packtools.sps.models.v2.related_articles`.
"""

XLINK_HREF = "{http://www.w3.org/1999/xlink}href"


class RelatedItems:
    def __init__(self, xmltree):
        self.xmltree = xmltree

    @property
    def related_articles(self):
        """Atributos de cada <related-article>; xlink:href vira "href"."""
        for node in self.xmltree.xpath(
            "./front//related-article | ./body//related-article"
            " | ./back//related-article | ./sub-article//related-article"
        ):
            yield {
                ("href" if name == XLINK_HREF else name): value
                for name, value in node.attrib.items()
            }
