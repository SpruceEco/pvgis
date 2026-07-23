from typing import Callable

from numpy import inf, ndarray
from scipy.optimize import Bounds, OptimizeResult, brute, minimize, shgo

from pvgis import SurfaceTilt
from pvgis.api.surface.parameter_models import (
    MINIMIZE_METHODS,
    SurfacePositionOptimizerMethod,
    SurfacePositionOptimizerMethodSHGOSamplingMethod,
    SurfacePositionOptimizerMode,
)
from pvgis.api.surface.recommender import recommend_surface_position
from pvgis.constants import (
    DEBUG_AFTER_THIS_VERBOSITY_LEVEL,
    HASH_AFTER_THIS_VERBOSITY_LEVEL,
    LOG_LEVEL_DEFAULT,
    NUMBER_OF_SAMPLING_POINTS_SURFACE_POSITION_OPTIMIZATION,
    OPTIMISER_GRADIENT_TOLERANCE,
    VERBOSE_LEVEL_DEFAULT,
    WORKERS_FOR_SURFACE_POSITION_OPTIMIZATION,
)
from pvgis.log import log_data_fingerprint, logger


def optimizer(
    objective_function_arguments: dict,
    func: Callable,
    method: SurfacePositionOptimizerMethod = SurfacePositionOptimizerMethod.l_bfgs_b,
    number_of_sampling_points: int = NUMBER_OF_SAMPLING_POINTS_SURFACE_POSITION_OPTIMIZATION,
    iterations: int = 100,
    precision_goal: float = 1e-4,
    mode: SurfacePositionOptimizerMode = SurfacePositionOptimizerMode.Tilt,
    bounds: tuple | Bounds = Bounds(
        lb=SurfaceTilt().min_radians, ub=SurfaceTilt().max_radians
    ),
    jacobian: str | bool = "2-point",
    convergence_verbosity: bool = False,
    gradient_tolerance: float = OPTIMISER_GRADIENT_TOLERANCE,
    workers: int = WORKERS_FOR_SURFACE_POSITION_OPTIMIZATION,
    sampling_method_shgo: SurfacePositionOptimizerMethodSHGOSamplingMethod = SurfacePositionOptimizerMethodSHGOSamplingMethod.sobol,
    verbose: int = VERBOSE_LEVEL_DEFAULT,
    log: int = LOG_LEVEL_DEFAULT,
) -> OptimizeResult | ndarray:

    optimal_position = OptimizeResult()
    if verbose > HASH_AFTER_THIS_VERBOSITY_LEVEL:
        logger.debug(
            f"i Estimate optimal positioning",
            alt=f"i [bold]Estimate[/bold] the [magenta]optimal positioning[/magenta]",
        )
    try:
        if method == SurfacePositionOptimizerMethod.shgo:
            optimal_position = shgo(
                func=func,
                bounds=bounds,
                args=(objective_function_arguments, mode),
                n=number_of_sampling_points,
                iters=iterations,
                options={"f_tol": precision_goal, "disp": False},
                sampling_method=sampling_method_shgo,
                workers=workers,
            )
        elif method == SurfacePositionOptimizerMethod.brute:
            optimal_position: ndarray = brute(
                func=func,
                ranges=bounds,
                args=(objective_function_arguments, mode),
                finish=None,
                workers=workers,
            )
        elif method in MINIMIZE_METHODS:
            recommended_surface_position = recommend_surface_position(
                mode=mode,
                latitude=objective_function_arguments["latitude"],
                recommended_surface_tilt=objective_function_arguments["latitude"],
            )
            optimiser_options = {
                "maxiter": iterations,
                "gtol": gradient_tolerance,
                "ftol": precision_goal,
            }
            # L-BFGS-B deprecates the `disp` and `iprint` options (SciPy 1.18.0).
            if method != SurfacePositionOptimizerMethod.l_bfgs_b:
                optimiser_options["disp"] = convergence_verbosity
            # NOTE Only CG supports the 'norm' option; avoid passing it for other methods (e.g., L-BFGS-B)
            if method == SurfacePositionOptimizerMethod.cg:
                optimiser_options["norm"] = inf
            # NOTE Only L-BFGS-B supports the 'maxls' option; avoid passing it for other methods (e.g., CG)
            if method == SurfacePositionOptimizerMethod.l_bfgs_b:
                optimiser_options["maxls"] = 100

            optimal_position = minimize(
                fun=lambda x: func(x, objective_function_arguments, mode),
                x0=recommended_surface_position,  # initial guess
                method=method,
                jac=jacobian,
                bounds=bounds,
                options=optimiser_options,
            )
        else:
            raise ValueError(
                f"At the moment only the methods {MINIMIZE_METHODS} are implemented !"
            )  # watch out for when the method passed is not shgo or brute. FIX THIS

        if verbose > DEBUG_AFTER_THIS_VERBOSITY_LEVEL:
            from devtools import debug

            debug(locals())

        log_data_fingerprint(
            data=optimal_position,
            log_level=log,
            hash_after_this_verbosity_level=HASH_AFTER_THIS_VERBOSITY_LEVEL,
        )

        return optimal_position

    except Exception as e:
        raise Exception(f"{e}")
