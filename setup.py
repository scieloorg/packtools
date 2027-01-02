#!/usr/bin/env python
#coding:utf-8
from __future__ import unicode_literals
from pathlib import Path
from setuptools import setup
from setuptools.command.build_py import build_py as _build_py
import setuptools
import codecs
import sys


if sys.version_info[0:2] < (3, 11):
    raise RuntimeError('Requires Python 3.11 or newer')


LOCALE_DIR = Path(__file__).resolve().parent / "packtools" / "sps" / "locale"
# textos de "guide" das validações (domínio packtools_sps_guide)
GUIDE_LOCALE_DIR = (
    Path(__file__).resolve().parent / "packtools" / "sps" / "validation_guide" / "locale"
)


def compile_sps_i18n_catalogs():
    """Compila packtools/sps/locale/*/LC_MESSAGES/*.po e
    packtools/sps/validation_guide/locale/*/LC_MESSAGES/*.po para .mo.

    MANIFEST.in so inclui *.mo (nao *.po) na distribuicao, entao sem esse
    passo os catalogos ficam de fora do sdist/wheel e
    packtools.sps.i18n.set_locale() nunca encontra traducao nenhuma - ver
    issue #1267.
    """
    from babel.messages.mofile import write_mo
    from babel.messages.pofile import read_po

    po_paths = [
        *LOCALE_DIR.glob("*/LC_MESSAGES/*.po"),
        *GUIDE_LOCALE_DIR.glob("*/LC_MESSAGES/*.po"),
    ]
    for po_path in sorted(po_paths):
        with po_path.open("rb") as po_file:
            catalog = read_po(po_file)
        mo_path = po_path.with_suffix(".mo")
        with mo_path.open("wb") as mo_file:
            write_mo(mo_file, catalog)


class build_py(_build_py):
    def run(self):
        compile_sps_i18n_catalogs()
        super().run()


# adds version to the local namespace
VERSION = {}
with open('packtools/version.py') as fp:
    exec(fp.read(), VERSION)


INSTALL_REQUIRES = [
    'Babel>=2.10.0',
    'aiohttp>=3.14.4',
    'lxml>=6.1.0',
    'langcodes>=3.5.1',
    'langdetect>=1.0.9',
    'picles.plumber>=0.11',
    'Pillow>=13.0.0',
    'requests>=2.34.2',
    'openpyxl>=3.1.5',
    'python-docx>=1.2.0',
    'tenacity>=8.5.0',
    'citeproc-py>=0.11.1',
    'mathml2omml>=0.0.2',
]


EXTRAS_REQUIRE = {
    'webapp':[
        'Flask>=3.1.3',
        'flask-babel>=4.0.0',
        'Flask-WTF>=1.2.0',
        'Werkzeug>=3.1.9',
    ]
}


TESTS_REQUIRE = [
    'Flask-Testing>=0.6.2',
    'flask-babel>=4.0.0',
    'Flask-WTF>=1.2.0',
    'python-magic>=0.4.27',
    'charset-normalizer>=3.5.1',
]


setup(
    name="packtools",
    version=VERSION['__version__'],
    description="Handle SPS packages like a breeze.",
    long_description=codecs.open('README.md', mode='r', encoding='utf-8').read() + '\n\n' +
                     codecs.open('HISTORY.md', mode='r', encoding='utf-8').read(),
    long_description_content_type="text/markdown",
    author="SciELO",
    author_email="scielo-dev@googlegroups.com",
    maintainer="SciELO Team",
    maintainer_email="scielo-dev@googlegroups.com",
    license="BSD License",
    url="http://docs.scielo.org",
    packages=setuptools.find_packages(
        exclude=["*.tests", "*.tests.*", "tests.*", "tests", "docs"]
    ),
    include_package_data=True,
    cmdclass={"build_py": build_py},
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Programming Language :: Python :: 3.11",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    python_requires=">=3.11",
    tests_require=TESTS_REQUIRE,
    test_suite='tests',
    install_requires=INSTALL_REQUIRES,
    extras_require=EXTRAS_REQUIRE,
    entry_points={
        "console_scripts":[
            "stylechecker=packtools.stylechecker:main",
            "htmlgenerator=packtools.htmlgenerator:main",
            "package_optimiser=packtools.package_optimiser:main",
            "package_maker=packtools.package_maker:main",
            "pdf_generator=packtools.sps.formats.pdf_generator:main",
            "pubmed_generator=packtools.sps.formats.pubmed_generator:main",
        ]
    }
)
