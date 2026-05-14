---
icon: material/tools
tags:
  - Install
  - Python
  - Git
  - Python virtual environment
  - venv
  - direnv
  - pip
  - Dependencies
  - uv
---

|Git clone|pvgis|link:https://code.europa.eu/pvgis/pvgis.git|copy:git clone https://code.europa.eu/pvgis/pvgis.git|
|Install via pip|pip install git+|link:https://code.europa.eu/pvgis/pvgis.git|copy:pip install git+https://code.europa.eu/pvgis/pvgis.git|

!!! danger "Under active development"

    **This page is under development and subject to change!**

# Requirements

- An [operating system that supports Python][python-operating-systems]
- A [Python virtual environment][python-virtual-environment]

[python-operating-systems]: https://www.python.org/downloads/operating-systems/
[python-virtual-environment]: https://peps.python.org/pep-0405/


# Environment setup

To begin with,
**create a Python [virtual environment][venv]!**
and activate it :

``` bash
python -m venv .venv
source .venv/bin/activate
```

??? tip "Virtual environment name"
    `.venv` is the name selected for the virtual environment above. Using this name, `git` will automatically ignore files inside this directory, as this specific name is registered in `.gitignore`.

[venv]: https://docs.python.org/3/library/venv.html
[direnv]: https://direnv.net/

??? tip "Disallow to install outside a virtual environment"

    Forgetting to activate a virtual environment will install various packages outside virtual environments at a system-wide level which, over time, will likely lead to errors.

    By setting for example in `.bashrc` or `.zshrc` the environment variable `PIP_REQUIRE_VIRTUALENV` to `true` and re-starting your shell, `pip` will refuse to install anything outside a virtual environment.

    ``` bash
    export PIP_REQUIRE_VIRTUALENV=true
    ```

??? tip "Use `direnv` to work seamlessly with virtual environments"

    Regardless of our favourite programming language
    or tool to manage environments,
    chances are high we'd benefit from using [`direnv`][direnv].
    In the context of a Python package,
    `direnv` supports all such well known tools
    from standard `venv`, `pyenv` and `pipenv`,
    to `anaconda`, `Poetry`, `Hatch`, `Rye`
    and `PDM`.
    Have a look at [direnv's Wiki page for Python][direnv-wiki-python].

    `pvgis` is developed inside a virtual environment
    (re-)created and (re-)activated via `direnv`.
    The following `.envrc` does all of it :
    
    ```
    export VIRTUAL_ENV=".venv"
    layout python-venv python3
    ```

    Find more about `layout python` in [direnv/wiki/Python#venv-stdlib-module][direnv-wiki-python-venv].

    [direnv-wiki-python]: https://github.com/direnv/direnv/wiki/Python

    [direnv-wiki-python-venv]: https://github.com/direnv/direnv/wiki/Python#venv-stdlib-module


# Installation from PyPi

> Coming soon!

# Installation from source

## Simple install

Once inside a dedicated virtual environment, we can install PVIS with a single command using [pip][pip], Python's standard package installer:

[pip]: https://pip.pypa.io

<div class="termy">

    ```console
    $ pip install git+https://code.europa.eu/pvgis/pvgis.git
    ---> 100%
    ..
    Building wheels for collected packages: pvgis
    Building wheel for pvgis (pyproject.toml) ... done
    Created wheel for pvgis: filename=pvgis-6.x.x-py3-none-any.whl 
    Successfully built pvgis
    ..
    ```
</div>

??? tip "Copy the command"
    ```bash
    pip install git+https://code.europa.eu/pvgis/pvgis.git
    ```

## Install a tagged version

> Coming soon!

## Install using [`uv`](https://docs.astral.sh/uv/)

First install `uv` into your virtual environment:

<div class="termy">

    ```console
    $ pip install uv
    ---> 100%
    ..
    Building wheels for collected packages: uv
    Building wheel for uv (pyproject.toml) ... done
    Successfully built uv
    ..
    ```
</div>

And run:

<div class="termy">

    ```console
    $ uv pip install git+https://code.europa.eu/pvgis/pvgis.git
    ---> 100%
    ..
    Building wheels for collected packages: pvgis
    Building wheel for pvgis (pyproject.toml) ... done
    Created wheel for pvgis: filename=pvgis-6.x.x-py3-none-any.whl 
    Successfully built pvgis
    ..
    ```
</div>

## Conda

In order to install the software using [conda](https://anaconda.org/anaconda/conda) (instructions for installing conda can be found [here](https://docs.conda.io/projects/conda/en/latest/user-guide/install/index.html#)):

1. First clone the software to get the latest changes:

    <div class="termy">

    ```console
    $ git clone https://code.europa.eu/pvgis/pvgis.git
    ---> 100%
    ```

    </div>

2. Then, navigate into the source code directory:

    <div class="termy">

    ```console
    $ cd pvgis
    ```

    </div>

3. Create the conda environment by running the following command. This will create an new conda environment named `pvgis` and install the PVGIS software along with its dependencies using the `environment.yml` file that is distributed with the software:

    <div class="termy">

    ```console
    $ conda env create
    ---> 100%
    ```

    </div>

4. Finally, activate the conda environment:

    <div class="termy">

    ```console
    $ conda activate pvgis
    ```

    </div>

## For Developers

Curious to explore the latest (non-released development) version?
Want to modify some function or add a new one and contribute to PVGIS?
You can install PVGIS in an [editable mode][editable-installs].

[editable-installs]: https://pip.pypa.io/en/latest/topics/local-project-installs/#editable-installs

### Using `pip`

1. Clone the source code repository

    <div class="termy">
    
    ```console
    $ git clone https://code.europa.eu/pvgis/pvgis.git
    ---> 100%
    ```
    </div>

2. Step in the source code directory

    <div class="termy">
    
    ```console
    $ cd pvgis
    ```
    
    </div>

3. Install in editable mode

    <div class="termy">
    
    ```console
    $ pip install -e ."[all]"
    ---> 100%
    ```
    
    </div>

### Using `uv`

Similarly to the above [instructions](#using-pip), you can use `uv` to install PVGIS in editable mode.

!!! warning

    PVIS is under development so for the time being you may want to install
    either _all_ dependencies or the _dev_ ones.  For the latter option, you can do
    
    ``` bash
    pip install ."[dev]"
    ```
    
    This will install _all_ of : the core `API` and the `CLI`.

!!! note

    The installation will include <a href="https://rich.readthedocs.io/" class="external-link" target="_blank">Rich</a>.
    Rich is a library to *display* visually pleasing information on the terminal. It is deeply integrated into **PVGIS**.

# Verify

We can verify the installation was successful by running any command (i.e. `pvgis`) or asking for the version of the installed package:

```bash exec="true" result="ansi" source="material-block" width="120"
    pvgis --version
```

# After the installation

- Interact with PVIS through the [command line interface (CLI)](../cli/index.md).
- Use the Python [API](../api/index.md) in your scripts.

# Uninstall

You can uninstall `pvgis` with `pip`:

<div class="termy">

```console
$ pip uninstall pvgis
---> 100%
```

</div>

If you are using `uv`, run:

<div class="termy">

```console
$ uv pip uninstall pvgis
---> 100%
```

</div>

This removes the `pvgis` package from your current environment.