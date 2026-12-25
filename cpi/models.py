"""Python objects for modeling Consumer Price Index (CPI) data structures."""

from __future__ import annotations

import logging
import sqlite3
from datetime import date as Date
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar

from pandas import DataFrame, json_normalize

from .defaults import DEFAULTS_SERIES_ATTRS

# CPI tools
from .errors import CPIObjectDoesNotExist

if TYPE_CHECKING:
    from collections.abc import Sequence

logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())


def query(sql: str, params: Sequence[Any] | None = None) -> list[dict[str, Any]]:
    """Query the cpi.db database and return the result.

    Args:
        sql (str): The SQL query to execute.
        params (list | tuple): The parameters to pass to the query.

    Returns:
        list[dict]: A list of dictionaries representing the result of the query.

    Examples:
        >>> query("SELECT * FROM 'areas';")
        [{'id': '0000', 'code': 'US', 'name': 'United States'}, ...]
    """
    # Connect
    this_dir = Path(__file__).parent.absolute()
    conn = sqlite3.connect(this_dir / "cpi.db")
    cursor = conn.cursor()

    # Query the sql
    if not params:
        query = cursor.execute(sql)
    else:
        query = cursor.execute(sql, params)
    columns = [d[0] for d in query.description]
    result_list = [dict(zip(columns, r, strict=True)) for r in query.fetchall()]

    # Close
    conn.close()

    # Return the result
    return result_list


def queryone(sql: str, params: Sequence[Any] | None = None) -> dict[str, Any]:
    """Query the cpi.db database and return a single result.

    Args:
        sql (str): The SQL query to execute.
        params (list | tuple): The parameters to pass to the query.

    Returns:
        dict: A dictionary representing the result of the query.

    Raises:
        CPIObjectDoesNotExist: If the object does not exist.
        ValueError: If more than one object exists.

    Examples:
        >>> queryone("SELECT * FROM 'areas' WHERE id=?", ("0000",))
        {'id': '0000', 'code': 'US', 'name': 'United States'}
    """
    dict_list = query(sql, params)
    if len(dict_list) == 0:
        raise CPIObjectDoesNotExist("Object does not exist")
    if len(dict_list) > 1:
        raise ValueError("More than one object exists")
    return dict_list[0]


class BaseObject:
    """An abstract base class for all the models."""

    table_name: str | None = None  #: The name of the table in the database.
    name: str  #: The name of the object, set by each subclass.

    def __repr__(self) -> str:
        """Return a developer-friendly representation of the object.

        Returns:
            The class name followed by the string form of the object.
        """
        return f"<{self.__class__.__name__}: {self.__str__()}>"

    def __eq__(self, other: object) -> bool:
        """Compare two objects by their identifiers.

        Args:
            other: The object to compare against.

        Returns:
            True if both objects have the same, non-null identifier.
        """
        return bool(
            getattr(other, "id", None) is not None
            and getattr(self, "id", None) == getattr(other, "id", None)
        )

    def __str__(self) -> str:
        """Return the name of the object.

        Returns:
            The object's name.
        """
        return str(self.name)

    @classmethod
    def get_by_id(cls, value: str) -> Any:
        """Return the object with the provided identifier code.

        Args:
            value: The identifier code to look up.

        Returns:
            An instance of the calling class.
        """
        d = queryone(f"SELECT * from '{cls.table_name}' WHERE id=?", (value,))
        return cls(**d)

    @classmethod
    def get_by_name(cls, value: str) -> Any:
        """Return the object with the provided name.

        Args:
            value: The name to look up.

        Returns:
            An instance of the calling class.
        """
        d = queryone(f"SELECT * from '{cls.table_name}' WHERE name=?", (value,))
        return cls(**d)

    @classmethod
    def all(cls) -> list[Any]:
        """Return a list of all objects in the table.

        Returns:
            One instance of the calling class for each row in the table.
        """
        dict_list = query(f"SELECT * FROM '{cls.table_name}'")
        return [cls(**d) for d in dict_list]


class Area(BaseObject):
    """A geographical area where prices are gathered monthly."""

    table_name = "areas"

    def __init__(self, id: str, code: str, name: str) -> None:
        """Create an area.

        Args:
            id: The identifier of the area.
            code: The BLS code for the area.
            name: The name of the area.
        """
        self.id = id
        self.code = code
        self.name = name

    def __dict__(self) -> dict[str, Any]:
        """Return the area as a dictionary.

        Returns:
            The id, code and name of the area.
        """
        return {"id": self.id, "code": self.code, "name": self.name}


class Item(BaseObject):
    """A type of consumer good or goods that has its price tracked."""

    table_name = "items"

    def __init__(self, id: str, code: str, name: str) -> None:
        """Create an item.

        Args:
            id: The identifier of the item.
            code: The BLS code for the item.
            name: The name of the item.
        """
        self.id = id
        self.code = code
        self.name = name

    def __dict__(self) -> dict[str, Any]:
        """Return the item as a dictionary.

        Returns:
            The id, code and name of the item.
        """
        return {"id": self.id, "code": self.code, "name": self.name}


class Period(BaseObject):
    """A time period tracked by the CPI."""

    table_name = "periods"

    def __init__(self, id: str, code: str, abbreviation: str, name: str) -> None:
        """Create a period.

        Args:
            id: The identifier of the period, such as "M01".
            code: The BLS code for the period.
            abbreviation: The short name of the period.
            name: The full name of the period.
        """
        self.id = id
        self.code = code
        self.abbreviation = abbreviation
        self.name = name

    def __dict__(self) -> dict[str, Any]:
        """Return the period as a dictionary.

        Returns:
            The id, code, abbreviation, name, month and type of the period.
        """
        return {
            "id": self.id,
            "code": self.code,
            "abbreviation": self.abbreviation,
            "name": self.name,
            "month": self.month,
            "type": self.type,
        }

    @property
    def month(self) -> int:
        """Return the month integer for the period.

        Returns:
            The month number from 1 to 12. Annual and first-half periods are 1.
        """
        if self.id in ["M13", "S01", "S03"]:
            return 1
        if self.id == "S02":
            return 7
        return int(self.id.replace("M", ""))

    @property
    def type(self) -> str:
        """Return a string classifying the period.

        Returns:
            One of "annual", "semiannual" or "monthly".
        """
        if self.id in ["M13", "S03"]:
            return "annual"
        if self.id in ["S01", "S02"]:
            return "semiannual"
        return "monthly"


class Periodicity(BaseObject):
    """A time interval tracked by the CPI."""

    table_name = "periodicities"

    def __init__(self, id: str, code: str, name: str) -> None:
        """Create a periodicity.

        Args:
            id: Ignored. The code is used as the identifier.
            code: The BLS code for the periodicity.
            name: The name of the periodicity.
        """
        self.id = code
        self.code = code
        self.name = name

    def __dict__(self) -> dict[str, Any]:
        """Return the periodicity as a dictionary.

        Returns:
            The id, code and name of the periodicity.
        """
        return {"id": self.id, "code": self.code, "name": self.name}


class Index(BaseObject):
    """A Consumer Price Index value generated by the Bureau of Labor Statistics."""

    table_name = "indexes"

    def __init__(self, series_id: str, year: int, period: Period, value: float) -> None:
        """Create an index.

        Args:
            series_id: The identifier of the series the index belongs to.
            year: The year of the observation.
            period: The period of the observation.
            value: The index value.
        """
        self.series_id = series_id
        self.year = year
        self.period = period
        self.value = value

    def __str__(self) -> str:
        """Describe the index.

        Returns:
            The date, period and value of the index.
        """
        return f"{self.date} ({self.period}): {self.value}"

    def __eq__(self, other: object) -> bool:
        """Compare two indexes by value, series, year and period.

        Args:
            other: The object to compare against.

        Returns:
            True if every field matches, or NotImplemented for other types.
        """
        if not isinstance(other, Index):
            return NotImplemented
        return (
            self.value == other.value
            and self.series_id == other.series_id
            and self.year == other.year
            and self.period == other.period
        )

    def __dict__(self) -> dict[str, Any]:
        """Return the index as a dictionary.

        Returns:
            The series id, year, date, period and value of the index.
        """
        return {
            "series_id": self.series_id,
            "year": self.year,
            "date": str(self.date),
            "period": self.period.__dict__(),
            "value": self.value,
        }

    @property
    def date(self) -> Date:
        """Return a Python date object based on the year and period.

        Returns:
            The first day of the month the index describes.
        """
        return Date(self.year, self.period.month, 1)


class Series(BaseObject):
    """A set of CPI data observed over an extended period of time.

    The data are observed over consistent time intervals ranging from
    a specific consumer item in a specific geographical area whose price is gathered monthly to a category
    of worker in a specific industry whose employment rate is being recorded monthly, etc.

    Yes, that's the official government definition. I'm not kidding.
    """

    def __init__(
        self,
        id: str,
        title: str,
        survey: str,
        seasonally_adjusted: str,
        periodicity: Periodicity,
        area: Area,
        items: Item,
        indexes: list[Index],
    ) -> None:
        """Create a series.

        Args:
            id: The identifier of the series.
            title: The title of the series.
            survey: The name of the survey.
            seasonally_adjusted: Whether the series is seasonally adjusted.
            periodicity: The periodicity of the series.
            area: The area the series covers.
            items: The items the series prices.
            indexes: The index values in the series.
        """
        self.id = id
        self.title = title
        self.survey = survey
        self.seasonally_adjusted = seasonally_adjusted
        self.periodicity = periodicity
        self.area = area
        self.items = items
        self.indexes = indexes

    def __str__(self) -> str:
        """Describe the series.

        Returns:
            The id and title of the series.
        """
        return f"{self.id}: {self.title}"

    def __dict__(self) -> dict[str, Any]:
        """Return the series as a dictionary.

        Returns:
            The series fields, without its indexes.
        """
        return {
            "id": self.id,
            "title": self.title,
            "survey": self.survey,
            "seasonally_adjusted": self.seasonally_adjusted,
            "periodicity": self.periodicity.__dict__(),
            "area": self.area.__dict__(),
            "items": self.items.__dict__(),
        }

    def to_dataframe(self) -> DataFrame:
        """Return this series and all its indexes as a pandas DataFrame.

        Returns:
            One row for each index in the series.
        """
        dict_list = [obj.__dict__() for obj in self.indexes]
        return json_normalize(dict_list, sep="_")

    @property
    def latest_month(self) -> Date:
        """Return the most recent month in the series.

        Returns:
            The date of the latest monthly index.
        """
        return max(i.date for i in self.indexes if i.period.type == "monthly")

    @property
    def latest_year(self) -> int:
        """Return the most recent year in the series.

        Returns:
            The latest year with an annual index.
        """
        return max(i.year for i in self.indexes if i.period.type == "annual")

    def get_index_by_date(self, date: Date, period_type: str = "annual") -> Index:
        """Return the index for a date.

        Args:
            date: The first day of the month, or of the year, to find.
            period_type: The kind of period to search, "annual" or "monthly".

        Returns:
            The matching index.

        Raises:
            CPIObjectDoesNotExist: If no index matches.
        """
        period_list = [i for i in self.indexes if i.period.type == period_type]
        try:
            return next(i for i in period_list if i.date == date)
        except StopIteration:
            raise CPIObjectDoesNotExist(
                f"Index of {period_type} type for {date} does not exist"
            ) from None

    @classmethod
    def get_by_id(cls, value: str) -> Series:
        """Return the series with the provided identifier code.

        Args:
            value: The series identifier, such as "CUUR0000SA0".

        Returns:
            The series with all of its indexes loaded.
        """
        # If it's not there, try querying the database
        d = queryone("SELECT * FROM 'series' WHERE id=?", (value,))

        # Get the other bits
        seasonalities = {1: True, 0: False}
        d["seasonally_adjusted"] = seasonalities[d["seasonally_adjusted"]]
        d["periodicity"] = Periodicity.get_by_id(d["periodicity"])
        d["area"] = Area.get_by_id(d["area"])
        d["items"] = Item.get_by_id(d["items"])

        # Get the indexes
        dict_list = query("SELECT * FROM 'indexes' WHERE series=?", (value,))

        # Cache the periods to reduce queries
        period_cache = {p.id: p for p in Period.all()}

        # Load the indexes one by one
        d["indexes"] = []
        for i in dict_list:
            obj = Index(
                series_id=d["id"],
                year=int(i["year"]),
                period=period_cache[i["period"]],
                value=float(i["value"]),
            )
            d["indexes"].append(obj)

        # Convert it into a Series object
        return cls(**d)


class SeriesList(list[Series]):
    """A custom list of indexes in a series."""

    SEASONALITIES: ClassVar[dict[bool, str]] = {True: "S", False: "U"}
    SURVEYS: ClassVar[dict[str, str]] = {
        "All urban consumers": "CU",
        "Urban wage earners and clerical workers": "CW",
    }

    # Set a cache
    _dict: ClassVar[dict[str, Series]] = {}

    def to_dataframe(self) -> DataFrame:
        """Return the list as a pandas DataFrame.

        Returns:
            One row for each series in the list.
        """
        dict_list = [obj.__dict__() for obj in self]
        return json_normalize(dict_list, sep="_")

    def append(self, obj: Series) -> None:
        """Add a series, and index it for lookups by identifier.

        Args:
            obj: The series to add.
        """
        # Add to dictionary lookup
        self._dict[obj.id] = obj

        # Append to list
        super().append(obj)

    def get_by_id(self, value: str) -> Series:
        """Return the CPI series object with the provided identifier code.

        Args:
            value: The series identifier.

        Returns:
            The series, from the cache if it was loaded before.
        """
        logger.debug("Retrieving series with id %s", value)

        # First try the cache
        if value in self._dict:
            return self._dict[value]

        # Get it
        obj = Series.get_by_id(value)

        # Cache it
        self._dict[value] = obj

        # Return it
        return obj

    def all(self) -> list[Series]:
        """Get all of the series from our database.

        Returns:
            Every series in the database.
        """
        # Query all of the series ids from the database
        series_list = query("SELECT id FROM 'series';")

        # Get all of them, to ensure they're all loaded in the cache
        return [self.get_by_id(d["id"]) for d in series_list]

    def get(
        self,
        survey: str = DEFAULTS_SERIES_ATTRS["survey"],
        seasonally_adjusted: bool = DEFAULTS_SERIES_ATTRS["seasonally_adjusted"],
        periodicity: str = DEFAULTS_SERIES_ATTRS["periodicity"],
        area: str = DEFAULTS_SERIES_ATTRS["area"],
        items: str = DEFAULTS_SERIES_ATTRS["items"],
    ) -> Series:
        """Return a single CPI Series object based on the input.

        The default series is returned if no configuration is made to the keyword arguments.

        Args:
            survey: The name of the survey.
            seasonally_adjusted: Whether to use the seasonally adjusted series.
            periodicity: The name of the periodicity.
            area: The name of the area.
            items: The name of the items.

        Returns:
            The matching series.

        Raises:
            CPIObjectDoesNotExist: If the survey or seasonality is unknown.
        """
        # Get all the codes for these humanized input.
        try:
            survey_code = self.SURVEYS[survey]
        except KeyError:
            raise CPIObjectDoesNotExist(
                f"Survey with the name {survey} does not exist"
            ) from None

        try:
            seasonality_code = self.SEASONALITIES[seasonally_adjusted]
        except KeyError:
            raise CPIObjectDoesNotExist(
                f"Seasonality {seasonally_adjusted} does not exist"
            ) from None

        # Generate the series id
        series_id = f"{survey_code}{seasonality_code}{Periodicity.get_by_name(periodicity).code}{Area.get_by_name(area).code}{Item.get_by_name(items).code}"

        # Pull the series
        return self.get_by_id(series_id)
