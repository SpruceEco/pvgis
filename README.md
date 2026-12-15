# Photovoltaic Geographic Information System (**PVGIS**)

[![pipeline status](https://code.europa.eu/pvgis/pvgis/badges/main/pipeline.svg)](https://code.europa.eu/pvgis/pvgis/-/commits/main)
[![coverage report](https://code.europa.eu/pvgis/pvgis/badges/main/coverage.svg)](https://code.europa.eu/pvgis/pvgis/-/commits/main)
[![Latest Release](https://code.europa.eu/pvgis/pvgis/-/badges/release.svg)](https://code.europa.eu/pvgis/pvgis/-/releases)

## In a nutshell

_**P**hotovoltaic **G**eographic **I**nformation **S**ystem_ [^1][^2][^3] is the European Commission's public web service for estimating photovoltaic ⚡ energy production and 🔆 solar radiation.

### Who is PVGIS for?

***For everyone!***. Citizens & prosumers, professionals as well as researchers & developers can use the multiple interfaces giving them the right mix of ease of use and complexity.

### What is the science behind PVGIS?

- Solar positioning : [NOOA Solar geometry][NOAA_SOLAR_POSITION], Jenčo (1992) [\[1\]](#references), and more.
- Irradiance modelling : Hofierka and Suri (2002) [\[2\]](#references), Muneer (1990) [\[3\]](#references), Martín and Ruiz (2005) [\[4\]](#references).
- Photovoltaic performance : Huld et al. (2011) [\[5\]](#references), Faiman (2008) [\[6\]](#references).


### Open by design

🔓 PVGIS 6 is __open by design__ and is available under [EUPL 1.2](LICENSE)

> *Public Money 👥💶, Public Code 👥`01`*  

![](docs/images/logo_EUPL.png){align=right height=100px width=100px}

**PVGIS** is developed and maintained by

  > the _Energy Efficiency & Renewables Unit (Ispra, Italy)_  
  > under the _Energy, Transport & Climate directorate_  
  > in the _Joint Research Centre_ [(JRC)][JRC], _European Commission_

This project is built exclusively from open-source components and aligns with the [European Open Source Strategy](https://commission.europa.eu/about/departments-and-executive-agencies/digital-services/open-source-software-strategy_en).

### Public code & SaaS [^6]

This repository hosts **PVGIS 6**, a brand-new all-Python & NumPy implementation of _PVGIS_ [^1][^6]. It is a prototype meant to replace the legacy C/C++ engine behind the current public web service. **Expect regular updates at this stage of the project!**
Visit the service API landing page [here](https://photovoltaic-geographic-information-system.ec.europa.eu/api/).

Other available documentation resources for developers are:

- [Swagger UI](https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/docs)
- [Redoc](https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/redoc)

> Note!
> A new frontend page for PVGIS is available!

### What is PVGIS _version 6_?

**PVGIS version 6**  _(<u>this repository</u>)_ is a re-development of the software that powers the European Commission’s public web service for solar energy.
Based on [Python](https://www.python.org/) & [NumPy](https://numpy.org/), this new version is fast, feature‑complete, and easy to use whether from code or command line.

### What can PVGIS do?

**PVGIS** provides location-specific solar energy calculations for any point on Earth 🌍 (given appropriate input data) and supports researchers, engineers, and solar enthusiasts worldwide to build informed decisions about solar energy projects.

### Features & Capabilities

PVGIS offers cost-free public service insights on solar radiation and photovoltaic performance,
providing location-specific estimates of power output for systems using various PV technologies.

- __Photovoltaic Potential__ for various technologies for grid-connected & stand-alone systems

  ![Energy summary](docs/images/pvgis6_energy_summary.gif)

- __Solar Irradiance Analysis__ for global, direct and diffuse irradiance

  ![Analysis of Solar Irradiance Components](docs/images/pvgis6_power_series.gif)

- __Solar Position Analysis__ based on various algorithms, the default being NOAA's solar geometry model

  ![Analysis of Solar Position](docs/images/pvgis6_solar_position.gif)

- __Tracking mounts__ (horizontal, vertical, inclined, two-axis)

- __Battery__ energy balance against a daily load (`energy summary battery`)

  ![Energy summary battery](docs/images/pvgis6_energy_summary_battery.gif)

- [Fingerprinted](docs/cli/fingerprint.md) reproducible calculations & [QR-Code](docs/cli/qrcode.md) shareable results
  
  <img src="docs/images/pvgis6_example_of_energy_summary_qr_code.png" alt="QR-Code" width="200"/>

- __Time Series__ of

    - Photovoltaic power (`power series surface`) and energy (`energy summary surface`)
    - Solar radiation
    - Temperature & wind speed
    - Typical meteorological year for 9 climate variables and multiple methods

- __Coverage & Maps__ [^1][^4]
    - Service:
        - Spatial coverage: 🌍 Global land, plus 25 km into the sea from the coastline.
        - Time period: 2014-2025
    - Locally:
        - Depends entirely on your dataset.

- __Public Service__ [^1][^6]

    - Supported by the 🇪🇺 European Commission
    - Cost free
    - Open access
    - > 50K Web API requests / week [^4]

-  __Languages__ [^1][^7]

    ![](docs/images/languages-in-pvgis.svg){align=right height=100px width=100px}

    - English
    - French _(Not available yet)_
    - German _(Not avaialble yet)_
    - Italian _(Not available yet)_
    - Spanish _(Note available yet)_

## 📚 Documentation

> Visit the documentation [page](https://pvgis.pages.code.europa.eu/pvgis/).

## Installation

* [Installation](#installation)
    * [Requirements](#requirements)
    * [Environment setup](#environment-setup)
    * [Installation from source](#installation-from-source)
        * [Simple install](#simple-install)
        * [Install a tagged version](#install-a-tagged-version)
        * [Install using `uv`](#install-using-uv)
    * [Conda](#conda)
    * [For Developers](#for-developers)
        * [Using pip](#using-pip)
        * [Conda](#conda)
    * [Verify](#verify)
    * [After the installation](#after-the-installation)
* [Uninstall](#uninstall)
* [Contact and Support](#contact--support)

### Requirements

- An [operating system that supports Python][python-operating-systems]
- A [Python virtual environment][python-virtual-environment]

[python-operating-systems]: https://www.python.org/downloads/operating-systems/
[python-virtual-environment]: https://peps.python.org/pep-0405/

### Environment setup

To begin with, **create a Python [virtual environment][venv]!** and activate it:

On Linux:

``` bash
python -m venv .venv
source .venv/bin/activate
```

On Windows:

```bash
python -m venv .venv
source .venv/Scripts/activate
```

[venv]: https://docs.python.org/3/library/venv.html

> **Tip !** 
> **Disallow to install outside a virtual environment**
> 
> Forgetting to activate a virtual environment will install various packages outside virtual environments at a system-wide level which, over time, will likely lead to errors.
>
> By setting for example in `.bashrc` or `.zshrc`
> the environment variable `PIP_REQUIRE_VIRTUALENV` to `true`
> and re-starting your shell,
> `pip` will refuse to install anything outside a virtual environment.
> 
> ``` bash
> export PIP_REQUIRE_VIRTUALENV=true
> ```

> **Tip !**
> **Use `direnv` to work seamlessly with virtual environments**
>
> Regardless of our favourite programming language or tool to manage environments,
> chances are high we'd benefit from using [`direnv`][direnv]. In the context of a Python package,
> `direnv` supports all such well known tools from standard `venv`, `pyenv` and `pipenv`,
> to `anaconda`, `Poetry`, `Hatch`, `Rye` and `PDM`.
> Have a look at [direnv's Wiki page for Python][direnv-wiki-python].
> 
> `pvgis` is developed inside a virtual environment
> (re-)created and (re-)activated via `direnv`.
> The following `.envrc` does all of it:
> 
> ``` title=".envrc"
> export VIRTUAL_ENV=".venv"
> layout python-venv python3.11
> ```
>
> In case you are using `uv` add the following lines instead:
> ``` title=".envrc"
> export VIRTUAL_ENV=.venv
> export UV_PROJECT_ENVIRONMENT=.venv
> layout uv
> export CUSTOM_PS1=mycustomPS1
>```
>
> Find more about `layout python` in [direnv/wiki/Python#venv-stdlib-module][direnv-wiki-python-venv].
> 

[direnv]: https://github.com/direnv/direnv/

[direnv-wiki-python]: https://github.com/direnv/direnv/wiki/Python

[direnv-wiki-python-venv]: https://github.com/direnv/direnv/wiki/Python#venv-stdlib-module

## Installation from PyPi

> Coming soon!

## Installation from source

### Simple install

Once inside a dedicated virtual environment, we can install PVIS with a single command using [pip][pip], Python's standard package installer:

``` bash
pip install git+https://code.europa.eu/pvgis/pvgis.git
```

### Install a tagged version

> Coming soon!

### Install using `uv`

First install `uv` into your virtual environment:

```bash
pip install uv 
```

And run:

```
uv pip install git+https://code.europa.eu/pvgis/pvgis.git
```

## Conda

In order to install the software using conda (instructions for installing conda can be found [here](https://docs.conda.io/projects/conda/en/latest/user-guide/install/index.html#)):

1. First clone the software to get the latest changes:

    ``` bash
    $ git clone https://code.europa.eu/pvgis/pvgis.git
    ```

2. Then, navigate into the source code directory:

    ``` bash
    $ cd pvgis
    ```

3. Create the `conda` environment by running the following command. This will create an new `conda` environment named `pvgis` and install the PVGIS software along with its dependencies using the `environment.yml` file that is distributed with the software:

    ``` bash
    $ conda env create
    ```

4. Finally, activate the `conda` environment:

    ``` bash
    $ conda activate pvgis
    ```

## For Developers

Curious to explore the latest (non-released development) version?
Want to modify some function or add a new one and contribute to PVGIS?
You can install PVGIS in an [editable mode][editable-installs].

### Using `pip`

1. Clone the source code repository

    ``` bash
    $ git clone https://code.europa.eu/pvgis/pvgis.git
    ```

2. Step in the source code directory

    ``` bash
    $ cd pvgis
    ```

3. Install in editable mode

    ``` bash
    $ pip install -e ."[all]"
    ```

> PVGIS is under development so for the time being you may want to install
> either _all_ dependencies or the _dev_ ones.  For the latter option, you can do
>
> ``` bash
> pip install ."[dev]"
> ```
>
> This will install _all_ of : the core API and the CLI.
> The installation will include <a href="https://rich.readthedocs.io/" class="external-link" target="_blank">Rich</a>.
> Rich is a library to *display* visually pleasing information on the terminal. It is deeply integrated into **PVGIS**.

### Using `uv`

1. Clone the source code repository

    ``` bash
    $ git clone https://code.europa.eu/pvgis/pvgis.git
    ```

2. Step in the source code directory

    ``` bash
    $ cd pvgis
    ```

3. Install in editable mode

    ``` bash
    $ uv pip install -e ."[all]"
    ```

## Verify

We can verify the installation was successful by running any command (i.e. `pvgis`) or asking for the version of the installed package:

``` bash
pvgis --version
```

## After the installation

- Interact with PVGIS through the [command line interface (CLI)](cli/index.md)
- Use the [API](api/index.md) in your scripts

### Quick Examples

Photovoltaic power and energy use a flat leaf under `series` / `summary` groups:

| Leaf | Power | Energy |
|------|--------|--------|
| One surface | `power series surface` | `energy summary surface` |
| One surface + battery | `power series surface-with-battery` or `battery` | `energy summary surface-with-battery` or `battery` |
| Multiple surfaces | `power series multiple-surfaces` | `energy summary multiple-surfaces` |
| Multiple surfaces + battery | `power series multiple-surfaces-with-battery` | `energy summary multiple-surfaces-with-battery` |

HTTP has no `/surface` segment: CLI `surface-with-battery` or `battery`
maps to `/power/series/battery` and `/energy/summary/battery`.

### Solar Position

Get the solar position series for a day over ESTI:

```bash
 pvgis position series 8.628 45.812 180 35 \
 --start-time "2014-01-01 00:00:00" --end-time "2014-01-01 23:00:00" \
 --horizon-profile data/sample_horizon_profile_reference_north_over_esti.nc \
 --event all \
 -aou degrees
```

![Analysis of Solar Position](docs/images/pvgis6_solar_position.gif)

And with plot the horizon over the location and the sun position

```bash
 pvgis position series 8.628 45.812 180 35 \
 --start-time "2014-01-01 00:00:00" --end-time "2014-01-01 23:00:00" \
 --horizon-profile data/sample_horizon_profile_reference_north_over_esti.nc \
 --event all \
 -aou degrees \
 --horizon-uniplot
```
![Analysis of Solar Position with horizon](docs/images/pvgis6_solar_position_horizon.gif)

### Power series & solar irradiance (global, direct, diffuse)

Get the photovoltaic power and irradiance series over ESTI for a day:

```bash
pvgis power series surface 8.628 45.812 214 180 0 --start-time '2014-01-01 00:00:00' --end-time '2014-01-01 23:00:00' \
--global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
--direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
--temperature-series data/sample_era5landplus_t2m_over_esti.nc \
--wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
-aou degrees \
-vvvvvvvv
```

![Analysis of Solar Irradiance Components](docs/images/pvgis6_power_series.gif)

### Energy summary

To perform photovoltaic energy analysis over ESTI from 2014–2024:

```bash
pvgis energy summary surface 8.628 45.812 214 180 0 --start-time '2014-01-01' --end-time '2024-12-31' \
--global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
--direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
--temperature-series data/sample_era5landplus_t2m_over_esti.nc \
--wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
-aou degrees 
```

![Energy summary](docs/images/pvgis6_energy_summary.gif)

and with the `--uniplot` option

```bash
pvgis energy summary surface 8.628 45.812 214 180 0 --start-time '2014-01-01' --end-time '2024-12-31' \
--global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
--direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
--temperature-series data/sample_era5landplus_t2m_over_esti.nc \
--wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
-aou degrees \
--uniplot
```

![Energy summary with uniplot](docs/images/pvgis6_energy_summary_uniplot.gif)

You can also get the a 🫆 fingerprint using the `--fingerprint` option and ▒ QR-Code shareable results using the `--qr-code` option:

```bash
pvgis energy summary surface 8.628 45.812 214 180 0 --start-time '2014-01-01' --end-time '2024-12-31' \
--global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
--direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
--temperature-series data/sample_era5landplus_t2m_over_esti.nc \
--wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
-aou degrees \
--fingerprint
```
![Energy summary with fingerprint](docs/images/pvgis6_energy_summary_fingerprint.gif)

```bash
pvgis energy summary surface 8.628 45.812 214 180 0 --start-time '2014-01-01' --end-time '2024-12-31' \
--global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
--direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
--temperature-series data/sample_era5landplus_t2m_over_esti.nc \
--wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
-aou degrees \
--qr-code Image
```

<img src="docs/images/pvgis6_example_of_energy_summary_qr_code.png" alt="QR-Code" width="200"/>

### Tracking

Two-axis tracker over ESTI for a summer day (`--uniplot` draws the tracked facing polar):

```bash
pvgis power series surface 8.628 45.812 214 \
  --start-time '2014-06-21' --end-time '2014-06-22' \
  --mounting Tracking --tracking-type Two-Axis \
  --global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
  --direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
  --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
  --wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
  -aou degrees \
  --uniplot
```

See also the tracking-types explainer animation in the [tracking docs](docs/cli/surface/tracking.md).

### Energy summary battery

Annual battery summary tables for a 1 kWp system with a 1000 Wh battery and 1000 Wh/day load (`--uniplot` adds the state-of-charge plot):

```bash
pvgis energy summary battery 8.625 45.825 204 180 35 \
  --start-time '2014-01-01' --end-time '2014-12-31 23:00:00' \
  --photovoltaic-model PVGIS \
  --global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
  --direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
  --spectral-factor-series data/sample_spectral_effect_cSi_over_esti.nc \
  --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
  --wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
  --peak-power 1 \
  --battery-size 1000 \
  --consumption 1000 \
  --uniplot
```

![Energy summary battery](docs/images/pvgis6_energy_summary_battery.gif)

### Power series multiple-surfaces

Sum two opposing roofs (equal peak power) for one summer day:

```bash
pvgis power series multiple-surfaces 8.628 45.812 214 \
  --start-time '2014-06-21' --end-time '2014-06-22' \
  --surface-orientation '0, 180' \
  --surface-tilt '35, 35' \
  --peak-power '1, 1' \
  --global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
  --direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
  --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
  --wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
  -aou degrees
```

### Energy summary multiple-surfaces-with-battery

Same dual-roof array with a battery and daily load (CLI hyphen = HTTP
`/energy/summary/multiple-surfaces/battery`):

```bash
pvgis energy summary multiple-surfaces-with-battery 8.625 45.825 204 \
  --start-time '2014-01-01' --end-time '2014-12-31 23:00:00' \
  --photovoltaic-model Simplified \
  --global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
  --direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
  --surface-orientation '0, 180' \
  --surface-tilt '35, 35' \
  --peak-power '0.5, 0.5' \
  --battery-size 1000 \
  --consumption 1000
```


## Uninstall

You can uninstall `pvgis` with `pip`:

`pip uninstall pvgis`

If you are using `uv`, run:

`uv pip uninstall pvgis`

This removes the `pvgis` package from your current environment.



## Contact & Support

> **⚠️ Important! Security vulnerabilities in the web service.**
> For security concerns or breaches, please contact us directly through the mailbox. Please be as explicit as possible, describing all steps and providing example code to reproduce the issue.

- Questions and comments can be sent to our mailbox: [JRC-PVGIS@ec.europa.eu](JRC-PVGIS@ec.europa.eu).
- Start a discussion or report a bug at [Issues](https://code.europa.eu/pvgis/pvgis/-/work_items) — see [CONTRIBUTING.md](CONTRIBUTING.md) for templates and workflow.
- [Email a new issue to this project](incoming+pvgis-pvgis-1570-glimt-46o46s66pp6mjzvmx8bep2oo9-issue@code.europa.eu).
- __Postal Address__:

    > European Commission, Joint Research Centre
    > Energy Efficiency and Renewables Unit
    > via E. Fermi 2749, TP 450
    > I-21027 Ispra (VA)
    > Italy

## 📜 License

PVGIS is released under the **European Union Public Licence (EUPL) v1.2**.
This ensures the software remains open and freely available
while protecting both contributors and users.

See:

- [LICENSE](LICENSE) for full details
- [NOTICE](NOTICE) for third-party software notices
- [third_party](third_party/) for per-dependency license files, manifest, and SPDX SBOM

> 🤝 Please  **Respect Authorship**,
> **Read the Licence Terms**
> and **Contribute Back**
> whenever you reuse or extend the source code.

## 🙏 Acknowledgments

The development of the Photovoltaic Geographic Information System (PVGIS) owes much to the collaboration and generosity of several key individuals. Beside the support from the PVGIS Team itself and staff of the Renewable Energies Unit, expert insights on a voluntary basis enhanced significantly the project's scope and impact. For an analyitc list please visit [ACKNOWLEDGEMENTS](ACKNOWLEDGEMENTS)

The core development team,

- Nikos Alexandris - Lead _(former staff)_
- Alexandros Falangas
- Olympia Gounari
- Alba Santos _(former trainee)_

## References

[1] Jenco, M. (1992). Distribution of direct solar radiation on georelief and its modelling by means of complex digital model of terrain (in Slovak). *Geograficky casopis*, 44, 342-355.

[2] Hofierka, J., Suri, M. (2002). The solar radiation model for Open source GIS: implementation and applications. International GRASS users conference in Trento, Italy, September 2002.

[3] Muneer, T. (1990). Solar radiation model for Europe. *Building services engineering research and technology*, 11(4), 153-163.

[4] Martín, N. and Ruiz, J.M. (2005), Annual angular reflection losses in PV modules. *Prog. Photovolt: Res. Appl.*, 13: 75-84. https://doi.org/10.1002/pip.585

[5] Huld, T., Friesen, G., Skoczek, A., Kenny, R., Sample, T., Field, M., and Dunlop, E. (2011), A power-rating model for crystalline silicon PV modules. *Solar Energy Materials and Solar Cells*, 95: 3359-3369. https://doi.org/10.1016/j.solmat.2011.07.026

[6] Faiman, D. (2008), Assessing the outdoor operating temperature of photovoltaic modules. *Prog. Photovolt: Res. Appl.*, 16: 307-315. https://doi.org/10.1002/pip.813


> **Made by the European Commission for the global solar community**.

_Consider checking the “Think Before Printing” guide before printing this README_ [^5]

<!--Shortcuts and References-->

[^1]: [The official new web API service landing page](https://photovoltaic-geographic-information-system.ec.europa.eu/api/)

[^2]: [Photovoltaic Geographical Information System version 5.3][PVGIS 5.3] is currently powered by an internal software implementation in C/C++.

[^3]: See also the [landing page of the PVGIS Web Application 5.3][PVGIS 5.3 landing page].

[^4]: Based on _PVGIS Web API 5.x_ internal logging analysis.

[^5]: Printing ? [:thinking: https://thinkbeforeprinting.org/](https://thinkbeforeprinting.org/)

[^6]: Refers to the open SaaS offered to users

[^7]: The language options listed above refer to the PVGIS web application UI at https://photovoltaic-geographic-information-system.ec.europa.eu/.

<!--Links-->
[JRC]: https://joint-research-centre.ec.europa.eu/index_en
[NOAA_SOLAR_POSITION]: https://gml.noaa.gov/grad/solcalc/calcdetails.html
[pip]: https://pip.pypa.io
[editable-installs]: https://pip.pypa.io/en/latest/topics/local-project-installs/#editable-installs
[PVGIS 5.3]: https://re.jrc.ec.europa.eu/pvg_tools/en/
[PVGIS 5.3 landing page]: https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis_en