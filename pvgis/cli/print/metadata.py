from rich.console import Console
from rich.panel import Panel
from rich.pretty import Pretty
from typer import Context


def print_command_metadata(context: Context, to_file: bool = False):
    """Print and optionally save command metadata in a formatted display.

    This function extracts command parameters from a Typer context and displays
    them in a formatted Rich panel. It can also optionally save the metadata
    to a JSON file for later reference or debugging purposes.

    Parameters
    ----------
    context : Context
        Typer context object containing command information and parameters
    to_file : bool, optional
        Whether to save the command parameters to a JSON file, by default False

    Notes
    -----
    - Displays command path and all parameters in a formatted Rich panel
    - Uses Pretty formatting for better readability of complex data structures
    - If to_file is True, saves parameters to 'command_parameters.json'
    - Uses CustomEncoder for proper serialization of custom objects
    - Panel has a dim border style and reverse subtitle for visual appeal
    """
    command_parameters = {}
    command_parameters["command"] = context.command_path
    command_parameters = command_parameters | context.params
    command_parameters_panel = Panel.fit(
        Pretty(command_parameters, no_wrap=True),
        subtitle="[reverse]Command Metadata[/reverse]",
        subtitle_align="right",
        border_style="dim",
        style="dim",
    )
    Console().print(command_parameters_panel)

    # NOTE Write to file ?
    if to_file:
        import json
        from pvgis.validation.serialisation import CustomEncoder

        with open("command_parameters.json", "w") as json_file:
            json.dump(command_parameters, json_file, cls=CustomEncoder, indent=4)
