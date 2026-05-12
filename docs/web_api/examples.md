---
icon: material/server-network
title: Examples
tags:
  - How-To
  - Web API
  - Examples
---


## Overview

<div class="grid cards" markdown>


  | Endpoint                                                                                                                                     | Description                                                                       |
  |----------------------------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------|
  | :octicons-command-palette-24: [performance/broadband-->](https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/docs#/Performance/performance-broadband){ .lg .middle }       |🔌Get the analysis of the photovoltaic performance                                 |
  | :octicons-command-palette-24: [power/broadband-->](https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/docs#/Power/power-broadband)                                        |🔌 Get the photovoltaic power output                                               |
  | :octicons-command-palette-24: [power/broadband-multiple-surfaces-->](https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/docs#/Power/power-broadband-multiple-surfaces)    |🔌 Get the photovoltaic power output over multiple surfaces                        |
  | :octicons-command-palette-24: [power/surface-position-optimisation-->](https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/docs#/Power/surface-position-optimisation)      | 📐 Get the optimal surface position for a photovoltaic module                     |
  | :octicons-command-palette-24: [solar-position/overview-->](https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/docs#/Solar-Position/overview)                              | :material-sun-angle: Get solar position parameters                                |
  | [**and more...**](https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/docs#/) |

</div>

## Photovoltaic performance

### Using the documentation page

Using the documentation page you can navigate and play with the currently available endpoints and the respective responses as in the example bellow.

<video style="width:100%" muted controls playsinline preload="metadata">
   <source src="../../videos/performance_production.mp4" type="video/mp4">
</video>


### In the browser


A complete day:

``` html
https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/performance/broadband?longitude=8.628&latitude=45.812&installation_height=0&surface_orientation=180&surface_tilt=45&start_time=2014-01-01T00%3A00%3A00&end_time=2014-01-01T23%3A59%3A59&frequency=Hourly&timezone=UTC&irradiance_source=SARAH-3&linke_turbidity_factor_series=2&albedo=0.2&horizon_profile=PVGIS&shading_model=PVGIS&photovoltaic_module=cSi%3AFree%20standing%202025&photovoltaic_module_type=Mono-Facial&bifacialy_factor=0.7&module_height=1&module_length=2&system_efficiency=0.86&power_model=Huld%202011&peak-power=1&angle_output_units=Radians&analysis=Simple&statistics=false&groupby=None&verbose=0&quiet=false&fingerprint=false&quick_response_code=None&metadata=false&surface_position_optimisation_mode=None&surface_position_optimisation_method=L-BFGS-B&sampling_method_shgo=sobol&number_of_sampling_points=100&iterations=20
```

A month:

``` html
https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/performance/broadband?longitude=8.628&latitude=45.812&installation_height=0&surface_orientation=180&surface_tilt=45&start_time=2014-01-01T00%3A00%3A00&end_time=2014-01-31T23%3A59%3A59&frequency=Hourly&timezone=UTC&irradiance_source=SARAH-3&linke_turbidity_factor_series=2&albedo=0.2&horizon_profile=PVGIS&shading_model=PVGIS&photovoltaic_module=cSi%3AFree%20standing%202025&photovoltaic_module_type=Mono-Facial&bifacialy_factor=0.7&module_height=1&module_length=2&system_efficiency=0.86&power_model=Huld%202011&peak-power=1&angle_output_units=Radians&analysis=Simple&statistics=false&groupby=None&verbose=0&quiet=false&fingerprint=false&quick_response_code=None&metadata=false&surface_position_optimisation_mode=None&surface_position_optimisation_method=L-BFGS-B&sampling_method_shgo=sobol&number_of_sampling_points=100&iterations=20
```

A year:

``` html
https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/performance/broadband?longitude=8.628&latitude=45.812&installation_height=0&surface_orientation=180&surface_tilt=45&start_time=2014-01-01T00%3A00%3A00&end_time=2014-12-31T23%3A59%3A59&frequency=Hourly&timezone=UTC&irradiance_source=SARAH-3&linke_turbidity_factor_series=2&albedo=0.2&horizon_profile=PVGIS&shading_model=PVGIS&photovoltaic_module=cSi%3AFree%20standing%202025&photovoltaic_module_type=Mono-Facial&bifacialy_factor=0.7&module_height=1&module_length=2&system_efficiency=0.86&power_model=Huld%202011&peak-power=1&angle_output_units=Radians&analysis=Simple&statistics=false&groupby=None&verbose=0&quiet=false&fingerprint=false&quick_response_code=None&metadata=false&surface_position_optimisation_mode=None&surface_position_optimisation_method=L-BFGS-B&sampling_method_shgo=sobol&number_of_sampling_points=100&iterations=20
```

Multiple years:

``` html
https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/performance/broadband?longitude=8.628&latitude=45.812&installation_height=0&surface_orientation=180&surface_tilt=45&start_time=2014-01-01T00%3A00%3A00&end_time=2024-12-31T23%3A59%3A59&frequency=Hourly&timezone=UTC&irradiance_source=SARAH-3&linke_turbidity_factor_series=2&albedo=0.2&horizon_profile=PVGIS&shading_model=PVGIS&photovoltaic_module=cSi%3AFree%20standing%202025&photovoltaic_module_type=Mono-Facial&bifacialy_factor=0.7&module_height=1&module_length=2&system_efficiency=0.86&power_model=Huld%202011&peak-power=1&angle_output_units=Radians&analysis=Simple&statistics=false&groupby=None&verbose=0&quiet=false&fingerprint=false&quick_response_code=None&metadata=false&surface_position_optimisation_mode=None&surface_position_optimisation_method=L-BFGS-B&sampling_method_shgo=sobol&number_of_sampling_points=100&iterations=20
```

### In the command line

A day:

``` bash
curl -X 'GET' \
  'https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/performance/broadband?longitude=8.628&latitude=45.812&installation_height=0&surface_orientation=180&surface_tilt=45&start_time=2014-01-01T00%3A00%3A00&end_time=2014-01-01T23%3A59%3A59&frequency=Hourly&timezone=UTC&irradiance_source=SARAH-3&linke_turbidity_factor_series=2&albedo=0.2&horizon_profile=PVGIS&shading_model=PVGIS&photovoltaic_module=cSi%3AFree%20standing%202025&photovoltaic_module_type=Mono-Facial&bifacialy_factor=0.7&module_height=1&module_length=2&system_efficiency=0.86&power_model=Huld%202011&peak-power=1&angle_output_units=Radians&analysis=Simple&statistics=false&groupby=None&verbose=0&quiet=false&fingerprint=false&quick_response_code=None&metadata=false&surface_position_optimisation_mode=None&surface_position_optimisation_method=L-BFGS-B&sampling_method_shgo=sobol&number_of_sampling_points=100&iterations=20' \
  -H 'accept: application/json'
```

A month:

``` bash
curl -X 'GET' \
  'https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/performance/broadband?longitude=8.628&latitude=45.812&installation_height=0&surface_orientation=180&surface_tilt=45&start_time=2014-01-01T00%3A00%3A00&end_time=2014-01-31T23%3A59%3A59&frequency=Hourly&timezone=UTC&irradiance_source=SARAH-3&linke_turbidity_factor_series=2&albedo=0.2&horizon_profile=PVGIS&shading_model=PVGIS&photovoltaic_module=cSi%3AFree%20standing%202025&photovoltaic_module_type=Mono-Facial&bifacialy_factor=0.7&module_height=1&module_length=2&system_efficiency=0.86&power_model=Huld%202011&peak-power=1&angle_output_units=Radians&analysis=Simple&statistics=false&groupby=None&verbose=0&quiet=false&fingerprint=false&quick_response_code=None&metadata=false&surface_position_optimisation_mode=None&surface_position_optimisation_method=L-BFGS-B&sampling_method_shgo=sobol&number_of_sampling_points=100&iterations=20' \
  -H 'accept: application/json'
```

A year:

``` bash
curl -X 'GET' \
  'https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/performance/broadband?longitude=8.628&latitude=45.812&installation_height=0&surface_orientation=180&surface_tilt=45&start_time=2014-01-01T00%3A00%3A00&end_time=2014-12-31T23%3A59%3A59&frequency=Hourly&timezone=UTC&irradiance_source=SARAH-3&linke_turbidity_factor_series=2&albedo=0.2&horizon_profile=PVGIS&shading_model=PVGIS&photovoltaic_module=cSi%3AFree%20standing%202025&photovoltaic_module_type=Mono-Facial&bifacialy_factor=0.7&module_height=1&module_length=2&system_efficiency=0.86&power_model=Huld%202011&peak-power=1&angle_output_units=Radians&analysis=Simple&statistics=false&groupby=None&verbose=0&quiet=false&fingerprint=false&quick_response_code=None&metadata=false&surface_position_optimisation_mode=None&surface_position_optimisation_method=L-BFGS-B&sampling_method_shgo=sobol&number_of_sampling_points=100&iterations=20' \
  -H 'accept: application/json'
```

Multiple years:

``` bash
curl -X 'GET' \
  'https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/performance/broadband?longitude=8.628&latitude=45.812&installation_height=0&surface_orientation=180&surface_tilt=45&start_time=2014-01-01T00%3A00%3A00&end_time=2024-12-31T23%3A59%3A59&frequency=Hourly&timezone=UTC&irradiance_source=SARAH-3&linke_turbidity_factor_series=2&albedo=0.2&horizon_profile=PVGIS&shading_model=PVGIS&photovoltaic_module=cSi%3AFree%20standing%202025&photovoltaic_module_type=Mono-Facial&bifacialy_factor=0.7&module_height=1&module_length=2&system_efficiency=0.86&power_model=Huld%202011&peak-power=1&angle_output_units=Radians&analysis=Simple&statistics=false&groupby=None&verbose=0&quiet=false&fingerprint=false&quick_response_code=None&metadata=false&surface_position_optimisation_mode=None&surface_position_optimisation_method=L-BFGS-B&sampling_method_shgo=sobol&number_of_sampling_points=100&iterations=20' \
  -H 'accept: application/json'
```
