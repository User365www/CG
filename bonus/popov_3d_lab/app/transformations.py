"""Матрицы однородных трёхмерных преобразований."""

import math
import numpy as np


def translation_matrix(tx: float, ty: float, tz: float) -> np.ndarray:
    """Матрица переноса."""
    return np.array(
        [
            [1.0, 0.0, 0.0, tx],
            [0.0, 1.0, 0.0, ty],
            [0.0, 0.0, 1.0, tz],
            [0.0, 0.0, 0.0, 1.0],
        ],
        dtype=float,
    )


def scaling_matrix(sx: float, sy: float, sz: float) -> np.ndarray:
    """Матрица масштабирования."""
    return np.array(
        [
            [sx, 0.0, 0.0, 0.0],
            [0.0, sy, 0.0, 0.0],
            [0.0, 0.0, sz, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ],
        dtype=float,
    )


def rotation_x_matrix(angle_degrees: float) -> np.ndarray:
    """Матрица вращения вокруг оси X."""
    angle = math.radians(angle_degrees)
    c, s = math.cos(angle), math.sin(angle)
    return np.array(
        [
            [1.0, 0.0, 0.0, 0.0],
            [0.0, c, -s, 0.0],
            [0.0, s, c, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ],
        dtype=float,
    )


def rotation_y_matrix(angle_degrees: float) -> np.ndarray:
    """Матрица вращения вокруг оси Y."""
    angle = math.radians(angle_degrees)
    c, s = math.cos(angle), math.sin(angle)
    return np.array(
        [
            [c, 0.0, s, 0.0],
            [0.0, 1.0, 0.0, 0.0],
            [-s, 0.0, c, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ],
        dtype=float,
    )


def rotation_z_matrix(angle_degrees: float) -> np.ndarray:
    """Матрица вращения вокруг оси Z."""
    angle = math.radians(angle_degrees)
    c, s = math.cos(angle), math.sin(angle)
    return np.array(
        [
            [c, -s, 0.0, 0.0],
            [s, c, 0.0, 0.0],
            [0.0, 0.0, 1.0, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ],
        dtype=float,
    )


def transformation_matrix(params: dict | None = None) -> np.ndarray:
    """
    Формирует итоговую матрицу:
        M = T · Rz · Ry · Rx · S

    Используются однородные координаты и столбцы-векторы.
    Поэтому масштабирование применяется первым, затем вращение,
    а перенос — последним.
    """
    params = params or {}

    tx = float(params.get("tx", 0.0))
    ty = float(params.get("ty", 0.0))
    tz = float(params.get("tz", 0.0))

    rx = float(params.get("rx", 18.0))
    ry = float(params.get("ry", -25.0))
    rz = float(params.get("rz", 0.0))

    scale = float(params.get("scale", 1.0))

    if not 0.1 <= scale <= 3.0:
        raise ValueError("Коэффициент масштабирования должен быть от 0.1 до 3.0.")

    return (
        translation_matrix(tx, ty, tz)
        @ rotation_z_matrix(rz)
        @ rotation_y_matrix(ry)
        @ rotation_x_matrix(rx)
        @ scaling_matrix(scale, scale, scale)
    )


def transform_point(point: tuple[float, float, float], matrix: np.ndarray) -> np.ndarray:
    """Преобразует точку 3D в однородных координатах."""
    vector = np.array([point[0], point[1], point[2], 1.0], dtype=float)
    result = matrix @ vector
    if result[3] != 0:
        result = result / result[3]
    return result[:3]
