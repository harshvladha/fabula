"""Offline cylinder and tube mesh checks: python skills/bambu-print/scripts/test_geom.py.

Uses synthetic geometry and temporary STL files. Does not run a slicer or printer.
"""
from collections import Counter
from pathlib import Path
import struct
import tempfile
import unittest

import numpy as np

import geom


class CylinderTests(unittest.TestCase):
    # Offset both cylinders from the origin to exercise cap positions and normals.
    cases = (
        ("x", geom.cyl_x, (2.0, 7.0, -3.0, 4.0, 1.7), (4.5, -3.0, 4.0)),
        ("y", geom.cyl_y, (2.0, 7.0, -3.0, 4.0, 1.7), (-3.0, 4.5, 4.0)),
    )

    def test_all_faces_point_outward(self):
        for axis, make, args, center in self.cases:
            for segments in (3, 4, 28, 53):
                with self.subTest(axis=axis, segments=segments):
                    vertices, faces = make(*args, seg=segments)
                    triangles = np.asarray(vertices)[np.asarray(faces)]
                    normals = np.cross(triangles[:, 1] - triangles[:, 0],
                                       triangles[:, 2] - triangles[:, 0])
                    outward = triangles.mean(axis=1) - center
                    self.assertTrue(np.all(np.einsum("ij,ij->i", normals, outward) > 0))

    def test_shared_edges_have_opposite_directions(self):
        for axis, make, args, _ in self.cases:
            for segments in (3, 4, 28, 53):
                with self.subTest(axis=axis, segments=segments):
                    vertices, faces = make(*args, seg=segments)
                    self.assertEqual(len(vertices), 2 * segments + 2)
                    self.assertEqual(len(faces), 4 * segments)
                    edges = Counter(edge for a, b, c in faces
                                    for edge in ((a, b), (b, c), (c, a)))
                    self.assertTrue(all(count == 1 and edges[b, a] == 1
                                        for (a, b), count in edges.items()))

    def test_signed_volume_matches_polygonal_cylinder(self):
        for axis, make, args, center in self.cases:
            for segments in (3, 4, 28, 53):
                with self.subTest(axis=axis, segments=segments):
                    vertices, faces = make(*args, seg=segments)
                    triangles = (np.asarray(vertices) - center)[np.asarray(faces)]
                    volume = np.einsum("ij,ij->i", triangles[:, 0],
                                       np.cross(triangles[:, 1], triangles[:, 2])).sum() / 6
                    length = args[1] - args[0]
                    radius = args[4]
                    expected = segments * radius**2 * np.sin(2 * np.pi / segments) / 2 * length
                    self.assertAlmostEqual(volume, expected)

    def test_binary_stl_preserves_outward_normals(self):
        for axis, make, args, center in self.cases:
            with self.subTest(axis=axis), tempfile.TemporaryDirectory() as directory:
                vertices, faces = make(*args)
                mesh = geom.Mesh()
                mesh.add(vertices, faces)
                vertices, faces = mesh.arrays()
                path = Path(directory) / "cylinder.stl"
                geom.write_stl(path, vertices, faces)
                data = path.read_bytes()
                count, = struct.unpack_from("<I", data, 80)
                self.assertEqual(count, len(faces))
                self.assertEqual(len(data), 84 + 50 * count)
                for index in range(count):
                    values = struct.unpack_from("<12fH", data, 84 + 50 * index)
                    normal = np.array(values[:3])
                    triangle = np.array(values[3:12]).reshape(3, 3)
                    self.assertAlmostEqual(np.linalg.norm(normal), 1.0, places=6)
                    self.assertGreater(np.dot(normal, triangle.mean(axis=0) - center), 0)
                    geometric = np.cross(triangle[1] - triangle[0], triangle[2] - triangle[0])
                    length = np.linalg.norm(geometric)
                    self.assertGreater(length, 0)
                    np.testing.assert_allclose(normal, geometric / length, rtol=1e-6, atol=1e-6)


class TubeTests(unittest.TestCase):
    def test_faces_point_away_from_material(self):
        for axis, make in enumerate((geom.tube_x, geom.tube_y)):
            for segments in (3, 4, 28, 53):
                with self.subTest(axis=axis, segments=segments):
                    vertices, faces = make(2, 7, -3, 4, 1.7, 0.6, seg=segments)
                    triangles = np.asarray(vertices)[np.asarray(faces)]
                    normals = np.cross(triangles[:, 1] - triangles[:, 0],
                                       triangles[:, 2] - triangles[:, 0])
                    radial = np.delete(triangles, axis, axis=2) - [-3, 4]
                    radii = np.linalg.norm(radial, axis=2)
                    # On the bore, away from the material means toward the axis.
                    for radius, direction in ((1.7, 1), (0.6, -1)):
                        wall = np.isclose(radii, radius).all(axis=1)
                        self.assertEqual(wall.sum(), 2 * segments)
                        radial_normals = np.delete(normals[wall], axis, axis=1)
                        dots = (radial_normals * radial[wall].mean(axis=1)).sum(axis=1)
                        self.assertTrue(np.all(direction * dots > 0))
                    for end, direction in ((2, -1), (7, 1)):
                        cap = (triangles[:, :, axis] == end).all(axis=1)
                        self.assertEqual(cap.sum(), 2 * segments)
                        self.assertTrue(np.all(direction * normals[cap, axis] > 0))

    def test_signed_volume_matches_polygonal_annulus(self):
        for axis, make in enumerate((geom.tube_x, geom.tube_y)):
            for segments in (3, 4, 28, 53):
                with self.subTest(axis=axis, segments=segments):
                    vertices, faces = make(2, 7, -3, 4, 1.7, 0.6, seg=segments)
                    triangles = np.asarray(vertices)[np.asarray(faces)]
                    volume = np.einsum("ij,ij->i", triangles[:, 0],
                                       np.cross(triangles[:, 1], triangles[:, 2])).sum() / 6
                    area = segments * np.sin(2 * np.pi / segments) * (1.7**2 - 0.6**2) / 2
                    self.assertAlmostEqual(volume, area * (7 - 2))


if __name__ == "__main__":
    unittest.main()
