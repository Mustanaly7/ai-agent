from pydantic import BaseModel, Field

from agent.tools.tool import Tool

# Each kind of unit has a base unit, and every unit says how many base units
# it is worth. To convert, we go value -> base -> target. Temperature is the
# exception, because its scales have different zero points, so it has its own code.
UNITS: dict[str, dict[str, float]] = {
    "length": {  # base: metre
        "mm": 0.001,
        "cm": 0.01,
        "m": 1,
        "km": 1000,
        "in": 0.0254,
        "ft": 0.3048,
        "yd": 0.9144,
        "mi": 1609.344,
        "nmi": 1852,
    },
    "mass": {  # base: kilogram
        "mg": 1e-6,
        "g": 0.001,
        "kg": 1,
        "t": 1000,
        "oz": 0.028349523125,
        "lb": 0.45359237,
        "st": 6.35029318,
    },
    "volume": {  # base: litre
        "ml": 0.001,
        "l": 1,
        "m3": 1000,
        "tsp": 0.00492892159375,
        "tbsp": 0.01478676478125,
        "cup": 0.2365882365,
        "floz": 0.0295735295625,
        "pt": 0.473176473,
        "qt": 0.946352946,
        "gal": 3.785411784,
    },
    "area": {  # base: square metre
        "mm2": 1e-6,
        "cm2": 1e-4,
        "m2": 1,
        "km2": 1e6,
        "ha": 1e4,
        "acre": 4046.8564224,
        "ft2": 0.09290304,
        "in2": 0.00064516,
        "mi2": 2589988.110336,
    },
    "speed": {  # base: metre per second
        "m/s": 1,
        "km/h": 1 / 3.6,
        "mph": 0.44704,
        "knot": 1852 / 3600,
        "ft/s": 0.3048,
    },
    "time": {  # base: second
        "ms": 0.001,
        "s": 1,
        "min": 60,
        "h": 3600,
        "day": 86400,
        "week": 604800,
        "year": 31557600,  # a Julian year, 365.25 days
    },
    "data": {  # base: byte
        "bit": 0.125,
        "b": 1,
        "kb": 1e3,
        "mb": 1e6,
        "gb": 1e9,
        "tb": 1e12,
        "kib": 2**10,
        "mib": 2**20,
        "gib": 2**30,
        "tib": 2**40,
    },
}

TEMPERATURES = ["c", "f", "k"]

# Other ways people write the same unit, so the model doesn't have to guess our spelling.
ALIASES = {
    "meter": "m", "meters": "m", "metre": "m", "metres": "m",
    "kilometer": "km", "kilometers": "km", "kilometre": "km", "kilometres": "km",
    "centimeter": "cm", "centimeters": "cm", "millimeter": "mm", "millimeters": "mm",
    "inch": "in", "inches": "in", "foot": "ft", "feet": "ft",
    "yard": "yd", "yards": "yd", "mile": "mi", "miles": "mi",
    "gram": "g", "grams": "g", "kilogram": "kg", "kilograms": "kg", "kgs": "kg",
    "tonne": "t", "tonnes": "t", "ounce": "oz", "ounces": "oz",
    "pound": "lb", "pounds": "lb", "lbs": "lb", "stone": "st",
    "liter": "l", "liters": "l", "litre": "l", "litres": "l",
    "milliliter": "ml", "milliliters": "ml", "gallon": "gal", "gallons": "gal",
    "cups": "cup", "pint": "pt", "pints": "pt", "quart": "qt", "quarts": "qt",
    "kph": "km/h", "kmh": "km/h", "knots": "knot", "kn": "knot",
    "second": "s", "seconds": "s", "sec": "s", "minute": "min", "minutes": "min",
    "hour": "h", "hours": "h", "hr": "h", "days": "day", "weeks": "week",
    "years": "year", "yr": "year",
    "byte": "b", "bytes": "b", "bits": "bit",
    "hectare": "ha", "hectares": "ha", "acres": "acre",
    "celsius": "c", "°c": "c", "fahrenheit": "f", "°f": "f", "kelvin": "k",
}


class UnitConverterArgs(BaseModel):
    value: float = Field(description="The amount to convert.")
    from_unit: str = Field(min_length=1, description="The unit to convert from, like 'km' or 'lb'.")
    to_unit: str = Field(min_length=1, description="The unit to convert to, like 'mi' or 'kg'.")


def normalize(unit: str) -> str:
    unit = unit.strip().lower()
    return ALIASES.get(unit, unit)


def kind_of(unit: str) -> str | None:
    if unit in TEMPERATURES:
        return "temperature"
    return next((kind for kind, units in UNITS.items() if unit in units), None)


def convert_temperature(value: float, from_unit: str, to_unit: str) -> float:
    celsius = {"c": value, "f": (value - 32) * 5 / 9, "k": value - 273.15}[from_unit]
    return {"c": celsius, "f": celsius * 9 / 5 + 32, "k": celsius + 273.15}[to_unit]


def all_units() -> str:
    groups = [f"{kind}: {', '.join(units)}" for kind, units in UNITS.items()]
    return "; ".join(groups + ["temperature: c, f, k"])


def convert_units(args: UnitConverterArgs) -> str:
    source, target = normalize(args.from_unit), normalize(args.to_unit)
    source_kind, target_kind = kind_of(source), kind_of(target)

    for given, kind in [(args.from_unit, source_kind), (args.to_unit, target_kind)]:
        if kind is None:
            return f"Unknown unit {given!r}. Known units: {all_units()}."
    if source_kind != target_kind:
        return f"Can't convert {source_kind} ({args.from_unit}) to {target_kind} ({args.to_unit})."

    if source_kind == "temperature":
        result = convert_temperature(args.value, source, target)
    else:
        units = UNITS[source_kind]
        result = args.value * units[source] / units[target]

    return f"{args.value:g} {args.from_unit} = {result:.6g} {args.to_unit}"


unit_converter_tool = Tool(
    name="convert_units",
    description="Convert a value between units of length, mass, volume, area, "
    "speed, time, data size or temperature. Units: " + all_units(),
    args=UnitConverterArgs,
    execute=convert_units,
)
