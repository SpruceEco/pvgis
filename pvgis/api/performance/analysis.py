import numpy
from devtools import debug
from numpy import where
from pandas import DatetimeIndex, Timestamp

from pvgis.api.power.photovoltaic_module import PhotovoltaicModuleType
from pvgis.core.arrays import create_array
from pvgis.api.performance.helpers import kilofy_unit
from pvgis.api.statistics.energy import (
    count_aggregation_periods,
    integrate_flux_to_irradiation_wh_per_m2,
)
from pvgis.api.statistics.polars import (
    calculate_mean_of_series_per_time_unit,
    calculate_statistics,
)
from pvgis.constants import (
    ARRAY_BACKEND_DEFAULT,
    DATA_TYPE_DEFAULT,
    DEBUG_AFTER_THIS_VERBOSITY_LEVEL,
    EFFECT_PERCENTAGE_COLUMN_NAME,
    EFFECTIVE_IRRADIANCE_COLUMN_NAME,
    GLOBAL_IN_PLANE_IRRADIANCE_AFTER_REFLECTIVITY_COLUMN_NAME,
    GLOBAL_IN_PLANE_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    IRRADIANCE_UNIT,
    MEAN_EFFECT_COLUMN_NAME,
    MEAN_EFFECTIVE_IRRADIANCE_COLUMN_NAME,
    MEAN_GLOBAL_IN_PLANE_IRRADIANCE_AFTER_REFLECTIVITY_COLUMN_NAME,
    MEAN_GLOBAL_IN_PLANE_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    MEAN_PHOTOVOLTAIC_ENERGY_COLUMN_NAME,
    MEAN_PHOTOVOLTAIC_POWER_COLUMN_NAME,
    MEAN_PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME,
    MEAN_REFLECTIVITY_EFFECT_COLUMN_NAME,
    MEAN_SPECTRAL_EFFECT_COLUMN_NAME,
    MEAN_SYSTEM_EFFICIENCY_EFFECT_COLUMN_NAME,
    MEAN_TEMPERATURE_AND_LOW_IRRADIANCE_EFFECT_COLUMN_NAME,
    PEAK_POWER_COLUMN_NAME,
    PHOTOVOLTAIC_ENERGY_COLUMN_NAME,
    PHOTOVOLTAIC_ENERGY_UNIT,
    PHOTOVOLTAIC_POWER_COLUMN_NAME,
    PHOTOVOLTAIC_POWER_UNIT,
    PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME,
    POWER_MODEL_COLUMN_NAME,
    REFLECTIVITY_COLUMN_NAME,
    REFLECTIVITY_EFFECT_PERCENTAGE_COLUMN_NAME,
    SPECTRAL_EFFECT_COLUMN_NAME,
    SPECTRAL_EFFECT_PERCENTAGE_COLUMN_NAME,
    STANDARD_DEVIATION_GLOBAL_IN_PLANE_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    STANDARD_DEVIATION_PHOTOVOLTAIC_POWER_COLUMN_NAME,
    STANDARD_DEVIATION_PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME,
    STANDARD_DEVIATION_REFLECTIVITY_EFFECT_COLUMN_NAME,
    STANDARD_DEVIATION_SPECTRAL_EFFECT_COLUMN_NAME,
    SYSTEM_EFFICIENCY_COLUMN_NAME,
    SYSTEM_EFFICIENCY_EFFECT_PERCENTAGE_COLUMN_NAME,
    TEMPERATURE_AND_LOW_IRRADIANCE_EFFECT_PERCENTAGE_COLUMN_NAME,
    TOTAL_EFFECT_COLUMN_NAME,
    TOTAL_GLOBAL_IN_PLANE_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    TOTAL_PHOTOVOLTAIC_POWER_COLUMN_NAME,
    TOTAL_PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME,
    TOTAL_REFLECTIVITY_EFFECT_COLUMN_NAME,
    TOTAL_SPECTRAL_EFFECT_COLUMN_NAME,
    TOTAL_SYSTEM_EFFICIENCY_EFFECT_COLUMN_NAME,
    TOTAL_TEMPERATURE_AND_LOW_IRRADIANCE_EFFECT_COLUMN_NAME,
    UNIT_FOR_EFFECTIVE_IRRADIANCE_COLUMN_NAME,
    UNIT_FOR_GLOBAL_IN_PLANE_IRRADIANCE_AFTER_REFLECTIVITY_COLUMN_NAME,
    UNIT_FOR_MEAN_EFFECT_COLUMN_NAME,
    UNIT_FOR_MEAN_EFFECTIVE_IRRADIANCE_COLUMN_NAME,
    UNIT_FOR_MEAN_GLOBAL_IN_PLANE_IRRADIANCE_AFTER_REFLECTIVITY_COLUMN_NAME,
    UNIT_FOR_MEAN_GLOBAL_IN_PLANE_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    UNIT_FOR_MEAN_PHOTOVOLTAIC_ENERGY_COLUMN_NAME,
    UNIT_FOR_MEAN_PHOTOVOLTAIC_POWER_COLUMN_NAME,
    UNIT_FOR_MEAN_PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME,
    UNIT_FOR_MEAN_REFLECTIVITY_EFFECT_COLUMN_NAME,
    UNIT_FOR_MEAN_SYSTEM_EFFICIENCY_EFFECT_COLUMN_NAME,
    UNIT_FOR_MEAN_TEMPERATURE_AND_LOW_IRRADIANCE_EFFECT_COLUMN_NAME,
    UNIT_FOR_PHOTOVOLTAIC_ENERGY_COLUMN_NAME,
    UNIT_FOR_TEMPERATURE_AND_LOW_IRRADIANCE_EFFECT_COLUMN_NAME,
    UNIT_FOR_TOTAL_EFFECT_COLUMN_NAME,
    UNIT_FOR_TOTAL_GLOBAL_IN_PLANE_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    UNIT_FOR_TOTAL_PHOTOVOLTAIC_POWER_COLUMN_NAME,
    UNIT_FOR_TOTAL_PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME,
    UNIT_FOR_TOTAL_REFLECTIVITY_EFFECT_COLUMN_NAME,
    UNIT_FOR_TOTAL_SPECTRAL_EFFECT_COLUMN_NAME,
    UNIT_FOR_TOTAL_SYSTEM_EFFICIENCY_EFFECT_COLUMN_NAME,
    VERBOSE_LEVEL_DEFAULT,
    PHOTOVOLTAIC_MODULE_TYPE_NAME,
    REAR_SIDE_GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    REAR_SIDE_REFLECTIVITY_COLUMN_NAME,
    IRRADIATION_UNIT,
)


def analyse_photovoltaic_performance(
    dictionary,
    timestamps: DatetimeIndex | Timestamp,
    frequency: str,
    rounding_places=1,
    dtype=DATA_TYPE_DEFAULT,
    array_backend=ARRAY_BACKEND_DEFAULT,
    verbose: int = VERBOSE_LEVEL_DEFAULT,
):
    """Analyze the photovoltaic performance from time-series data.

    Parameters
    ----------
    dictionary :
                Data containing time-series for various PV metrics.
    timestamps :
                Timestamps corresponding to the data points.
    frequency :
                Resampling frequency for mean calculations.
    rounding_places :
                Decimal places for rounding results.
    dtype :
                Data type for numerical calculations.

    Returns
    -------
    A dictionary with performance analysis results.

    Notes
    -----
    Workflow

    In-Plane Irradiance

    ┌───────────┘
    │ Reflectivity Effect
    └┐─────────────────
     ▼

    Irradiance After Reflectivity Loss

    ┌───────────┘
    │ Spectral Effect
    └┐───────────────
     ▼

    Effective Irradiance

    ┌───────────┘
    │ Temp. & Low Irradiance Coefficients
    └┐───────────────────────────────────
     ▼

    Effective Power

    ┌───────────┘
    │ System Loss
    └┐───────────
     ▼

    Photovoltaic Power Output

    ------------
    Total Change
    ------------

    """
    photovoltaic_module_type = dictionary.get(
        PHOTOVOLTAIC_MODULE_TYPE_NAME
    )  # NOTE IT IS IMPORTANT TO GET THE PHOTOVOLTAIC MODULE TYPE HERE AS IT IS USED TO DETERMINE THE INCLINED IRRADIANCE SERIES
    if photovoltaic_module_type == PhotovoltaicModuleType.Bifacial:
        inclined_irradiance_series = dictionary.get(
            GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME, numpy.array([])
        ) + dictionary.get(
            REAR_SIDE_GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
            numpy.array([]),
        )
    else:
        inclined_irradiance_series = dictionary.get(
            GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME, numpy.array([])
        )

    inclined_irradiance, inclined_irradiance_mean, inclined_irradiance_std, _ = (
        calculate_statistics(
            inclined_irradiance_series,
            timestamps,
            frequency,
            1,
            rounding_places,
            dictionary=dictionary,
        )
    )

    # Reflectivity
    if photovoltaic_module_type == PhotovoltaicModuleType.Bifacial:
        reflectivity_effect_series = dictionary.get(
            REFLECTIVITY_COLUMN_NAME, numpy.array([])
        ) + dictionary.get(
            REAR_SIDE_REFLECTIVITY_COLUMN_NAME,
            numpy.array([]),
        )
    else:
        reflectivity_effect_series = dictionary.get(
            REFLECTIVITY_COLUMN_NAME, numpy.array([])
        )

    (
        reflectivity_effect,
        reflectivity_effect_mean,
        reflectivity_effect_std,
        reflectivity_effect_percentage,
    ) = calculate_statistics(
        reflectivity_effect_series,
        timestamps,
        frequency,
        inclined_irradiance,
        rounding_places,
        dictionary=dictionary,
    )

    # After reflectivity
    irradiance_after_reflectivity_series = (
        inclined_irradiance_series + reflectivity_effect_series
    )
    (
        irradiance_after_reflectivity,
        irradiance_after_reflectivity_mean,
        _,
        _,
    ) = calculate_statistics(
        irradiance_after_reflectivity_series,
        timestamps=timestamps,
        frequency=frequency,
        reference_series=1,
        dictionary=dictionary,
    )

    # Spectral effect

    spectral_effect_series = dictionary.get(
        SPECTRAL_EFFECT_COLUMN_NAME, numpy.array([])
    )
    (
        spectral_effect,
        spectral_effect_mean,
        spectral_effect_std,
        spectral_effect_percentage,
    ) = calculate_statistics(
        spectral_effect_series,
        timestamps,
        frequency,
        irradiance_after_reflectivity,
        rounding_places,
        dictionary=dictionary,
    )

    effective_irradiance = irradiance_after_reflectivity + spectral_effect
    effective_irradiance_mean = (
        irradiance_after_reflectivity_mean + spectral_effect_mean
    )
    effective_irradiance_effect = effective_irradiance - inclined_irradiance

    photovoltaic_power_without_system_loss_series = dictionary.get(
        PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME, numpy.array([])
    )
    (
        photovoltaic_power_without_system_loss,
        photovoltaic_power_without_system_loss_mean,
        photovoltaic_power_without_system_loss_std,
        _,
    ) = calculate_statistics(
        photovoltaic_power_without_system_loss_series,
        timestamps,
        frequency,
        reference_series=1,
        rounding_places=rounding_places,
        dtype=dtype,
        array_backend=array_backend,
        dictionary=dictionary,
    )

    # Temperature & Low Irradiance

    photovoltaic_power_rating_model = dictionary.get(POWER_MODEL_COLUMN_NAME, None)
    temperature_and_low_irradiance_effect = (
        photovoltaic_power_without_system_loss - effective_irradiance
    )
    temperature_and_low_irradiance_effect_mean = (
        photovoltaic_power_without_system_loss_mean - effective_irradiance_mean
    )
    with numpy.errstate(divide="ignore", invalid="ignore"):  # if irradiance == 0
        temperature_and_low_irradiance_effect_percentage = where(
            effective_irradiance != 0,
            100
            * temperature_and_low_irradiance_effect
            / numpy.array(
                effective_irradiance
            ),  # still need to handle the case when effective_irradiance == 0  <-- single float
            0,
        ).item()  # get a Python float

    # System efficiency

    # Currently, the default system efficiency SYSTEM_EFFICIENCY
    # is a single and constant floating point number.

    # Nevertheless, we convert it to a series for the following two reasons :

    # 1. to make it easier for the function calculate_mean_of_series_per_time_unit()
    # to derive the quantity 'system_efficiency_effect_mean' :
    # essentially, the function polars.DataFrame() expects all input "data series" to be of the same length.

    # 2. to support scenarios of a fine-grained system efficiency time series
    if dictionary.get(SYSTEM_EFFICIENCY_COLUMN_NAME, None) is not None:
        system_efficiency_series = dictionary.get(SYSTEM_EFFICIENCY_COLUMN_NAME)
    else:
        array_parameters = {
            "shape": timestamps.shape,
            "dtype": dtype,
            "init_method": "ones",
            "backend": array_backend,
        }  # Borrow shape from timestamps
        system_efficiency_series = create_array(**array_parameters)
    system_efficiency = numpy.nanmedian(system_efficiency_series).astype(dtype)
    system_efficiency_effect = numpy.array(
        photovoltaic_power_without_system_loss * system_efficiency
        - photovoltaic_power_without_system_loss,
        dtype=dtype,
    ).item()  # Important !
    system_efficiency_effect_mean = calculate_mean_of_series_per_time_unit(
        photovoltaic_power_without_system_loss_mean * system_efficiency_series
        - photovoltaic_power_without_system_loss_mean,
        timestamps=timestamps,
        frequency=frequency,
        dictionary=dictionary,
    )
    with numpy.errstate(divide="ignore", invalid="ignore"):  # if irradiance == 0
        system_efficiency_effect_percentage = where(
            photovoltaic_power_without_system_loss != 0,
            100
            * system_efficiency_effect
            / numpy.array(
                photovoltaic_power_without_system_loss
            ),  # still need to handle the case when photovoltaic_power_without_system_loss == 0  <-- single float
            0,
        ).item()  # get a Python float

    peak_power = dictionary.get(PEAK_POWER_COLUMN_NAME, 1)

    if not isinstance(peak_power, list):
        # Photovoltaic Power
        photovoltaic_power_series = dictionary.get(
            PHOTOVOLTAIC_POWER_COLUMN_NAME, numpy.array([])
        )
        photovoltaic_power, photovoltaic_power_mean, photovoltaic_power_std, _ = (
            calculate_statistics(
                photovoltaic_power_series,
                timestamps,
                frequency,
                1,
                rounding_places,
                dictionary=dictionary,
            )
        )
        photovoltaic_energy = integrate_flux_to_irradiation_wh_per_m2(
            photovoltaic_power_series,
            timestamps,
            dictionary,
        )
        n_periods = count_aggregation_periods(timestamps, frequency)
        photovoltaic_energy_mean = photovoltaic_energy / n_periods
        # This series was multiplied by peak power. 1 kWp produces 1 W per
        # W/m², so the loss undoes that factor. A missing or zero rating stays 1.
        specific_photovoltaic_power = photovoltaic_power / (peak_power or 1)
        specific_photovoltaic_power_mean = photovoltaic_power_mean / (peak_power or 1)
    else:
        # Each surface was multiplied by its own rating. In-plane irradiance
        # for this dictionary is the sum of the surfaces, so the loss sums
        # each surface's watts divided by that surface's rating.
        photovoltaic_energy = 0
        specific_photovoltaic_power = 0
        specific_photovoltaic_power_mean = 0
        n_periods = count_aggregation_periods(timestamps, frequency)
        for idx, peak_power_value in enumerate(peak_power):
            surface_key = f"surface_{idx}"
            photovoltaic_power_series = dictionary.get(surface_key, {}).get(
                PHOTOVOLTAIC_POWER_COLUMN_NAME, numpy.array([])
            )
            photovoltaic_power, photovoltaic_power_mean, photovoltaic_power_std, _ = (
                calculate_statistics(
                    photovoltaic_power_series,
                    timestamps,
                    frequency,
                    1,
                    rounding_places,
                    dictionary=dictionary,
                )
            )
            photovoltaic_energy += integrate_flux_to_irradiation_wh_per_m2(
                photovoltaic_power_series,
                timestamps,
                dictionary,
            )
            specific_photovoltaic_power += photovoltaic_power / (peak_power_value or 1)
            specific_photovoltaic_power_mean += photovoltaic_power_mean / (
                peak_power_value or 1
            )
        photovoltaic_energy_mean = photovoltaic_energy / n_periods

    # Total effect, in the same units as in-plane irradiation
    total_effect = specific_photovoltaic_power - inclined_irradiance
    total_effect_mean = specific_photovoltaic_power_mean - inclined_irradiance_mean
    with numpy.errstate(divide="ignore", invalid="ignore"):  # if irradiance == 0
        total_effect_percentage = where(
            inclined_irradiance != 0,
            total_effect
            / numpy.array(inclined_irradiance)
            * 100,  # still need to handle the case when inclined_irradiance == 0  <-- single floar
            0,
        ).item()

    # Handle units

    inclined_irradiance, inclined_irradiance_unit = kilofy_unit(
        inclined_irradiance, IRRADIATION_UNIT
    )
    inclined_irradiance_mean, inclined_irradiance_mean_unit = kilofy_unit(
        inclined_irradiance_mean, IRRADIATION_UNIT
    )

    reflectivity_effect, reflectivity_effect_unit = kilofy_unit(
        reflectivity_effect, IRRADIATION_UNIT
    )
    reflectivity_effect_mean, reflectivity_effect_mean_unit = kilofy_unit(
        reflectivity_effect_mean, IRRADIATION_UNIT
    )

    irradiance_after_reflectivity, irradiance_after_reflectivity_unit = kilofy_unit(
        irradiance_after_reflectivity, IRRADIATION_UNIT
    )
    irradiance_after_reflectivity_mean, irradiance_after_reflectivity_mean_unit = (
        kilofy_unit(irradiance_after_reflectivity_mean, IRRADIATION_UNIT)
    )

    spectral_effect, spectral_effect_unit = kilofy_unit(
        spectral_effect, IRRADIATION_UNIT
    )
    spectral_effect_mean, spectral_effect_mean_unit = kilofy_unit(
        spectral_effect_mean, IRRADIATION_UNIT
    )

    effective_irradiance, effective_irradiance_unit = kilofy_unit(
        effective_irradiance, IRRADIATION_UNIT
    )
    effective_irradiance_mean, effective_irradiance_mean_unit = kilofy_unit(
        effective_irradiance_mean, IRRADIATION_UNIT
    )

    (
        photovoltaic_power_without_system_loss,
        photovoltaic_power_without_system_loss_unit,
    ) = kilofy_unit(photovoltaic_power_without_system_loss, PHOTOVOLTAIC_POWER_UNIT)
    (
        photovoltaic_power_without_system_loss_mean,
        photovoltaic_power_without_system_loss_mean_unit,
    ) = kilofy_unit(
        photovoltaic_power_without_system_loss_mean, PHOTOVOLTAIC_POWER_UNIT
    )

    (
        temperature_and_low_irradiance_effect,
        temperature_and_low_irradiance_effect_unit,
    ) = kilofy_unit(temperature_and_low_irradiance_effect, IRRADIATION_UNIT)
    (
        temperature_and_low_irradiance_effect_mean,
        temperature_and_low_irradiance_effect_mean_unit,
    ) = kilofy_unit(temperature_and_low_irradiance_effect_mean, IRRADIATION_UNIT)

    system_efficiency_effect, system_efficiency_effect_unit = kilofy_unit(
        system_efficiency_effect, PHOTOVOLTAIC_POWER_UNIT
    )
    system_efficiency_effect_mean, system_efficiency_effect_mean_unit = kilofy_unit(
        system_efficiency_effect_mean, PHOTOVOLTAIC_POWER_UNIT
    )

    photovoltaic_power, photovoltaic_power_unit = kilofy_unit(
        photovoltaic_power, PHOTOVOLTAIC_POWER_UNIT
    )
    photovoltaic_power_mean, photovoltaic_power_mean_unit = kilofy_unit(
        photovoltaic_power_mean, PHOTOVOLTAIC_POWER_UNIT
    )

    photovoltaic_energy, photovoltaic_energy_unit = kilofy_unit(
        photovoltaic_energy, PHOTOVOLTAIC_ENERGY_UNIT
    )
    photovoltaic_energy_mean, photovoltaic_energy_mean_unit = kilofy_unit(
        photovoltaic_energy_mean, PHOTOVOLTAIC_ENERGY_UNIT
    )

    total_effect, total_effect_unit = kilofy_unit(total_effect, IRRADIATION_UNIT)
    total_effect_mean, total_effect_mean_unit = kilofy_unit(
        total_effect_mean, IRRADIATION_UNIT
    )
    performance_analysis = {
        TOTAL_GLOBAL_IN_PLANE_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME: inclined_irradiance,
        UNIT_FOR_TOTAL_GLOBAL_IN_PLANE_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME: inclined_irradiance_unit,
        MEAN_GLOBAL_IN_PLANE_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME: inclined_irradiance_mean,
        UNIT_FOR_MEAN_GLOBAL_IN_PLANE_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME: inclined_irradiance_mean_unit,
        STANDARD_DEVIATION_GLOBAL_IN_PLANE_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME: inclined_irradiance_std,
        GLOBAL_IN_PLANE_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME: inclined_irradiance_series,
        #
        TOTAL_REFLECTIVITY_EFFECT_COLUMN_NAME: reflectivity_effect,
        UNIT_FOR_TOTAL_REFLECTIVITY_EFFECT_COLUMN_NAME: reflectivity_effect_unit,
        MEAN_REFLECTIVITY_EFFECT_COLUMN_NAME: reflectivity_effect_mean,
        UNIT_FOR_MEAN_REFLECTIVITY_EFFECT_COLUMN_NAME: reflectivity_effect_mean_unit,
        STANDARD_DEVIATION_REFLECTIVITY_EFFECT_COLUMN_NAME: reflectivity_effect_std,
        REFLECTIVITY_EFFECT_PERCENTAGE_COLUMN_NAME: reflectivity_effect_percentage,
        REFLECTIVITY_COLUMN_NAME: reflectivity_effect_series,
        #
        GLOBAL_IN_PLANE_IRRADIANCE_AFTER_REFLECTIVITY_COLUMN_NAME: irradiance_after_reflectivity,
        UNIT_FOR_GLOBAL_IN_PLANE_IRRADIANCE_AFTER_REFLECTIVITY_COLUMN_NAME: irradiance_after_reflectivity_unit,
        MEAN_GLOBAL_IN_PLANE_IRRADIANCE_AFTER_REFLECTIVITY_COLUMN_NAME: irradiance_after_reflectivity_mean,
        UNIT_FOR_MEAN_GLOBAL_IN_PLANE_IRRADIANCE_AFTER_REFLECTIVITY_COLUMN_NAME: irradiance_after_reflectivity_mean_unit,
        #
        TOTAL_SPECTRAL_EFFECT_COLUMN_NAME: spectral_effect,
        UNIT_FOR_TOTAL_SPECTRAL_EFFECT_COLUMN_NAME: spectral_effect_unit,
        MEAN_SPECTRAL_EFFECT_COLUMN_NAME: spectral_effect_mean,
        STANDARD_DEVIATION_SPECTRAL_EFFECT_COLUMN_NAME: spectral_effect_std,
        SPECTRAL_EFFECT_PERCENTAGE_COLUMN_NAME: spectral_effect_percentage,
        SPECTRAL_EFFECT_COLUMN_NAME: spectral_effect_series,
        #
        EFFECTIVE_IRRADIANCE_COLUMN_NAME: effective_irradiance,
        UNIT_FOR_EFFECTIVE_IRRADIANCE_COLUMN_NAME: effective_irradiance_unit,
        MEAN_EFFECTIVE_IRRADIANCE_COLUMN_NAME: effective_irradiance_mean,
        UNIT_FOR_MEAN_EFFECTIVE_IRRADIANCE_COLUMN_NAME: effective_irradiance_mean_unit,
        #
        TOTAL_TEMPERATURE_AND_LOW_IRRADIANCE_EFFECT_COLUMN_NAME: temperature_and_low_irradiance_effect,
        UNIT_FOR_TEMPERATURE_AND_LOW_IRRADIANCE_EFFECT_COLUMN_NAME: temperature_and_low_irradiance_effect_unit,
        MEAN_TEMPERATURE_AND_LOW_IRRADIANCE_EFFECT_COLUMN_NAME: temperature_and_low_irradiance_effect_mean,
        UNIT_FOR_MEAN_TEMPERATURE_AND_LOW_IRRADIANCE_EFFECT_COLUMN_NAME: temperature_and_low_irradiance_effect_mean_unit,
        TEMPERATURE_AND_LOW_IRRADIANCE_EFFECT_PERCENTAGE_COLUMN_NAME: temperature_and_low_irradiance_effect_percentage,
        #
        TOTAL_PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME: photovoltaic_power_without_system_loss,
        UNIT_FOR_TOTAL_PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME: photovoltaic_power_without_system_loss_unit,
        MEAN_PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME: photovoltaic_power_without_system_loss_mean,
        UNIT_FOR_MEAN_PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME: photovoltaic_power_without_system_loss_mean_unit,
        STANDARD_DEVIATION_PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME: photovoltaic_power_without_system_loss_std,
        PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME: photovoltaic_power_without_system_loss_series,
        #
        TOTAL_SYSTEM_EFFICIENCY_EFFECT_COLUMN_NAME: system_efficiency_effect,
        UNIT_FOR_TOTAL_SYSTEM_EFFICIENCY_EFFECT_COLUMN_NAME: system_efficiency_effect_unit,
        MEAN_SYSTEM_EFFICIENCY_EFFECT_COLUMN_NAME: system_efficiency_effect_mean,
        UNIT_FOR_MEAN_SYSTEM_EFFICIENCY_EFFECT_COLUMN_NAME: system_efficiency_effect_mean_unit,
        SYSTEM_EFFICIENCY_EFFECT_PERCENTAGE_COLUMN_NAME: system_efficiency_effect_percentage,
        #
        TOTAL_PHOTOVOLTAIC_POWER_COLUMN_NAME: photovoltaic_power,
        UNIT_FOR_TOTAL_PHOTOVOLTAIC_POWER_COLUMN_NAME: photovoltaic_power_unit,
        MEAN_PHOTOVOLTAIC_POWER_COLUMN_NAME: photovoltaic_power_mean,
        UNIT_FOR_MEAN_PHOTOVOLTAIC_POWER_COLUMN_NAME: photovoltaic_power_mean_unit,
        STANDARD_DEVIATION_PHOTOVOLTAIC_POWER_COLUMN_NAME: photovoltaic_power_std,
        PHOTOVOLTAIC_POWER_COLUMN_NAME: photovoltaic_power_series,
        #
        PHOTOVOLTAIC_ENERGY_COLUMN_NAME: photovoltaic_energy,
        UNIT_FOR_PHOTOVOLTAIC_ENERGY_COLUMN_NAME: photovoltaic_energy_unit,
        MEAN_PHOTOVOLTAIC_ENERGY_COLUMN_NAME: photovoltaic_energy_mean,
        UNIT_FOR_MEAN_PHOTOVOLTAIC_ENERGY_COLUMN_NAME: photovoltaic_energy_mean_unit,
        #
        TOTAL_EFFECT_COLUMN_NAME: total_effect,
        UNIT_FOR_TOTAL_EFFECT_COLUMN_NAME: total_effect_unit,
        MEAN_EFFECT_COLUMN_NAME: total_effect_mean,
        UNIT_FOR_MEAN_EFFECT_COLUMN_NAME: total_effect_mean_unit,
        EFFECT_PERCENTAGE_COLUMN_NAME: total_effect_percentage,
    }
    if verbose > DEBUG_AFTER_THIS_VERBOSITY_LEVEL:
        debug(locals())

    return performance_analysis

    return performance_analysis


