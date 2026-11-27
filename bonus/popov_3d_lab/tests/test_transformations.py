import unittest
import numpy as np

from app.transformations import (
    transformation_matrix,
    transform_point,
    translation_matrix,
    scaling_matrix,
)


class TransformationTests(unittest.TestCase):
    def test_identity_at_zero_rotation_and_unit_scale(self):
        matrix = transformation_matrix({
            "tx": 0, "ty": 0, "tz": 0,
            "rx": 0, "ry": 0, "rz": 0,
            "scale": 1,
        })
        np.testing.assert_allclose(matrix, np.eye(4), atol=1e-9)

    def test_translation(self):
        result = transform_point((1, 2, 3), translation_matrix(4, -1, 2))
        np.testing.assert_allclose(result, [5, 1, 5], atol=1e-9)

    def test_scaling(self):
        result = transform_point((1, 2, 3), scaling_matrix(2, 3, 4))
        np.testing.assert_allclose(result, [2, 6, 12], atol=1e-9)

    def test_matrix_is_four_by_four(self):
        matrix = transformation_matrix({"rx": 10, "ry": 20, "rz": 30, "scale": 1.2})
        self.assertEqual(matrix.shape, (4, 4))

    def test_invalid_scale(self):
        with self.assertRaises(ValueError):
            transformation_matrix({"scale": 5})


if __name__ == "__main__":
    unittest.main()
