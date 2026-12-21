import json
import pathlib
import shutil
import subprocess
import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[1]
CORE = ROOT / "apps" / "shell" / "ooxml-core.js"
NODE = shutil.which("node")


@unittest.skipUnless(NODE, "Node.js is required to test browser OOXML package generator")
class OoxmlPackageTests(unittest.TestCase):
    def generate(self, kind, output):
        script = f"const c=require({json.dumps(str(CORE))});let b;if({json.dumps(kind)}==='docx')b=c.createDocx('Test & <Deck>','Line one\\nLine two');else if({json.dumps(kind)}==='xlsx')b=c.createXlsx([['Name','Count'],['Pen','3'],['Total','=SUM(B2:B2)']]);else b=c.createPptx({{title:'Deck',slides:[{{title:'Slide A',body:'Text'}}]}});require('fs').writeFileSync({json.dumps(str(output))},Buffer.from(b));"
        result = subprocess.run([NODE, "-e", script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def inspect_archive(self, archive):
        with zipfile.ZipFile(archive) as zf:
            bad = zf.testzip()
            self.assertIsNone(bad)
            for name in zf.namelist():
                if name.endswith('.xml') or name.endswith('.rels'):
                    ET.fromstring(zf.read(name))
            return {name: zf.read(name) for name in zf.namelist()}

    def test_docx_is_valid_zip_with_word_document_xml(self):
        with tempfile.TemporaryDirectory() as td:
            path = pathlib.Path(td) / 'a.docx'; self.generate('docx', path)
            zf = self.inspect_archive(path)
            xml = zf['word/document.xml'].decode()
            self.assertIn('Line one', xml); self.assertIn('Line two', xml)

    def test_xlsx_is_valid_zip_with_cells_and_formula(self):
        with tempfile.TemporaryDirectory() as td:
            path = pathlib.Path(td) / 'a.xlsx'; self.generate('xlsx', path)
            zf = self.inspect_archive(path)
            xml = zf['xl/worksheets/sheet1.xml'].decode()
            self.assertIn('<f>SUM(B2:B2)</f>', xml); self.assertIn('Pen', xml)

    def test_docx_opens_with_python_docx_when_available(self):
        try:
            from docx import Document
        except ImportError:
            self.skipTest("python-docx not installed")
        with tempfile.TemporaryDirectory() as td:
            path = pathlib.Path(td) / 'compat.docx'; self.generate('docx', path)
            self.assertEqual([p.text for p in Document(path).paragraphs], ['Line one', 'Line two'])

    def test_xlsx_opens_with_openpyxl_when_available(self):
        try:
            from openpyxl import load_workbook
        except ImportError:
            self.skipTest("openpyxl not installed")
        with tempfile.TemporaryDirectory() as td:
            path = pathlib.Path(td) / 'compat.xlsx'; self.generate('xlsx', path)
            sheet = load_workbook(path, data_only=False).active
            self.assertEqual(sheet['A2'].value, 'Pen')
            self.assertEqual(sheet['B3'].value, '=SUM(B2:B2)')

    def test_pptx_is_valid_zip_with_presentation_and_slide(self):
        with tempfile.TemporaryDirectory() as td:
            path = pathlib.Path(td) / 'a.pptx'; self.generate('pptx', path)
            zf = self.inspect_archive(path)
            self.assertIn('ppt/presentation.xml', zf)
            self.assertIn('Slide A', zf['ppt/slides/slide1.xml'].decode())


if __name__ == '__main__':
    unittest.main()
