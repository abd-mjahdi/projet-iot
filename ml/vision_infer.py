"""TFLite plant health (healthy / unhealthy). Used on the Pi, not for T/H forecast."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import cv2
import numpy as np

log = logging.getLogger(__name__)

ML_DIR = Path(__file__).resolve().parent
DEFAULT_MODEL = ML_DIR / "models" / "plant_model.tflite"
DEFAULT_LABELS = ML_DIR / "models" / "labels.txt"

_interpreter: Any = None
_input_details: Any = None
_output_details: Any = None
_labels: list[str] | None = None


def _load_interpreter():
    try:
        from ai_edge_litert.interpreter import Interpreter
    except ImportError:
        try:
            from tflite_runtime.interpreter import Interpreter
        except ImportError:
            from tensorflow.lite.python.interpreter import Interpreter  # type: ignore

    return Interpreter


def dequantize(values: np.ndarray, details: dict) -> np.ndarray:
    if np.issubdtype(values.dtype, np.integer):
        scale, zero_point = details["quantization"]
        if scale:
            return (values.astype(np.float32) - zero_point) * scale
    return values.astype(np.float32)


def load_model(
    model_path: Path | None = None,
    labels_path: Path | None = None,
) -> None:
    global _interpreter, _input_details, _output_details, _labels
    model_path = Path(model_path or DEFAULT_MODEL)
    labels_path = Path(labels_path or DEFAULT_LABELS)
    if not model_path.is_file() or not labels_path.is_file():
        raise FileNotFoundError(
            f"Modèle vision manquant: {model_path} / {labels_path}"
        )
    _labels = [
        line.strip()
        for line in labels_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    Interpreter = _load_interpreter()
    _interpreter = Interpreter(model_path=str(model_path))
    _interpreter.allocate_tensors()
    _input_details = _interpreter.get_input_details()[0]
    _output_details = _interpreter.get_output_details()[0]
    log.info("Modèle vision chargé (%s)", model_path.name)


def classify_image(image_path: Path | str) -> dict[str, Any]:
    """Return {label, status, confidence} from a JPEG/PNG on disk."""
    global _interpreter
    if _interpreter is None:
        load_model()
    assert _interpreter is not None and _input_details is not None
    assert _output_details is not None and _labels is not None

    shape = _input_details["shape"]
    if len(shape) != 4 or shape[0] != 1 or shape[3] != 3:
        raise ValueError(f"Entrée modèle inattendue: {shape}")

    image = cv2.imread(str(image_path))
    if image is None:
        raise ValueError(f"Image illisible: {image_path}")
    image = cv2.resize(image, (int(shape[2]), int(shape[1])))
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB).astype(np.float32)

    input_dtype = _input_details["dtype"]
    if np.issubdtype(input_dtype, np.integer):
        scale, zero_point = _input_details["quantization"]
        if not scale:
            raise ValueError("Tenseur d'entrée sans échelle de quantification.")
        image = np.round(image / scale + zero_point)
        limits = np.iinfo(input_dtype)
        image = np.clip(image, limits.min, limits.max).astype(input_dtype)
    else:
        image = (image / 255.0).astype(input_dtype)

    _interpreter.set_tensor(_input_details["index"], np.expand_dims(image, axis=0))
    _interpreter.invoke()
    scores = dequantize(
        _interpreter.get_tensor(_output_details["index"]), _output_details
    ).reshape(-1)

    if len(scores) != len(_labels):
        raise ValueError(
            f"{len(scores)} scores vs {len(_labels)} labels"
        )
    index = int(np.argmax(scores))
    label = _labels[index].strip().lower()
    if label not in ("healthy", "problem", "unhealthy"):
        raise ValueError(f"Label inconnu: {label!r}")
    status = "HEALTHY" if label == "healthy" else "UNHEALTHY"
    confidence = None
    if np.all(scores >= 0) and np.isclose(float(np.sum(scores)), 1.0, atol=0.05):
        confidence = round(float(scores[index]) * 100.0, 1)
    return {"label": label, "status": status, "confidence": confidence}
