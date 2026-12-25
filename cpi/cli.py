"""Command-line interface."""

from datetime import date, datetime

import click
from dateutil.parser import parse as dateparse

import cpi


@click.command(help="Returns a dollar value adjusted for inflation.")
@click.argument(
    "value",
    nargs=1,
    required=True,
)
@click.argument(
    "year_or_month",
    nargs=1,
    required=True,
)
@click.option(
    "--to", nargs=1, default=None, help="The year or month to adjust the value to."
)
@click.option(
    "--series_id",
    type=click.STRING,
    nargs=1,
    default=cpi.DEFAULT_SERIES_ID,
    help="The CPI data series used for the conversion. The default is the CPI-U.",
)
def inflate(
    value: str,
    year_or_month: str,
    to: str | None = None,
    series_id: str = cpi.DEFAULT_SERIES_ID,
) -> None:
    """Print a dollar value adjusted for inflation.

    Args:
        value: The dollar amount to adjust.
        year_or_month: The year, or a parseable month, the amount is from.
        to: The year or month to adjust to. Defaults to the latest available.
        series_id: The CPI data series used for the conversion.

    Raises:
        ClickException: If a value or date cannot be understood.
    """
    # Sanitize the value
    try:
        dollars = float(value)
    except ValueError:
        raise click.ClickException(
            "Dollar value must be an integer or float."
        ) from None

    # Sanitize the `from` date.
    try:
        source = _parse_date(year_or_month)
    except ValueError:
        raise click.ClickException(
            "Source date must be a year as an integer or a month as a parseable date string."
        ) from None

    # Sanitize the `to` date.
    target = None
    if to:
        try:
            target = _parse_date(to)
        except ValueError:
            raise click.ClickException(
                "Source date must be a year as an integer or a month as a parseable date string."
            ) from None

    # Run the command
    result = cpi.inflate(dollars, source, to=target, series_id=series_id)

    # Print out the result to the terminal
    click.echo(result)


def _parse_date(value: str) -> int | date:
    """Parse a date submitted to the CLI.

    Args:
        value: A year as an integer string, or a parseable month.

    Returns:
        An integer if it is a year, or a date object if it is a month.
    """
    try:
        return int(value)
    except ValueError:
        parsed: datetime = dateparse(value)
        return parsed.date()
