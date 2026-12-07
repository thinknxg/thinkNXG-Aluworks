"""Calculation engines. One shared pipeline (calculators/pipeline.py); each technology contributes a post-processing hook."""

from thinknxg_aluworks.calculators.aluminium import engine as _aluminium
from thinknxg_aluworks.calculators.upvc import engine as _upvc
from thinknxg_aluworks.calculators.wood import engine as _wood

ENGINES = {"aluminium": _aluminium, "upvc": _upvc, "wood": _wood}
