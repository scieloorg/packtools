"""
Utilitário de terminal: gera um formato a partir de um XML SciELO (SPS).

    python -m packtools.sps.formats.cli crossref -i artigo.xml -o crossref.xml \
        -n "Nome do depositante" -e depositante@exemplo.org -r "Registrante"
    python -m packtools.sps.formats.cli pubmed -i artigo.xml -o pubmed.xml
    python -m packtools.sps.formats.cli pmc -i artigo.xml -o pmc.xml

Instalado o packtools, o mesmo comando está disponível como `sps_formats`.
"""
import argparse
import sys

from packtools.sps import i18n
from packtools.sps.formats import crossref, pmc, pubmed
from packtools.sps.utils import xml_utils


def _crossref(xml_tree, args):
    data = {
        "depositor_name": args.depositor_name,
        "depositor_email_address": args.depositor_email_address,
        "registrant": args.registrant,
    }
    return crossref.pipeline_crossref(xml_tree, data)


def _pubmed(xml_tree, args):
    return pubmed.pipeline_pubmed(xml_tree)


def _pmc(xml_tree, args):
    return pmc.pipeline_pmc(xml_tree)


def build_parser():
    parser = argparse.ArgumentParser(
        prog="sps_formats",
        description="Converte um XML SciELO (SPS) para o formato CrossRef, PubMed ou PMC.",
    )
    formats = parser.add_subparsers(dest="format", required=True, metavar="formato")

    def add(name, generate, description):
        sub = formats.add_parser(name, help=description, description=description)
        sub.add_argument("-i", "--xml_scielo", dest="path_to_read", required=True,
                         help="XML SciELO a converter.")
        sub.add_argument("-o", "--output", f"--xml_{name}", dest="path_to_write", required=True,
                         help=f"Arquivo {name} a gravar.")
        sub.set_defaults(generate=generate)
        return sub

    sub = add("crossref", _crossref, "XML SciELO para o XML de depósito na CrossRef.")
    sub.add_argument("-n", "--depositor_name", help="Nome do depositante.")
    sub.add_argument("-e", "--depositor_email_address", help="E-mail do depositante.")
    sub.add_argument("-r", "--registrant", help="Registrante.")
    add("pubmed", _pubmed, "XML SciELO para o XML PubMed.")
    add("pmc", _pmc, "XML SciELO para o XML PMC.")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    xml_tree = xml_utils.get_xml_tree(args.path_to_read)
    # os textos deste utilitário são em português
    i18n.set_locale("pt_BR")
    try:
        content = args.generate(xml_tree, args)
    except pubmed.MissingRequiredElementError as error:
        sys.exit(str(error))
    with open(args.path_to_write, "w", encoding="utf-8") as fp:
        fp.write(content)
    print(f"Arquivo criado em: {args.path_to_write}")


if __name__ == "__main__":
    main()
