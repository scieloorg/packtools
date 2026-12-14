from packtools.sps.utils import xml_utils


def text_item(node, lang, **html_params):
    """{"lang", "plain_text", "html_text"} de um nó de texto.

    html_params: tags_to_keep, tags_to_keep_with_content,
    tags_to_remove_with_content, tags_to_convert_to_html
    (ver xml_utils.process_subtags).
    """
    return {
        "lang": lang,
        "plain_text": xml_utils.node_plain_text(node),
        "html_text": xml_utils.process_subtags(node, **html_params),
    }


class BaseTextNode:
    """Texto de um nó; `configure` define como gerar html_text."""

    def __init__(self, node, lang, **html_params):
        self._node = node
        self._lang = lang
        self.configure(**html_params)

    def configure(
        self,
        tags_to_keep=None,
        tags_to_keep_with_content=None,
        tags_to_remove_with_content=None,
        tags_to_convert_to_html=None,
    ):
        self.html_params = dict(
            tags_to_keep=tags_to_keep,
            tags_to_keep_with_content=tags_to_keep_with_content,
            tags_to_remove_with_content=tags_to_remove_with_content,
            tags_to_convert_to_html=tags_to_convert_to_html,
        )

    @property
    def item(self):
        return text_item(self._node, self._lang, **self.html_params)

    @property
    def plain_text(self):
        return xml_utils.node_plain_text(self._node)

    @property
    def html_text(self):
        return xml_utils.process_subtags(self._node, **self.html_params)
