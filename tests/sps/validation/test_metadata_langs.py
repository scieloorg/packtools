import unittest

from lxml import etree

from packtools.sps.validation.metadata_langs import (
    MetadataLanguagesValidation,
    metadata_by_lang,
)
from tests.sps.validation.rules_for_tests import rules as rules_for

RULES = rules_for("article_languages", "metadata_languages_rules")

TITLE = "<title-group><article-title>Título</article-title></title-group>"
ABSTRACT = "<abstract><p>Resumo</p></abstract>"
KWD = '<kwd-group xml:lang="pt"><kwd>Palavra</kwd></kwd-group>'


def article(meta, sub_articles="", lang="pt"):
    return (
        f'<article article-type="research-article" xml:lang="{lang}">\n'
        "<front><article-meta>\n"
        f"{meta}\n"
        "</article-meta></front>\n"
        f"{sub_articles}"
        "</article>"
    )


def validate(xml, error_level=None):
    return list(
        MetadataLanguagesValidation(etree.fromstring(xml)).validate(
            error_level or RULES["error_level"]
        )
    )


class MetadataLanguagesTest(unittest.TestCase):
    def test_valid(self):
        self.assertEqual([], validate(article(TITLE + ABSTRACT + KWD)))

    def test_valid_without_abstract_and_keywords(self):
        self.assertEqual([], validate(article(TITLE)))

    def test_missing_title(self):
        results = validate(article(ABSTRACT + KWD))
        self.assertEqual(1, len(results))
        result = results[0]
        self.assertEqual("title in the language of the metadata", result["title"])
        self.assertEqual(RULES["error_level"], result["response"])
        self.assertEqual("/article", result["xpath"])
        self.assertEqual(1, result["line"])
        self.assertEqual("article", result["parent"])
        self.assertEqual("pt", result["sub_item"])
        self.assertEqual(
            'Line 1: <article article-type="research-article" xml:lang="pt"> is in the '
            'language "pt", but there is no title in "pt"',
            result["message"],
        )
        self.assertEqual(
            'Add the title in "pt". In <article> and in <sub-article> use <article-title>; '
            'for other languages, use <trans-title-group xml:lang="pt"><trans-title>...'
            "</trans-title></trans-title-group> in <title-group>",
            result["advice"],
        )
        self.assertEqual(
            [
                "/article/front/article-meta/abstract",
                "/article/front/article-meta/kwd-group",
            ],
            [r["xpath"] for r in result["related"]],
        )

    def test_abstract_without_keywords(self):
        results = validate(article(TITLE + ABSTRACT), error_level="WARNING")
        self.assertEqual(1, len(results))
        self.assertEqual("WARNING", results[0]["response"])
        self.assertEqual("/article/front/article-meta/abstract", results[0]["xpath"])
        self.assertEqual(
            'Line 3: <abstract> is the abstract in "pt", but there are no keywords in "pt"',
            results[0]["message"],
        )
        self.assertEqual(
            'Add the keywords in "pt" after the abstract. Example: <kwd-group xml:lang="pt">'
            "<title>Keywords</title><kwd>...</kwd></kwd-group>",
            results[0]["advice"],
        )

    def test_keywords_without_abstract(self):
        results = validate(article(TITLE + KWD))
        self.assertEqual(1, len(results))
        self.assertEqual("/article/front/article-meta/kwd-group", results[0]["xpath"])
        self.assertEqual(
            'Line 3: <kwd-group xml:lang="pt"> has keywords in "pt", but there is no abstract in "pt"',
            results[0]["message"],
        )

    def test_trans_title_and_trans_abstract(self):
        meta = (
            "<title-group><article-title>Título</article-title>"
            '<trans-title-group xml:lang="en"><trans-title>Title</trans-title></trans-title-group>'
            "</title-group>"
            f"{ABSTRACT}"
            '<trans-abstract xml:lang="en"><p>Abstract</p></trans-abstract>'
            f"{KWD}"
            '<kwd-group xml:lang="en"><kwd>Keyword</kwd></kwd-group>'
        )
        self.assertEqual([], validate(article(meta)))

    def test_kwd_group_without_kwd_does_not_count(self):
        # revisão do #1588: <kwd-group> vazio ou só com <title> não conta
        for kwd_group in (
            '<kwd-group xml:lang="en"/>',
            '<kwd-group xml:lang="en"><title>Keywords</title></kwd-group>',
            '<kwd-group xml:lang="en"><kwd> </kwd></kwd-group>',
        ):
            with self.subTest(kwd_group=kwd_group):
                meta = (
                    "<title-group><article-title>Título</article-title>"
                    '<trans-title-group xml:lang="en"><trans-title>Title</trans-title>'
                    "</trans-title-group></title-group>\n"
                    f"{ABSTRACT}{KWD}\n"
                    '<trans-abstract xml:lang="en"><p>...</p></trans-abstract>\n'
                    f"{kwd_group}"
                )
                results = validate(article(meta))
                self.assertEqual(1, len(results))
                result = results[0]
                self.assertEqual("keywords in the language of the abstract", result["title"])
                self.assertEqual(RULES["error_level"], result["response"])
                self.assertEqual(5, result["line"])
                self.assertEqual(
                    "/article/front/article-meta/trans-abstract", result["xpath"]
                )
                self.assertEqual(
                    'Line 5: <trans-abstract xml:lang="en"> is the abstract in "en", '
                    'but there are no keywords in "en"',
                    result["message"],
                )
                self.assertEqual(
                    'Add the keywords in "en" after the abstract. Example: '
                    '<kwd-group xml:lang="en"><title>Keywords</title><kwd>...</kwd></kwd-group>',
                    result["advice"],
                )

    def test_trans_abstract_without_trans_title(self):
        # #1670: idioma do resumo não exige título no mesmo idioma
        meta = TITLE + '<trans-abstract xml:lang="en"><p>A</p></trans-abstract>'
        results = validate(article(meta))
        self.assertEqual(
            ["keywords in the language of the abstract"],
            [r["title"] for r in results],
        )

    def test_title_and_abstract_langs_are_not_correlated(self):
        # #1670: casos válidos sem correlação entre idiomas de título e resumo
        cases = {
            "título em 1 idioma, resumos em 2 ou mais": (
                TITLE + ABSTRACT + KWD
                + '<trans-abstract xml:lang="en"><p>A</p></trans-abstract>'
                + '<kwd-group xml:lang="en"><kwd>K</kwd></kwd-group>'
                + '<trans-abstract xml:lang="es"><p>R</p></trans-abstract>'
                + '<kwd-group xml:lang="es"><kwd>P</kwd></kwd-group>'
            ),
            "títulos em 2 idiomas, resumo em 1": (
                "<title-group><article-title>Título</article-title>"
                '<trans-title-group xml:lang="en"><trans-title>Title</trans-title>'
                "</trans-title-group></title-group>" + ABSTRACT + KWD
            ),
            "resumo em idioma diferente do título": (
                TITLE
                + '<abstract xml:lang="en"><p>A</p></abstract>'
                + '<kwd-group xml:lang="en"><kwd>K</kwd></kwd-group>'
            ),
        }
        for name, meta in cases.items():
            with self.subTest(name):
                self.assertEqual([], validate(article(meta)))

    def test_languages_of_other_elements_are_ignored(self):
        meta = (
            TITLE
            + '<permissions><license xml:lang="en"><license-p>CC-BY</license-p></license></permissions>'
        )
        xml = article(meta).replace(
            "</article>", '<back><ref-list><ref xml:lang="es"/></ref-list></back></article>'
        )
        self.assertEqual([], validate(xml))
        self.assertEqual(["pt"], list(metadata_by_lang(etree.fromstring(xml))))

    def test_graphical_abstract_is_ignored(self):
        meta = TITLE + '<abstract abstract-type="graphical"><p>x</p></abstract>'
        self.assertEqual([], validate(article(meta)))


class SubArticleTest(unittest.TestCase):
    def test_translation_without_title(self):
        sub = (
            '<sub-article article-type="translation" id="s1" xml:lang="en">\n'
            "<front-stub>"
            '<abstract><p>Abstract</p></abstract><kwd-group><kwd>Keyword</kwd></kwd-group>'
            "</front-stub></sub-article>"
        )
        results = validate(article(TITLE, sub_articles=sub))
        self.assertEqual(1, len(results))
        self.assertEqual("/article/sub-article", results[0]["xpath"])
        self.assertEqual("sub-article", results[0]["parent"])
        self.assertEqual("s1", results[0]["parent_id"])
        self.assertEqual("en", results[0]["parent_lang"])

    def test_translation_valid(self):
        sub = (
            '<sub-article article-type="translation" id="s1" xml:lang="en">'
            "<front-stub><title-group><article-title>Title</article-title></title-group>"
            '<abstract><p>Abstract</p></abstract><kwd-group><kwd>Keyword</kwd></kwd-group>'
            "</front-stub></sub-article>"
        )
        self.assertEqual([], validate(article(TITLE, sub_articles=sub)))

    def test_reviewer_report_is_ignored(self):
        sub = (
            '<sub-article article-type="reviewer-report" id="r1" xml:lang="en">'
            "<front-stub/></sub-article>"
        )
        self.assertEqual([], validate(article(TITLE, sub_articles=sub)))

    def test_nested_translation_counted_once(self):
        nested = (
            '<sub-article article-type="translation" id="s2" xml:lang="es">'
            "<front-stub><title-group><article-title>Título</article-title></title-group>"
            '<abstract><p>Resumen</p></abstract></front-stub></sub-article>'
        )
        sub = (
            '<sub-article article-type="translation" id="s1" xml:lang="en">'
            "<front-stub><title-group><article-title>Title</article-title></title-group>"
            f"</front-stub>{nested}</sub-article>"
        )
        results = validate(article(TITLE, sub_articles=sub))
        self.assertEqual(1, len(results))
        self.assertEqual("s2", results[0]["parent_id"])
        self.assertEqual("keywords in the language of the abstract", results[0]["title"])


if __name__ == "__main__":
    unittest.main()
