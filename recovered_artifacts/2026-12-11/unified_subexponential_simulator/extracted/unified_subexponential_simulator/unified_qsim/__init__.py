"""Unified exact quantum simulation through verified phase-sum contraction."""
from .contraction import BudgetExceeded
from .simulator import Circuit, SimulatorConfig, UnifiedSimulator
from .values import ExactAmplitude, ExactReal

__all__ = ["Circuit", "SimulatorConfig", "UnifiedSimulator", "ExactAmplitude", "ExactReal", "BudgetExceeded"]
__version__ = "0.3.0"
