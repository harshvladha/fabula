"""Offline XML metadata checks: python skills/bambu-print/scripts/test_3mf.py.

Uses synthetic geometry and temporary files. Does not run a slicer or printer.
"""
from pathlib import Path
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
import zipfile

import numpy as np

import bambu3mf
import geom

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "image-to-3d" / "scripts"))
import build_3mf


class MetadataTests(unittest.TestCase):
    labels = ("plain name", "R&D bracket", 'M3 "front"', "left < right > rear",
              '雪 & "front\'s"', "literal &amp;", "")
    core = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name)
        self.vertices, self.faces = (np.asarray(a) for a in geom.box(0, 0, 0, 4, 6, 2))

    def read_xml(self, archive):
        roots = {}
        with zipfile.ZipFile(archive) as z:
            self.assertIsNone(z.testzip())
            for member in z.namelist():
                data = z.read(member)
                if data.lstrip().startswith(b"<"):
                    try:
                        roots[member] = ET.fromstring(data)
                    except ET.ParseError as error:
                        self.fail("%s is not well-formed XML: %s" % (member, error))
        return roots

    def project(self, title="project", name="object", part="part"):
        out = self.path / "project.3mf"
        bambu3mf.write_bambu_3mf(out, [{"name": name, "parts": [
            (part, self.vertices, self.faces, 1)]}], project_name=title)
        return self.read_xml(out)

    def test_project_title_round_trip(self):
        for label in self.labels:
            with self.subTest(label=label):
                roots = self.project(title=label)
                title = roots["3D/3dmodel.model"].find("m:metadata[@name='Title']", self.core)
                self.assertEqual(title.text or "", label)

    def test_container_name_round_trip(self):
        for label in self.labels:
            with self.subTest(label=label):
                roots = self.project(name=label)
                name = roots["Metadata/model_settings.config"].find("object/metadata[@key='name']")
                self.assertEqual(name.get("value"), label)

    def test_part_name_round_trip(self):
        for label in self.labels:
            with self.subTest(label=label):
                roots = self.project(part=label)
                name = roots["Metadata/model_settings.config"].find("object/part/metadata[@key='name']")
                self.assertEqual(name.get("value"), label)

    def lightweight(self, name="part", settings=None):
        stl = self.path / "box.stl"
        geom.write_stl(stl, self.vertices, self.faces)
        out = self.path / "lightweight.3mf"
        build_3mf.stl_to_3mf(stl, out, name=name, settings=settings)
        return self.read_xml(out)

    def test_lightweight_name_round_trip(self):
        for label in self.labels:
            with self.subTest(label=label):
                roots = self.lightweight(name=label)
                name = roots["Metadata/model_settings.config"].find("object/metadata[@key='name']")
                self.assertEqual(name.get("value"), label)

    def test_lightweight_settings_round_trip(self):
        # XML metadata strings only; this does not validate slicer option semantics.
        settings = {"wall_loops": 4, "notes": 'R&D <fixture> "front\'s"',
                    "literal &amp;": "&lt;"}
        roots = self.lightweight(settings=settings)
        metadata = roots["Metadata/model_settings.config"].findall("object/metadata")
        actual = {m.get("key"): m.get("value") for m in metadata}
        for key, value in settings.items():
            self.assertEqual(actual[key], str(value))

    def test_project_settings_failures_preserve_output(self):
        template = self.path / "project_settings_template.json"
        containers = [{"name": "box", "parts": [
            ("box", self.vertices, self.faces, 1)]}]
        for failure, error in (("missing", FileNotFoundError),
                               ("invalid", json.JSONDecodeError),
                               ("unserializable", TypeError)):
            for exists in (False, True):
                with self.subTest(failure=failure, existing=exists):
                    out = self.path / ("%s-%s.3mf" % (failure, exists))
                    template.write_text("{}", encoding="utf-8")
                    with patch.object(bambu3mf, "HERE", str(self.path)):
                        original = None
                        if exists:
                            bambu3mf.write_bambu_3mf(out, containers)
                            self.read_xml(out)
                            original = out.read_bytes()
                        overrides = None
                        if failure == "missing":
                            template.unlink()
                        elif failure == "invalid":
                            template.write_text("{", encoding="utf-8")
                        else:
                            overrides = {"notes": {"not JSON serializable"}}
                        with self.assertRaises(error):
                            bambu3mf.write_bambu_3mf(out, containers, extra_overrides=overrides)
                    if exists:
                        self.assertEqual(out.read_bytes(), original)
                    else:
                        self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
