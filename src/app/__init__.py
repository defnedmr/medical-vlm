"""Gradio demo. The settings below must be in place before Gradio is imported."""

import os
from pathlib import Path

# Uploaded images are patient data: keep the copies in an ignored folder and send nothing outside.
os.environ.setdefault("GRADIO_TEMP_DIR", str(Path(__file__).parents[2] / "data" / "gradio_tmp"))
os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
os.environ["HF_HUB_OFFLINE"] = "1"
