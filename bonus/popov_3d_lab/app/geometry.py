"""Построение сетки объёмного текста по растровой маске букв."""

from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


TEXT = "ПОПОВ"
MASK_WIDTH = 112
MASK_HEIGHT = 32
CELL_SIZE = 0.09
EXTRUSION_DEPTH = 0.34

APP_DIR = Path(__file__).resolve().parent
FONT_PATH = APP_DIR / "assets" / "DejaVuSans-Bold.ttf"
TEXTURE_PATH = APP_DIR / "static" / "texture.png"


def _make_text_mask() -> Image.Image:
    """Растеризует фамилию в чёрно-белую маску фиксированного размера."""
    image = Image.new("L", (MASK_WIDTH, MASK_HEIGHT), 0)
    draw = ImageDraw.Draw(image)

    if not FONT_PATH.exists():
        raise FileNotFoundError(
            f"Не найден шрифт {FONT_PATH}. Проверьте наличие файла в app/assets."
        )

    font = None
    text_box = None
    for font_size in range(48, 7, -1):
        candidate = ImageFont.truetype(str(FONT_PATH), font_size)
        box = draw.textbbox((0, 0), TEXT, font=candidate, stroke_width=0)
        text_width = box[2] - box[0]
        text_height = box[3] - box[1]
        if text_width <= MASK_WIDTH - 4 and text_height <= MASK_HEIGHT - 4:
            font = candidate
            text_box = box
            break

    if font is None or text_box is None:
        raise RuntimeError("Не удалось подобрать размер шрифта для текстовой маски.")

    text_width = text_box[2] - text_box[0]
    text_height = text_box[3] - text_box[1]
    x = (MASK_WIDTH - text_width) / 2 - text_box[0]
    y = (MASK_HEIGHT - text_height) / 2 - text_box[1]
    draw.text((x, y), TEXT, fill=255, font=font)

    # Убираем полупрозрачные края, чтобы получить чёткую воксельную сетку.
    return image.point(lambda value: 255 if value >= 100 else 0)


def _make_texture(mask: Image.Image) -> None:
    """Создаёт цветную текстуру, которая накладывается на переднюю поверхность."""
    TEXTURE_PATH.parent.mkdir(parents=True, exist_ok=True)
    width, height = mask.size

    x_grid, y_grid = np.meshgrid(
        np.arange(width, dtype=np.float32),
        np.arange(height, dtype=np.float32),
    )
    horizontal = x_grid / max(width - 1, 1)
    wave = (np.sin(x_grid * 0.24 + y_grid * 0.42) + 1.0) / 2.0

    red = 30 + 48 * horizontal + 18 * wave
    green = 105 + 72 * (1.0 - horizontal) + 22 * wave
    blue = 150 + 80 * horizontal + 18 * (1.0 - wave)

    texture_array = np.stack([red, green, blue], axis=-1)
    texture_array = np.clip(texture_array, 0, 255).astype(np.uint8)
    texture = Image.fromarray(texture_array, mode="RGB")

    # Тонкие диагональные линии дают текстуре дополнительную фактуру.
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    for offset in range(-height, width, 9):
        overlay_draw.line(
            (offset, 0, offset + height, height),
            fill=(255, 255, 255, 28),
            width=1,
        )
    texture = Image.alpha_composite(texture.convert("RGBA"), overlay).convert("RGB")
    texture.save(TEXTURE_PATH, format="PNG")


def _build_voxel_mesh(mask: Image.Image) -> tuple[list, list]:
    """
    Создаёт поверхность из объёмных ячеек.

    vertices — массив координат вершин [x, y, z].
    faces — массив четырёхугольников, ссылающихся на индексы vertices.
    """
    pixels = mask.load()
    occupied = {
        (x, y)
        for y in range(MASK_HEIGHT)
        for x in range(MASK_WIDTH)
        if pixels[x, y] > 0
    }

    vertices: list[list[float]] = []
    faces: list[dict] = []
    vertex_index: dict[tuple[float, float, float], int] = {}

    half_depth = EXTRUSION_DEPTH / 2.0

    def add_vertex(point: tuple[float, float, float]) -> int:
        key = tuple(round(float(value), 5) for value in point)
        if key not in vertex_index:
            vertex_index[key] = len(vertices)
            vertices.append([float(value) for value in key])
        return vertex_index[key]

    def add_face(
        points: list[tuple[float, float, float]],
        kind: str,
        tex: list[int] | None = None,
    ) -> None:
        indices = [add_vertex(point) for point in points]
        face = {"indices": indices, "kind": kind}
        if tex is not None:
            face["tex"] = tex
        faces.append(face)

    for px, py in sorted(occupied, key=lambda item: (item[1], item[0])):
        x0 = (px - MASK_WIDTH / 2.0) * CELL_SIZE
        x1 = x0 + CELL_SIZE
        y_top = (MASK_HEIGHT / 2.0 - py) * CELL_SIZE
        y_bottom = y_top - CELL_SIZE
        z_front = half_depth
        z_back = -half_depth

        # Передняя и задняя поверхности каждой занятой ячейки.
        add_face(
            [
                (x0, y_bottom, z_front),
                (x1, y_bottom, z_front),
                (x1, y_top, z_front),
                (x0, y_top, z_front),
            ],
            "front",
            [px, py],
        )
        add_face(
            [
                (x0, y_bottom, z_back),
                (x0, y_top, z_back),
                (x1, y_top, z_back),
                (x1, y_bottom, z_back),
            ],
            "back",
            [px, py],
        )

        # Боковые грани строятся только на внешнем контуре символов.
        if (px - 1, py) not in occupied:
            add_face(
                [
                    (x0, y_bottom, z_back),
                    (x0, y_bottom, z_front),
                    (x0, y_top, z_front),
                    (x0, y_top, z_back),
                ],
                "left",
            )
        if (px + 1, py) not in occupied:
            add_face(
                [
                    (x1, y_bottom, z_back),
                    (x1, y_top, z_back),
                    (x1, y_top, z_front),
                    (x1, y_bottom, z_front),
                ],
                "right",
            )
        if (px, py - 1) not in occupied:
            add_face(
                [
                    (x0, y_top, z_back),
                    (x0, y_top, z_front),
                    (x1, y_top, z_front),
                    (x1, y_top, z_back),
                ],
                "top",
            )
        if (px, py + 1) not in occupied:
            add_face(
                [
                    (x0, y_bottom, z_back),
                    (x1, y_bottom, z_back),
                    (x1, y_bottom, z_front),
                    (x0, y_bottom, z_front),
                ],
                "bottom",
            )

    return vertices, faces


@lru_cache(maxsize=1)
def build_mesh() -> dict:
    """Возвращает готовую сетку и создаёт текстуру на диске."""
    mask = _make_text_mask()
    _make_texture(mask)
    vertices, faces = _build_voxel_mesh(mask)

    return {
        "text": TEXT,
        "vertices": vertices,
        "faces": faces,
        "vertex_count": len(vertices),
        "face_count": len(faces),
        "texture_url": "/static/texture.png",
        "mask_size": [MASK_WIDTH, MASK_HEIGHT],
        "cell_size": CELL_SIZE,
        "extrusion_depth": EXTRUSION_DEPTH,
    }
