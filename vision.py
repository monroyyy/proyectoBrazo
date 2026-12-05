import cv2
import numpy as np

COLOR_RANGES = {
    "red": ([135, 200, 103], [179, 255, 255]),
    "orange": ([0, 240, 94], [8, 255, 255]),
    "pink": ([110, 130, 150], [165, 255, 255]),
    "yellow": ([10, 225, 175], [20, 255, 255]),
    "green": ([25, 100, 50], [85, 255, 255]),
    "blue": ([90, 90, 111], [110, 255, 255]),
    "purple": ([120, 80, 70], [125, 255, 255]),
}

COLOR_ALIASES = {
    "rojo": "red",
    "naranja": "orange",
    "rosa": "pink",
    "amarillo": "yellow",
    "verde": "green",
    "azul": "blue",
    "morado": "purple",
}

BGR_COLORS = {
    "red": (0, 0, 255),
    "orange": (0, 165, 255),
    "pink": (147, 20, 255),
    "yellow": (0, 255, 255),
    "green": (0, 255, 0),
    "blue": (255, 0, 0),
    "purple": (255, 0, 255),
}


def get_color_ranges(name):
    """Retorna `(lower, upper)` en HSV como arrays de NumPy para un color dado."""
    canonical = COLOR_ALIASES.get(name.lower(), name.lower())
    bounds = COLOR_RANGES.get(canonical)
    if bounds is None:
        return None, None
    return np.array(bounds[0]), np.array(bounds[1])


def get_matrix_pos(x, y, w, h, frame_width, frame_height):
    """Convierte una caja delimitadora `(x, y, w, h)` a coordenadas `(fila, col)` en 1..3."""
    cx, cy = x + w // 2, y + h // 2
    col = min(3, max(1, int(cx // (frame_width / 3)) + 1))
    row = min(3, max(1, int(cy // (frame_height / 3)) + 1))
    return row, col


def open_camera(preferred_indices=(1, 0)):
    """Intenta abrir una cámara probando índices en orden; retorna `VideoCapture` o `None`."""
    for idx in preferred_indices:
        cap = cv2.VideoCapture(idx)
        if cap.isOpened():
            return cap
        cap.release()
    return None
