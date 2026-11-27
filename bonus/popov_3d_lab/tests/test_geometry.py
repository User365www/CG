import unittest

from app.geometry import build_mesh


class GeometryTests(unittest.TestCase):
    def test_mesh_contains_vertices_and_faces(self):
        mesh = build_mesh()
        self.assertGreater(mesh["vertex_count"], 0)
        self.assertGreater(mesh["face_count"], 0)
        self.assertEqual(len(mesh["vertices"][0]), 3)

    def test_all_face_indices_are_valid(self):
        mesh = build_mesh()
        vertex_count = mesh["vertex_count"]
        for face in mesh["faces"]:
            self.assertEqual(len(face["indices"]), 4)
            for index in face["indices"]:
                self.assertGreaterEqual(index, 0)
                self.assertLess(index, vertex_count)

    def test_front_faces_have_texture_coordinates(self):
        mesh = build_mesh()
        front_faces = [face for face in mesh["faces"] if face["kind"] == "front"]
        self.assertTrue(front_faces)
        self.assertTrue(all("tex" in face for face in front_faces))


if __name__ == "__main__":
    unittest.main()
