from unittest import TestCase
import os

from packtools.sps.models import packages


class Test_get_component(TestCase):

    def test__eval_file_as_pdf(self):
        expected = {
            "component_id": "abcd-suppl01.pdf",
            "component_name": "abcd-suppl01",
            "file_path": "abcd-suppl01.pdf",
            "ftype": "pdf",
        }
        result = packages._eval_file(
            prefix="abcd", file_path="abcd-suppl01.pdf")
        self.assertEqual(expected, result)

    def test__eval_file_as_es_pdf(self):
        expected = {
            "component_id": "es",
            "file_path": "abcd-es.pdf",
        }
        result = packages._eval_file(
            prefix="abcd", file_path="abcd-es.pdf")
        self.assertEqual(expected, result)

    def test__eval_file_as_original_pdf(self):
        expected = {
            "component_id": "original",
            "file_path": "abcd.pdf",
        }
        result = packages._eval_file(
            prefix="abcd", file_path="abcd.pdf")
        self.assertEqual(expected, result)

    def test__eval_file_as_jpg(self):
        expected = {
            "component_id": "abcd-gf01.jpg",
            "component_name": "abcd-gf01",
            "file_path": "abcd-gf01.jpg",
            "ftype": "jpg",
        }
        result = packages._eval_file(
            prefix="abcd", file_path="abcd-gf01.jpg")
        self.assertEqual(expected, result)

    def test__eval_file_as_png(self):
        expected = {
            "component_id": "abcd-gf01.png",
            "component_name": "abcd-gf01",
            "file_path": "abcd-gf01.png",
            "ftype": "png",
        }
        result = packages._eval_file(
            prefix="abcd", file_path="abcd-gf01.png")
        self.assertEqual(expected, result)

    def test__eval_file_as_tif(self):
        expected = {
            "component_id": "abcd-gf01.tif",
            "component_name": "abcd-gf01",
            "file_path": "abcd-gf01.tif",
            "ftype": "tif",
        }
        result = packages._eval_file(
            prefix="abcd", file_path="abcd-gf01.tif")
        self.assertEqual(expected, result)

    def test__eval_file_returns_none(self):
        expected = None
        result = packages._eval_file(
            prefix="abcd", file_path="abcd-gf01.xml")
        self.assertEqual(expected, result)

    def test__eval_file_returns_none_because_prefix_doesnot_match(self):
        expected = None
        result = packages._eval_file(
            prefix="cd", file_path="abcd-gf01.xml")
        self.assertEqual(expected, result)


class Test_group_files_by_xml_filename(TestCase):

    def test__group_files_by_xml_filename(self):
        pkg1 = packages.Package("source", "name")
        pkg11 = packages.Package("source", "name")

        pkg11.xml = "a11.xml"
        pkg11.assets = {
            "a11-gf01-es.tiff": "a11-gf01-es.tiff",
            "a11-gf02-es.tiff": "a11-gf02-es.tiff",
            "a11-suppl-es.pdf": "a11-suppl-es.pdf",
        }
        pkg11.renditions = {
            "es": "a11-es.pdf",
            "original": "a11.pdf",
        }

        pkg1.xml = "a1.xml"
        pkg1.assets = {
            "a1-gf01.tiff": "a1-gf01.tiff",
            "a1-gf01.jpg": "a1-gf01.jpg",
            "a1-gf02.tiff": "a1-gf02.tiff",
        }
        pkg1.renditions = {
            "en": "a1-en.pdf",
            "original": "a1.pdf",
        }
        xmls = [
            "a1.xml", "a11.xml",
        ]
        files = [
            "a1-en.pdf",
            "a1-gf01.jpg",
            "a1-gf01.tiff",
            "a1-gf02.tiff",
            "a1.pdf",
            "a1.xml",
            "a11-es.pdf",
            "a11-gf01-es.tiff",
            "a11-gf02-es.tiff",
            "a11-suppl-es.pdf",
            "a11.pdf",
            "a11.xml",
        ]
        result = packages._group_files_by_xml_filename("source", xmls, files)
        self.assertEqual(pkg11.xml, result["a11"].xml)
        self.assertEqual(pkg11.assets, result["a11"].assets)
        self.assertEqual(pkg11.renditions, result["a11"].renditions)
        self.assertEqual(pkg1.xml, result["a1"].xml)
        self.assertEqual(pkg1.assets, result["a1"].assets)
        self.assertEqual(pkg1.renditions, result["a1"].renditions)


class TestZipFile(TestCase):

    def test_explore_zipfile_returns_zip_data(self):
        """
        2318-0889-tinf-33-e200071-gf01.tif
        2318-0889-tinf-33-e200071-gf03.tif
        2318-0889-tinf-33-e200071.pdf
        2318-0889-tinf-33-e200071-gf02.tif
        2318-0889-tinf-33-e200071-gf04.tif
        2318-0889-tinf-33-e200071.xml
        """
        pkg = packages.Package(
            "./tests/sps/fixtures/package.zip", "package")
        pkg.xml = "2318-0889-tinf-33-e200071.xml"
        pkg.renditions = {
            "original": "2318-0889-tinf-33-e200071.pdf"
        }
        pkg.assets = {
            "2318-0889-tinf-33-e200071-gf01.tif":
                "2318-0889-tinf-33-e200071-gf01.tif",
            "2318-0889-tinf-33-e200071-gf02.tif":
                "2318-0889-tinf-33-e200071-gf02.tif",
            "2318-0889-tinf-33-e200071-gf03.tif":
                "2318-0889-tinf-33-e200071-gf03.tif",
            "2318-0889-tinf-33-e200071-gf04.tif":
                "2318-0889-tinf-33-e200071-gf04.tif",
        }
        result = packages.explore_source(
            "./tests/sps/fixtures/package.zip")
        self.assertEqual(
            pkg.xml,
            result["2318-0889-tinf-33-e200071"].xml)
        self.assertEqual(
            pkg.assets,
            result["2318-0889-tinf-33-e200071"].assets)
        self.assertEqual(
            pkg.renditions,
            result["2318-0889-tinf-33-e200071"].renditions)

    def test_explore_zipfile_with_subdir_returns_zip_data(self):
        """
        2318-0889-tinf-33-0121
        ├── 0103-3786-tinf-33-e200009.pdf
        ├── 0103-3786-tinf-33-e200009.xml
        ├── 2318-0889-tinf-33-e200025-gf01.tif
        ├── 2318-0889-tinf-33-e200025-gf02.tif
        ├── 2318-0889-tinf-33-e200025.pdf
        ├── 2318-0889-tinf-33-e200025.xml
        ├── 2318-0889-tinf-33-e200039-gf01.tif
        ├── 2318-0889-tinf-33-e200039.pdf
        ├── 2318-0889-tinf-33-e200039.xml
        ├── 2318-0889-tinf-33-e200050.pdf
        └── 2318-0889-tinf-33-e200050.xml
        """
        result = packages.explore_source(
            "./tests/sps/fixtures/package_with_subdir.zip")
        pkg_09 = packages.Package(
            "./tests/sps/fixtures/package_with_subdir.zip", "package")
        pkg_09.xml = "2318-0889-tinf-33-0121/0103-3786-tinf-33-e200009.xml"
        pkg_09.renditions = {
            "original": "2318-0889-tinf-33-0121/0103-3786-tinf-33-e200009.pdf"
        }

        pkg_25 = packages.Package(
            "./tests/sps/fixtures/package_with_subdir.zip", "package")
        pkg_25.xml = "2318-0889-tinf-33-0121/2318-0889-tinf-33-e200025.xml"
        pkg_25.renditions = {
            "original": "2318-0889-tinf-33-0121/2318-0889-tinf-33-e200025.pdf"
        }
        pkg_25.assets = {
            "2318-0889-tinf-33-e200025-gf01.tif":
                "2318-0889-tinf-33-0121/"
                "2318-0889-tinf-33-e200025-gf01.tif",
            "2318-0889-tinf-33-e200025-gf02.tif":
                "2318-0889-tinf-33-0121/"
                "2318-0889-tinf-33-e200025-gf02.tif"
        }

        pkg_39 = packages.Package(
            "./tests/sps/fixtures/package_with_subdir.zip", "package")
        pkg_39.xml = "2318-0889-tinf-33-0121/2318-0889-tinf-33-e200039.xml"
        pkg_39.renditions = {
            "original": "2318-0889-tinf-33-0121/2318-0889-tinf-33-e200039.pdf"
        }
        pkg_39.assets = {
            "2318-0889-tinf-33-e200039-gf01.tif":
                "2318-0889-tinf-33-0121/"
                "2318-0889-tinf-33-e200039-gf01.tif"
        }

        pkg_50 = packages.Package(
            "./tests/sps/fixtures/package_with_subdir.zip", "package")
        pkg_50.xml = "2318-0889-tinf-33-0121/2318-0889-tinf-33-e200050.xml"
        pkg_50.renditions = {
            "original": "2318-0889-tinf-33-0121/2318-0889-tinf-33-e200050.pdf"
        }

        self.assertEqual(
            pkg_09.xml,
            result["0103-3786-tinf-33-e200009"].xml)
        self.assertEqual(
            pkg_50.xml,
            result["2318-0889-tinf-33-e200050"].xml)
        self.assertEqual(
            pkg_39.xml,
            result["2318-0889-tinf-33-e200039"].xml)
        self.assertEqual(
            pkg_25.xml,
            result["2318-0889-tinf-33-e200025"].xml)

        self.assertEqual(
            pkg_09.assets,
            result["0103-3786-tinf-33-e200009"].assets)
        self.assertEqual(
            pkg_50.assets,
            result["2318-0889-tinf-33-e200050"].assets)
        self.assertEqual(
            pkg_39.assets,
            result["2318-0889-tinf-33-e200039"].assets)
        self.assertEqual(
            pkg_25.assets,
            result["2318-0889-tinf-33-e200025"].assets)

        self.assertEqual(
            pkg_09.renditions,
            result["0103-3786-tinf-33-e200009"].renditions)
        self.assertEqual(
            pkg_50.renditions,
            result["2318-0889-tinf-33-e200050"].renditions)
        self.assertEqual(
            pkg_39.renditions,
            result["2318-0889-tinf-33-e200039"].renditions)
        self.assertEqual(
            pkg_25.renditions,
            result["2318-0889-tinf-33-e200025"].renditions)


class TestFolder(TestCase):

    def test__explore_folder_returns_zip_data(self):
        """
        2318-0889-tinf-33-e200057.pdf
        2318-0889-tinf-33-e200057.xml
        2318-0889-tinf-33-e200068.xml
        2318-0889-tinf-33-e200068.pdf
        2318-0889-tinf-33-e200068-gf01.tif
        2318-0889-tinf-33-e200068-gf02.tif
        """
        result = packages.explore_source("./tests/sps/fixtures/package_folder")
        pkg1 = packages.Package("./tests/sps/fixtures/package_folder", "folder")
        pkg1.xml = "2318-0889-tinf-33-e200057.xml"
        pkg1.renditions = {
            "original":
            "./tests/sps/fixtures/package_folder/2318-0889-tinf-33-e200057.pdf"}

        pkg2 = packages.Package("./tests/sps/fixtures/package_folder", "folder")
        pkg2.xml = "2318-0889-tinf-33-e200068.xml"
        pkg2.renditions = {
            "original":
            "./tests/sps/fixtures/package_folder/2318-0889-tinf-33-e200068.pdf",
            "es":
            "./tests/sps/fixtures/package_folder/2318-0889-tinf-33-e200068-es.pdf",
        }
        pkg2.assets = {
            "2318-0889-tinf-33-e200068-gf01.tif":
                "./tests/sps/fixtures/package_folder/"
                "2318-0889-tinf-33-e200068-gf01.tif",
            "2318-0889-tinf-33-e200068-gf02.tif":
                "./tests/sps/fixtures/package_folder/"
                "2318-0889-tinf-33-e200068-gf02.tif"
        }

        self.assertEqual(
            pkg1.xml,
            result["2318-0889-tinf-33-e200057"].xml
        )
        self.assertEqual(
            pkg1.assets,
            result["2318-0889-tinf-33-e200057"].assets
        )
        self.assertEqual(
            pkg1.renditions,
            result["2318-0889-tinf-33-e200057"].renditions
        )

        self.assertEqual(
            pkg2.xml,
            result["2318-0889-tinf-33-e200068"].xml
        )
        self.assertEqual(
            pkg2.assets,
            result["2318-0889-tinf-33-e200068"].assets
        )
        self.assertEqual(
            pkg2.renditions,
            result["2318-0889-tinf-33-e200068"].renditions
        )


class TestExploreSourcePins(TestCase):
    """Fixa explore_source, usado pelo sps_maker."""

    FILES = ["a.xml", "a.pdf", "a-en.pdf", "a-gf01.jpg", "a-b.xml", "a-b-gf01.jpg",
             "a-b.pdf", "other.jpg", "a-suppl.pdf", "b.xml"]

    def test_zip(self):
        import tempfile
        import zipfile
        with tempfile.TemporaryDirectory() as d:
            z = os.path.join(d, "p.zip")
            with zipfile.ZipFile(z, "w") as zf:
                for f in self.FILES:
                    zf.writestr("sub/" + f, f"<x>{f}</x>")
            result = packages.explore_source(z)
            self.assertEqual(["a", "a-b", "b"], sorted(result))
            pkg = result["a"]
            self.assertEqual("a", pkg.name)
            self.assertEqual("sub/a.xml", pkg.xml)
            self.assertEqual(z, pkg.zip_file_path)
            self.assertEqual(z, pkg.source)
            self.assertEqual(
                {"a-gf01.jpg": "sub/a-gf01.jpg", "a-b-gf01.jpg": "sub/a-b-gf01.jpg",
                 "a-b.pdf": "sub/a-b.pdf", "a-suppl.pdf": "sub/a-suppl.pdf"},
                pkg.assets,
            )
            self.assertEqual({"original": "sub/a.pdf", "en": "sub/a-en.pdf"}, pkg.renditions)
            self.assertEqual(b"<x>a.xml</x>", pkg.xml_content)
            self.assertEqual({}, result["a-b"].assets)
            self.assertEqual({}, result["a-b"].renditions)
            self.assertEqual("sub/a-en.pdf", pkg.get_rendition("en"))
            self.assertIsNone(pkg.get_rendition("es"))
            self.assertIsNone(pkg.get_asset("x.jpg"))

    def test_folder(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            for f in ["a.xml", "a.pdf", "a-en.pdf", "a-gf01.jpg", "other.jpg", "b.xml"]:
                with open(os.path.join(d, f), "w") as fp:
                    fp.write(f"<x>{f}</x>")
            result = packages.explore_source(d)
            self.assertEqual(["a", "b"], sorted(result))
            pkg = result["a"]
            self.assertEqual(os.path.join(d, "a.xml"), pkg.xml)
            self.assertFalse(pkg.zip_file_path)
            self.assertEqual({"a-gf01.jpg": os.path.join(d, "a-gf01.jpg")}, pkg.assets)
            self.assertEqual(
                {"original": os.path.join(d, "a.pdf"), "en": os.path.join(d, "a-en.pdf")},
                pkg.renditions,
            )
            self.assertEqual(b"<x>a.xml</x>", pkg.xml_content)

    def test_invalid_source(self):
        with self.assertRaises(ValueError):
            packages.explore_source("/inexistente/xyz")
