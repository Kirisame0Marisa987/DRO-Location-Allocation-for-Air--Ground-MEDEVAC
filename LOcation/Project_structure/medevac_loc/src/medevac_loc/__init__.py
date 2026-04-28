"""medevac_loc -- DRO air-ground intermodal MEDEVAC location-allocation.

Current status:
  * Domain + decomposition solvers implemented (monolithic / standard / nested).
  * Use cases split by responsibility (solve vs. out-of-sample evaluation).
  * Instance generation supports built-in tiny fixture and custom JSON maps.
  * Frontend options include HTML report, Streamlit, and Tkinter desktop app.
  * Unified JSON run config keeps CLI/frontend/backend parameters in sync.
  * Test tooling includes per-module feedback with timeout isolation.
"""

__version__ = "0.1.0"
