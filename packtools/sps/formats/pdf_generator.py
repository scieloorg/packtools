import argparse
import logging
import os

from packtools.sps.formats.pdf import convert, generate
from packtools.sps.formats.pdf.config import customization
from packtools.sps.formats.pdf.layout import logo as logo_layout
from packtools.sps.utils import xml_utils


def main():
    parser = argparse.ArgumentParser(
        description="Convert XML file from SciELO format to PDF format."
    )
    parser.add_argument(
        "-i",
        "--xml_scielo",
        action="store",
        dest="path_to_read",
        required=True,
        help="Path for reading the SciELO XML file.",
    )
    parser.add_argument(
        "-l",
        "--layout",
        action="store",
        help="Path for reading the DOCX layout file.",
    )
    parser.add_argument(
        "-o",
        "--pdf",
        action="store",
        dest="path_to_write",
        required=False,
        help="Path for writing the PDF file. If omitted, a default name will be used.",
    )
    parser.add_argument(
        "--libreoffice-binary",
        action="store",
        dest="libreoffice_binary",
    )
    parser.add_argument(
        "--logo",
        action="store",
        help="Path to the journal logo (PNG or SVG) for the first page header.",
    )
    parser.add_argument(
        "--logo-fallback",
        action="store",
        help="PNG shown by readers without SVG support (only with an SVG --logo).",
    )
    parser.add_argument(
        "--logo-position",
        choices=("left", "right", "full_width"),
        default="left",
    )
    parser.add_argument(
        "--logo-max-width-mm",
        type=float,
        help=(
            "Maximum logo width. With the title shown, a left logo stays at most "
            "40 mm wide; use --logo-no-title or full_width for a wider logo."
        ),
    )
    parser.add_argument("--logo-max-height-mm", type=float)
    parser.add_argument(
        "--logo-no-title",
        action="store_true",
        help="Hide the journal title text next to the logo.",
    )
    parser.add_argument(
        "--customization",
        help=(
            "JSON with the journal's customization (fonts, sizes, colors, spacing, "
            "tables, page, logo), each value limited to a range; see "
            "packtools/sps/formats/pdf/config/customization.schema.json. "
            "Without it, the default PDF. The --logo options take precedence over its logo."
        ),
    )
    parser.add_argument(
        "--libreoffice-timeout",
        type=float,
        default=convert.DEFAULT_CONVERSION_TIMEOUT,
        help="Maximum seconds for the DOCX to PDF conversion (default: %(default)s).",
    )
    parser.add_argument(
        "--loglevel",
        type=str.upper,
        choices=("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"),
        default="WARNING",
        help="Minimum level of the log messages shown (default: %(default)s).",
    )
    arguments = parser.parse_args()

    # sem isto, o NullHandler de packtools esconde os avisos do gerador (imagem
    # não baixada, título que não cabe), como no htmlgenerator
    logging.basicConfig(level=arguments.loglevel)

    xml_dir = os.path.dirname(os.path.abspath(arguments.path_to_read))
    data = {
        'base_layout': arguments.layout,
        'assets_dir': xml_dir,
    }
    if arguments.customization:
        # na CLI um arquivo ilegível é erro; pelo pipeline (lote) só aviso
        try:
            customization.read_json(arguments.customization)
        except ValueError as exc:
            parser.error(f"--customization: {exc}")
        data['customization'] = arguments.customization
    if arguments.logo:
        data['journal_logo'] = {
            'path': arguments.logo,
            'position': arguments.logo_position,
            'max_width_mm': arguments.logo_max_width_mm,
            'max_height_mm': arguments.logo_max_height_mm,
            'show_title': not arguments.logo_no_title,
            'fallback_path': arguments.logo_fallback,
        }
        try:
            logo_layout.normalize_logo_spec(data['journal_logo'])
        except ValueError as exc:
            parser.error(str(exc))

    xml_tree = xml_utils.get_xml_tree(arguments.path_to_read)

    if arguments.path_to_write:
        pdf_path = arguments.path_to_write
    else:
        pdf_path = arguments.path_to_read.replace('.xml', '.pdf')
    dir_name = os.path.dirname(pdf_path)
    f_name, _ = os.path.splitext(os.path.basename(pdf_path))

    # um PDF por idioma do texto, como o htmlgenerator: o principal com o nome
    # pedido, cada tradução com o idioma no nome (artigo.en.pdf); conversão
    # que trava é refeita com espaços compactos (ver pdf.generate)
    for result in generate.generate_pdfs(
        xml_tree, data, dir_name, f_name,
        arguments.libreoffice_binary, arguments.libreoffice_timeout,
    ):
        print(f'DOCX generated at {result["docx"]}')
        note = " (compact table/figure spacing)" if result["compact_spacing"] else ""
        print(f'PDF generated at {result["pdf"]}{note}')


if __name__ == "__main__":
    main()
