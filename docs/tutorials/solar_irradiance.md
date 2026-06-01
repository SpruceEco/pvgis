---
icon: material/sun-wireless
title: Solar Irradiance
tags:
  - Development
  - Solar Irradiance
---

## Simulating horizontal irradiance

We can simulate solar irradiance components using PVGIS!

To start with,
let us check the interface of the `irradiance` commands:

``` bash exec="true" result="ansi" source="material-block" width="200"
pvgis irradiance --help
```

We can simulate all components of solar radiation: *direct*, *diffuse*, *reflected* and *global*. Let us begin, however, with the **global** and **direct** components. These are, after all, the ones we will compare against the SARAH-3 satellite-based observations.

### Global horizontal irradiance

As a first step, we can simulate the *global* ***horizontal*** irradiance over our location of interest and moment in time:

``` bash exec="true" result="ansi" source="material-block" width="200"
pvgis irradiance global horizontal \
    8.628 45.812 214 \
    '2024-01-27 12:00:00'
```

??? tip "Consult the help text!"

    It's always a good idea to consult the help for a command. While effort has been given to keep the same order for the input parameters, not all commands share the exact same required positional parameters!

    For the above command, we can get the help via:

    ``` bash exec="true" result="ansi" source="material-block" width="200"
    pvgis irradiance global horizontal --help
    ```


We can see how this simulated quantity breaks down in its sub-components too:

``` bash exec="true" result="ansi" source="material-block" width="200"
pvgis irradiance global horizontal \
    8.628 45.812 214 \
    '2024-01-27 12:00:00' \
    -vvv
```

### Direct horizontal irradiance

We will get the same simulated *direct* ***horizontal*** estimation by using the `direct horizontal` commands:

``` bash exec="true" result="ansi" source="material-block" width="200"
pvgis irradiance direct horizontal \
    8.628 45.812 214 \
    '2024-01-27 12:00:00'
```

### Diffuse horizontal irradiance

The diffuse component is the difference between *global* and *direct*.
As with the previous command examples,
we can derive the *diffuse* ***horizontal*** component via:

``` bash exec="true" result="ansi" source="material-block" width="200"
pvgis irradiance diffuse horizontal \
    8.628 45.812 214 \
    '2024-01-27 12:00:00'
```

## Satellite observations of solar irradiance

Instead of relying on the model, let's read-in observations of solar irradiance
from the SARAH-3 data collection:

### SARAH-3 SIS

- Read the `SIS` component from SARAH-3:

``` bash exec="true" result="ansi" source="material-block" width="200"
pvgis series select \
    data/sample_sarah3_sis_over_esti.nc \
    8.628 45.812 \
    '2024-01-27 12:00:00' \
    --neighbor-lookup nearest \
    --mask-and-scale \
    -v
```

### SARAH-3 SID

- Read the `SID` component from SARAH-3:
 
``` bash exec="true" result="ansi" source="material-block" width="200"
pvgis series select \
    data/sample_sarah3_sid_over_esti.nc \
    8.628 45.812 \
    --neighbor-lookup nearest \
    -v \
    --mask-and-scale \
    '2024-01-27 12:00:00'
```

!!! tip "Optional and required parameters"

    The latter command differs from the one before in that the order of the
    optional and required input parameters is not the same. The message here is
    that : indeed, we can mix the order of optional parameters in-between as
    long as we _keep_ strictly the order of the required ones, as indicated in
    the help section of a command.

    Just run `pvgis series select` and read the help text.

Indeed, the simulated values differ from the satellite-based observations retrieved from the SARAH-3 datasets.
Aren't they close enough? We need to keep in mind that a series of assumptions and simplifications are part of the solar radiation model.

## Direct normal irradiance

In estimating the photovoltaic power output, the solar radiation component with the greatest impact, is the *direct* ***normal*** irradiance.
From the theory, we know that:

<div class="no-abbreviation">
$$
\operatorname{DNI} = \frac{\operatorname{SID}}{\cos\!\left(\theta_{z}\right)}
$$
</div>

!!! seealso "See also"

    Equation 3-6 from  https://www.cmsaf.eu/SharedDocs/Literatur/document/2023/saf_cm_dwd_pum_meteosat_hel_sarah_3_3_pdf.pdf?__blob=publicationFile.

1. First, let's get the _zenith_ angle in radians

``` bash exec="true" result="ansi" source="material-block" width="200"
pvgis position zenith \
    8.628 45.812 \
    '2024-01-17 12:00:00'
```

2. Next, open a Python interpreter

    ``` bash
    python 
    ```

3. Set the _direct horizontal_ irradiance reported in SARAH-3
   and the _zenith_ angle calculated previously

    ```pycon exec="true" session="dni" source="above"
    >>> sid = 371.00000
    >>> solar_zenith_angle = 1.168
    ```

4. Calculate the `DNI` using simple Python

    ```pycon exec="true" session="dni" source="above"
    >>> from math import cos
    >>> print(f'DNI = {sid / cos(solar_zenith_angle)}') 
    ```

Let's compare with PVGIS' model:

``` bash exec="true" result="ansi" source="material-block" width="200"
pvgis irradiance direct normal '2024-01-27 12:00:00'
```

I guess we can _assume_ the model in the new software is close and not wildly out of range!
 
## Horizontal irradiance

If we simulate also the Direct Horizontal Component, it _should_ be close to the SARAH-3 observation.

Is it? Let's find out...

``` bash exec="true" result="ansi" source="above"
pvgis irradiance direct horizontal 8.628 45.812 214 '2024-01-27 12:00:00'
```

!!! note
    
    Isn't this close enough to 371?

## Inclined irradiance

Next, the simulated *direct* ***inclined*** component: 

``` bash exec="true" result="ansi" source="material-block" width="200"
pvgis irradiance direct inclined \
    8.628 45.812 214 180 45 \
    '2024-01-27 12:00:00'
```

And the simulated *global* ***inclined*** component is:

``` bash exec="true" result="ansi" source="material-block" width="200"
pvgis irradiance global inclined \
    8.628 45.812 210 180 45 \
    '2024-01-27 12:00:00'
```

Analytically, the above figure is broken down to its inclined components as:

``` bash exec="true" result="ansi" source="material-block" width="200"
pvgis irradiance global inclined \
    8.628 45.812 210 180 45 \
    '2024-01-27 12:00:00' \
    -vvv
```

!!! hint "Default orientation and tilt angles"

    The default values for the orientation and tilt angles of a solar surface
    are (currently) set to 180 and 45 degrees respectively.
    Hence, we'd get the same result if we 
    ``` bash exec="true" result="ansi" source="material-block" width="200"
    pvgis irradiance global horizontal \
        8.628 45.812 214 \
        '2014-01-27 12:00:00'
    ```

!!! attention "Extra information" 

    If we read the _SIS_ and _SID_ SARAH-3 components to get the Global Inclined Irradiance:

    ``` bash exec="true" result="ansi" source="material-block" width="200"
    pvgis irradiance global inclined \
        8.628 45.812 210 180 45 \
        '2024-01-27 12:00:00' \
        --global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
        --direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
        --neighbor-lookup nearest
    ```

* The _diffuse inclined_ component here uses, of course, SARAH-3 SIS and SID and it is calculated using the command:

``` bash exec="true" result="ansi" source="material-block" width="200"
pvgis irradiance diffuse inclined \
    8.628 45.812 210 180 45 \
    '2024-01-27 12:00:00' \
    --global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
    --neighbor-lookup nearest
```

## From normal to horizontal irradiance

$$
\mathrm{DHI} = \mathrm{DNI} \cdot \sin(\alpha_{\mathrm{solar}})
$$

``` bash exec="true" result="ansi" source="material-block" width="200"
pvgis position altitude \
    8.628 45.812 \
    '2024-01-17 12:00:00'
```

!!! tip "For verification!"

    ```pycon exec="true" session="normal-to-horizontal" source="above"
    >>> from math import sin
    >>> dni = 946.446
    >>> altitude = 0.403
    >>> print(dni * sin(altitude))
    ```
