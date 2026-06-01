---
icon: material/tools
---

:octicons-graph-24: Work with time series

<div class="grid cards" markdown>

- :octicons-command-palette-24: **`series`**

    ---

    | Subcommand                                                 | Description                                                                                        |
    |------------------------------------------------------------|----------------------------------------------------------------------------------------------------|
    |:octicons-command-palette-24: [**`select`**](#select-data-over-a-location-and-time)       | 📈  Select time series over a location                               |
    |:octicons-command-palette-24: [**`plot`**](#save-result-into-a-plot)                      | 📈 Plot time series                                                  |
    |:octicons-command-palette-24: [**`uniplot`**](#print-results-into-the-terminal)           | 📈  Plot time series in the terminal                                 |

</div>

# Example of tools

Bellow a quick presentation of the available series analysis tools.

## Select data over a location and time

``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis series select --help
```

## Save result into a plot

``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis series plot --help
```

## Print results into the terminal

``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis series uniplot --help
```
