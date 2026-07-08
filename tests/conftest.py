"""Coloca src/ no path para os testes importarem os módulos diretamente."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
