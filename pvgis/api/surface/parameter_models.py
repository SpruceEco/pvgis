from enum import Enum


class SurfacePositionOptimizerMethod(str, Enum):
    brute = "Brute"
    shgo = "SHGO"
    cg = "CG"
    powell = "Powell"
    nelder_mead = "Nelder-Mead"  # Not working properly right now
    bfgs = "BFGS"  # Not working properly right now
    l_bfgs_b = "L-BFGS-B"
    direct = "DIRECT"


class SurfacePositionOptimizerMethodSHGOSamplingMethod(str, Enum):
    halton = "halton"
    sobol = "sobol"
    simplicial = "simplicial"


class SurfacePositionOptimizerMode(str, Enum):
    Orientation = "Orientation"
    Tilt = "Tilt"
    Orientation_and_Tilt = "Orientation & Tilt"
    NoneValue = "None"


class SurfacePositionOptimizerModeWithoutNone(str, Enum):
    Orientation = "Orientation"
    Tilt = "Tilt"
    Orientation_and_Tilt = "Orientation & Tilt"


MINIMIZE_METHODS = [
    SurfacePositionOptimizerMethod.bfgs,
    SurfacePositionOptimizerMethod.cg,
    SurfacePositionOptimizerMethod.l_bfgs_b,
]

NOT_IMPLEMENTED_OPTIMIZATION_METHODS = [
    SurfacePositionOptimizerMethod.powell,
    SurfacePositionOptimizerMethod.nelder_mead,
    SurfacePositionOptimizerMethod.direct,
]

DONT_TEST_OPTIMIZATION_METHODS = NOT_IMPLEMENTED_OPTIMIZATION_METHODS + [
    SurfacePositionOptimizerMethod.brute,
    SurfacePositionOptimizerMethod.shgo,
    SurfacePositionOptimizerMethod.cg,
    SurfacePositionOptimizerMethod.bfgs,
]
