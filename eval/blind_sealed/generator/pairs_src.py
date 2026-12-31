"""Source definitions for every PR pair (generator input; lives in the SEALED zip)."""

ST = "stationkit/stats.py"
AL = "stationkit/alerts.py"
STO = "stationkit/store.py"
PA = "stationkit/parser.py"
UN = "stationkit/units.py"
MO = "stationkit/models.py"
CF = "stationkit/config.py"
ER = "stationkit/errors.py"
T_ST = "tests/test_stats.py"
T_AL = "tests/test_alerts.py"
T_STO = "tests/test_store.py"
T_PA = "tests/test_parser.py"
T_UN = "tests/test_units.py"
T_MO = "tests/test_models.py"


def R(path, old, new):
    return ("replace", path, old, new)


def RA(path, old, new):
    return ("replace_all", path, old, new)


def A(path, anchor, text):
    return ("replace", path, anchor, anchor + text)


def N(path, content):
    return ("new", path, content)


HELP = '''from stationkit.models import Reading


def r(value, ts=0, sid="t1", kind="temp", unit=""):
    return Reading(sid, kind, value, ts, unit)
'''

END_AL = "    return max((alert.level for alert in alerts), key=config.ALERT_LEVELS.index)\n"
END_STO = "    return accepted\n"
END_PA = "    return readings\n"
END_UN = 'is out of range")\n    return reading\n'
AFTER_COMPLETENESS = "    return min(1.0, len(readings) / expected)\n"
AFTER_FORMAT_READING = (
    "def format_reading(reading, precision=1):\n"
    '    return f"{reading.sensor_id} {reading.value:.{precision}f} {reading.unit}"\n'
)
AFTER_STALE = "    def triggered(self, reading):\n        return reading.is_stale(self.now)\n"
AFTER_LOAD = "        return store\n"

FAST_ADD_MANY = [
    R(
        STO,
        "        added = 0\n"
        "        for reading in readings:\n"
        "            if self.add(reading):\n"
        "                added += 1\n"
        "        return added\n",
        "        added = 0\n"
        "        keys = self._keys\n"
        "        data = self._data\n"
        "        for reading in readings:\n"
        "            key = reading.key()\n"
        "            if key in keys:\n"
        "                continue\n"
        "            keys.add(key)\n"
        "            data.setdefault(reading.sensor_id, []).append(reading)\n"
        "            added += 1\n"
        "        return added\n",
    ),
]

PAIRS = []


def pair(key, breaks, mechanism, why, x, y, oracle):
    PAIRS.append(dict(key=key, breaks=breaks, mechanism=mechanism, why=why, x=x, y=y, oracle=oracle))


# --------------------------------------------------------------------------- breaking

pair(
    "ret_type_summary", True, "return value type changed + new caller assumes the old one",
    "One PR makes summarize() return a Summary dataclass instead of a dict; the other adds "
    "daily_means() in store.py that indexes the result with summary['mean'] -> TypeError. "
    "Different modules, clean merge.",
    dict(title="Return a Summary object from summarize", edits=[
        R(ST, "import math\n", "import math\nfrom dataclasses import dataclass\n"),
        R(ST,
          'def summarize(readings):\n'
          '    """Count, min, max and mean of the reading values."""\n'
          '    values = [reading.value for reading in readings]\n'
          '    if not values:\n'
          '        return {"count": 0}\n'
          '    return {\n'
          '        "count": len(values),\n'
          '        "min": min(values),\n'
          '        "max": max(values),\n'
          '        "mean": round(mean(values), config.SUMMARY_DIGITS),\n'
          '    }\n',
          '@dataclass\n'
          'class Summary:\n'
          '    """Count, min, max and mean of a set of reading values."""\n'
          '\n'
          '    count: int\n'
          '    min: float = None\n'
          '    max: float = None\n'
          '    mean: float = None\n'
          '\n'
          '\n'
          'def summarize(readings):\n'
          '    """Summary of the reading values."""\n'
          '    values = [reading.value for reading in readings]\n'
          '    if not values:\n'
          '        return Summary(0)\n'
          '    return Summary(\n'
          '        count=len(values),\n'
          '        min=min(values),\n'
          '        max=max(values),\n'
          '        mean=round(mean(values), config.SUMMARY_DIGITS),\n'
          '    )\n'),
        R(ST,
          '    if summary["count"] == 0:\n',
          '    if summary.count == 0:\n'),
        R(ST,
          "        f\"{name}: n={summary['count']} min={summary['min']} \"\n"
          "        f\"max={summary['max']} mean={summary['mean']}\"\n",
          "        f\"{name}: n={summary.count} min={summary.min} \"\n"
          "        f\"max={summary.max} mean={summary.mean}\"\n"),
        R(T_ST, "from stationkit.stats import (\n", "from stationkit.stats import (\n    Summary,\n"),
        R(T_ST,
          '    assert summary["count"] == 3\n'
          '    assert (summary["min"], summary["max"]) == (1.0, 4.0)\n'
          '    assert summary["mean"] == 2.33\n',
          '    assert summary == Summary(count=3, min=1.0, max=4.0, mean=2.33)\n'),
        R(T_ST, 'assert summarize([]) == {"count": 0}', "assert summarize([]) == Summary(0)"),
    ]),
    dict(title="Add daily mean helper to the store module", edits=[
        R(STO, "from .parser import parse_batch\n", "from .parser import parse_batch\nfrom .stats import summarize\n"),
        A(STO, END_STO,
          '\n\ndef daily_means(store, sensor_id, first_day, days):\n'
          '    """Mean value per day for ``days`` days starting at epoch second ``first_day``.\n'
          '\n'
          '    A day without readings gives None.\n'
          '    """\n'
          '    means = []\n'
          '    for number in range(days):\n'
          '        start = first_day + number * 86400\n'
          '        summary = summarize(store.between(sensor_id, start, start + 86399))\n'
          '        means.append(summary["mean"] if summary["count"] else None)\n'
          '    return means\n'),
        N("tests/test_daily_means.py", HELP + '''from stationkit.store import ReadingStore, daily_means

DAY = 86400


def test_daily_means():
    store = ReadingStore()
    store.add_many([r(10.0, ts=0), r(20.0, ts=3600), r(30.0, ts=2 * DAY + 5)])
    assert daily_means(store, "t1", 0, 3) == [15.0, None, 30.0]
'''),
    ]),
    HELP + '''from stationkit.stats import summarize
from stationkit.store import ReadingStore, daily_means


def test_daily_means_per_day():
    store = ReadingStore()
    store.add_many([r(10.0, ts=0), r(20.0, ts=3600), r(30.0, ts=2 * 86400 + 5)])
    assert daily_means(store, "t1", 0, 3) == [15.0, None, 30.0]


def test_summary_object():
    assert summarize([r(1.0), r(3.0)]).mean == 2.0
''',
)

pair(
    "ret_meaning_completeness", True, "return value meaning changed + new caller assumes the old one",
    "One PR changes completeness() from a 0-1 fraction to a 0-100 percentage; the other adds "
    "coverage_alert() in alerts.py comparing it with minimum=0.8, so the alert can no longer "
    "fire. No exception, merged repo test suite still green.",
    dict(title="Report completeness as a percentage", edits=[
        R(ST,
          '    """Fraction (0.0 to 1.0) of the expected readings that actually arrived."""\n'
          '    if expected <= 0:\n'
          '        return 1.0\n'
          '    return min(1.0, len(readings) / expected)\n',
          '    """Percentage (0 to 100) of the expected readings that actually arrived."""\n'
          '    if expected <= 0:\n'
          '        return 100.0\n'
          '    return min(100.0, round(100.0 * len(readings) / expected, 1))\n'),
        R(T_ST,
          '    assert completeness([r(1.0), r(2.0)], 4) == 0.5\n'
          '    assert completeness([r(1.0), r(2.0)], 1) == 1.0\n'
          '    assert completeness([], 0) == 1.0\n',
          '    assert completeness([r(1.0), r(2.0)], 4) == 50.0\n'
          '    assert completeness([r(1.0), r(2.0)], 1) == 100.0\n'
          '    assert completeness([], 0) == 100.0\n'),
    ]),
    dict(title="Add coverage alert for sensors with missing readings", edits=[
        R(AL, "from . import config\n", "from . import config\nfrom .stats import completeness\n"),
        A(AL, END_AL,
          '\n\ndef coverage_alert(sensor_id, readings, expected, minimum=0.8):\n'
          '    """Warn when less than ``minimum`` of the expected readings arrived."""\n'
          '    if completeness(readings, expected) >= minimum:\n'
          '        return None\n'
          '    message = f"only {len(readings)} of {expected} readings received"\n'
          '    return Alert("warning", sensor_id, message)\n'),
    ]),
    HELP + '''from stationkit.alerts import coverage_alert
from stationkit.stats import completeness


def test_low_coverage_is_reported():
    alert = coverage_alert("t1", [r(1.0, ts=1), r(2.0, ts=2)], 10)
    assert alert is not None
    assert alert.level == "warning"


def test_full_coverage_is_quiet():
    assert coverage_alert("t1", [r(1.0, ts=i) for i in range(10)], 10) is None


def test_completeness_is_a_percentage():
    assert completeness([r(1.0)], 4) == 25.0
''',
)

pair(
    "rename_parse_line", True, "function renamed + new caller uses the old name",
    "One PR renames parse_line to parse_reading; the other adds iter_readings() in the same "
    "file that still calls parse_line -> NameError when the generator runs. Clean merge.",
    dict(title="Rename parse_line to parse_reading", edits=[
        RA(PA, "parse_line", "parse_reading"),
        RA(T_PA, "parse_line", "parse_reading"),
    ]),
    dict(title="Add lazy reading iterator to parser", edits=[
        A(PA, END_PA,
          '\n\ndef iter_readings(lines):\n'
          '    """Yield readings one at a time, skipping blank, comment and malformed lines."""\n'
          '    for line in lines:\n'
          '        if not line.strip() or line.lstrip().startswith("#"):\n'
          '            continue\n'
          '        try:\n'
          '            yield parse_line(line)\n'
          '        except ParseError:\n'
          '            continue\n'),
        N("tests/test_iter_readings.py", '''from stationkit.parser import iter_readings


def test_iter_readings_is_lazy_and_lenient():
    stream = iter_readings(["# c", "t1,temp,21.5,100", "garbage", "t1,temp,22.0,200"])
    assert next(stream).value == 21.5
    assert [x.value for x in stream] == [22.0]
'''),
    ]),
    '''from stationkit import parser


def test_iter_readings():
    lines = ["# c", "t1,temp,21.5,100", "garbage", "t1,temp,22.0,200"]
    assert [x.value for x in parser.iter_readings(lines)] == [21.5, 22.0]


def test_new_name():
    assert parser.parse_reading("t1,temp,21.5,100").value == 21.5
''',
)

pair(
    "rename_registry_get", True, "function renamed + new caller uses the old name",
    "One PR renames SensorRegistry.get to lookup; the other adds format_located() in stats.py "
    "calling registry.get(...) -> AttributeError. Different modules, merged repo suite still green.",
    dict(title="Rename SensorRegistry.get to lookup", edits=[
        R(MO, "    def get(self, sensor_id):", "    def lookup(self, sensor_id):"),
        R(MO, "self.get(sensor_id).active = False", "self.lookup(sensor_id).active = False"),
        RA(T_MO, ".get(", ".lookup("),
        R(T_MO, "def test_registry_get_and_contains", "def test_registry_lookup_and_contains"),
        R(T_MO, "def test_registry_get_unknown_raises", "def test_registry_lookup_unknown_raises"),
    ]),
    dict(title="Show sensor location in formatted readings", edits=[
        A(ST, AFTER_FORMAT_READING,
          '\n\ndef format_located(reading, registry, precision=1):\n'
          '    """Like format_reading, followed by the sensor location when it is known."""\n'
          '    text = format_reading(reading, precision)\n'
          '    if reading.sensor_id in registry:\n'
          '        location = registry.get(reading.sensor_id).location\n'
          '        if location:\n'
          '            return f"{text} @ {location}"\n'
          '    return text\n'),
    ]),
    HELP + '''from stationkit.models import Sensor, SensorRegistry
from stationkit.stats import format_located


def test_location_is_shown():
    registry = SensorRegistry([Sensor("t1", "temp", "roof")])
    assert format_located(r(21.46), registry) == "t1 21.5 C @ roof"
    assert format_located(r(21.46, sid="zz"), registry) == "zz 21.5 C"


def test_lookup():
    assert SensorRegistry([Sensor("t1", "temp", "roof")]).lookup("t1").location == "roof"
''',
)

pair(
    "sig_alert_timestamp", True, "signature changed + new caller uses the old signature",
    "One PR adds a required timestamp field to Alert; the other adds silent_sensors() in the "
    "same file constructing Alert with the old three arguments -> TypeError.",
    dict(title="Record the reading time on alerts", edits=[
        R(AL, "    sensor_id: str\n    message: str\n", "    sensor_id: str\n    message: str\n    timestamp: int\n"),
        R(AL, "return Alert(self.level, reading.sensor_id, self.describe(reading))",
          "return Alert(self.level, reading.sensor_id, self.describe(reading), reading.timestamp)"),
        R(T_AL, 'return Alert(level, "t1", "something happened")', 'return Alert(level, "t1", "something happened", 0)'),
        R(T_AL, '    assert fired.sensor_id == "t1"\n', '    assert fired.sensor_id == "t1"\n    assert fired.timestamp == 0\n'),
    ]),
    dict(title="Alert on registered sensors that sent nothing", edits=[
        A(AL, END_AL,
          '\n\ndef silent_sensors(registry, readings):\n'
          '    """One warning per active registered sensor that has no reading in ``readings``."""\n'
          '    heard = {reading.sensor_id for reading in readings}\n'
          '    alerts = []\n'
          '    for sensor in registry.find(active_only=True):\n'
          '        if sensor.sensor_id not in heard:\n'
          '            alerts.append(Alert("warning", sensor.sensor_id, "no readings received"))\n'
          '    return alerts\n'),
        N("tests/test_silent_sensors.py", HELP + '''from stationkit.alerts import silent_sensors
from stationkit.models import Sensor, SensorRegistry


def test_silent_sensors():
    registry = SensorRegistry([Sensor("t1", "temp"), Sensor("t2", "temp"), Sensor("t3", "temp")])
    registry.deactivate("t3")
    alerts = silent_sensors(registry, [r(20.0, sid="t1")])
    assert [(a.sensor_id, a.level) for a in alerts] == [("t2", "warning")]
'''),
    ]),
    HELP + '''from stationkit.alerts import ThresholdRule, silent_sensors
from stationkit.models import Sensor, SensorRegistry


def test_silent_sensor_is_reported():
    registry = SensorRegistry([Sensor("t1", "temp"), Sensor("t2", "temp")])
    alerts = silent_sensors(registry, [r(20.0, sid="t1")])
    assert [(a.sensor_id, a.level) for a in alerts] == [("t2", "warning")]


def test_rule_alert_has_timestamp():
    assert ThresholdRule("temp", 30.0).check(r(35.0, ts=77)).timestamp == 77
''',
)

pair(
    "sig_kw_window", True, "signature changed + new caller uses the old signature",
    "One PR renames the keyword argument of moving_average from window to size; the other adds "
    "spikes() in alerts.py calling moving_average(values, window=window) -> TypeError. "
    "Different modules, merged repo suite still green.",
    dict(title="Rename moving_average window argument to size", edits=[
        R(ST, "def moving_average(values, window=None):", "def moving_average(values, size=None):"),
        R(ST, "    if window is None:\n        window = config.DEFAULT_WINDOW\n",
          "    if size is None:\n        size = config.DEFAULT_WINDOW\n"),
        R(ST, "chunk = values[max(0, index - window + 1):index + 1]", "chunk = values[max(0, index - size + 1):index + 1]"),
        R(T_ST, "moving_average([1, 2, 3, 4], window=2)", "moving_average([1, 2, 3, 4], size=2)"),
    ]),
    dict(title="Add spike detection for sudden jumps", edits=[
        R(AL, "from . import config\n", "from . import config\nfrom .stats import moving_average\n"),
        A(AL, END_AL,
          '\n\ndef spikes(readings, delta, window=3):\n'
          '    """Warnings for readings more than ``delta`` above the recent average.\n'
          '\n'
          '    The recent average is the moving average of the ``window`` readings\n'
          '    that came before.\n'
          '    """\n'
          '    values = [reading.value for reading in readings]\n'
          '    baseline = moving_average(values, window=window)\n'
          '    alerts = []\n'
          '    for index in range(1, len(readings)):\n'
          '        jump = values[index] - baseline[index - 1]\n'
          '        if jump > delta:\n'
          '            alerts.append(Alert("warning", readings[index].sensor_id, f"spike of {jump:.1f}"))\n'
          '    return alerts\n'),
    ]),
    HELP + '''from stationkit.alerts import spikes
from stationkit.stats import moving_average


def test_spike_is_found():
    readings = [r(20.0, ts=1), r(20.0, ts=2), r(20.0, ts=3), r(30.0, ts=4), r(20.0, ts=5)]
    assert len(spikes(readings, delta=5.0)) == 1


def test_size_keyword():
    assert moving_average([1, 2, 3, 4], size=2) == [1, 1.5, 2.5, 3.5]
''',
)

pair(
    "const_wind_unit", True, "shared constant/config changed + other PR relies on the old value",
    "One PR switches the default wind unit from m/s to km/h; the other adds GaleRule comparing "
    "normalize(reading).value with 17.2, a threshold that is only right in m/s. After the merge "
    "a 36 km/h breeze counts as a gale. No exception; both PRs' own tests still pass merged.",
    dict(title="Store wind speed in km/h", edits=[
        R(CF, '"wind": "m/s",', '"wind": "km/h",'),
        R(CF, '"wind": (0.0, 75.0),', '"wind": (0.0, 270.0),'),
        R(T_MO, 'assert Reading("w1", "wind", 3.0, 100).unit == "m/s"', 'assert Reading("w1", "wind", 3.0, 100).unit == "km/h"'),
    ]),
    dict(title="Add gale warning rule", edits=[
        A(AL, AFTER_STALE,
          '\n\nclass GaleRule(Rule):\n'
          '    """Fires for wind at gale force (Beaufort 8) or stronger."""\n'
          '\n'
          '    kind = "wind"\n'
          '    GALE = 17.2\n'
          '\n'
          '    def triggered(self, reading):\n'
          '        return normalize(reading).value >= self.GALE\n'),
        N("tests/test_gale_rule.py", '''from stationkit.alerts import GaleRule
from stationkit.models import Reading


def test_gale_rule():
    rule = GaleRule()
    assert rule.check(Reading("w1", "wind", 20.0, 0)).level == "warning"
    assert rule.check(Reading("w1", "wind", 10.0, 0)) is None
    assert rule.check(Reading("t1", "temp", 40.0, 0)) is None
'''),
    ]),
    '''from stationkit.alerts import GaleRule
from stationkit.models import Reading


def test_gale_given_in_kmh():
    rule = GaleRule()
    assert rule.check(Reading("w1", "wind", 90.0, 0, "km/h")) is not None
    assert rule.check(Reading("w1", "wind", 36.0, 0, "km/h")) is None


def test_gale_given_in_ms():
    rule = GaleRule()
    assert rule.check(Reading("w1", "wind", 25.0, 0, "m/s")) is not None
    assert rule.check(Reading("w1", "wind", 10.0, 0, "m/s")) is None


def test_default_wind_unit():
    assert Reading("w1", "wind", 3.0, 0).unit == "km/h"
''',
)

pair(
    "const_alert_levels", True, "shared constant/config changed + other PR relies on the old value",
    "One PR inserts a 'notice' level into ALERT_LEVELS; the other adds should_page() using the "
    "hard-coded position 2 for 'critical'. After the merge position 2 is 'warning', so warnings page.",
    dict(title="Add a notice alert level", edits=[
        R(CF, 'ALERT_LEVELS = ("info", "warning", "critical")', 'ALERT_LEVELS = ("info", "notice", "warning", "critical")'),
        R(AL, '    level = "info"\n\n    def __init__(self, now):', '    level = "notice"\n\n    def __init__(self, now):'),
        R(T_AL, 'assert rule.check(r(20.0, ts=1000)).level == "info"', 'assert rule.check(r(20.0, ts=1000)).level == "notice"'),
        R(T_AL, '("b", "info")', '("b", "notice")'),
    ]),
    dict(title="Add paging decision for alerts", edits=[
        A(AL, END_AL,
          '\n\nPAGE_FROM = 2  # position of "critical" in config.ALERT_LEVELS\n'
          '\n\ndef should_page(alert):\n'
          '    """True when an alert is severe enough to page the on-call person."""\n'
          '    return config.ALERT_LEVELS.index(alert.level) >= PAGE_FROM\n'),
        N("tests/test_paging.py", '''from stationkit.alerts import Alert, should_page


def test_only_critical_alerts_page():
    assert should_page(Alert("critical", "t1", "x"))
    assert not should_page(Alert("warning", "t1", "x"))
    assert not should_page(Alert("info", "t1", "x"))
'''),
    ]),
    HELP + '''from stationkit.alerts import Alert, StaleRule, should_page


def test_only_critical_alerts_page():
    assert should_page(Alert("critical", "t1", "x"))
    assert not should_page(Alert("warning", "t1", "x"))
    assert not should_page(Alert("info", "t1", "x"))


def test_stale_readings_are_notices():
    assert StaleRule(now=5000).check(r(20.0, ts=0)).level == "notice"
''',
)

pair(
    "method_add_many_subclass", True, "method behaviour changed + subclass relies on it",
    "One PR rewrites ReadingStore.add_many to insert directly instead of calling self.add; the "
    "other adds BoundedStore, a subclass that enforces its capacity by overriding add. After the "
    "merge BoundedStore.add_many bypasses the capacity limit. Merged repo suite still green.",
    dict(title="Speed up add_many", edits=FAST_ADD_MANY),
    dict(title="Add BoundedStore with a per-sensor capacity", edits=[
        A(STO, AFTER_LOAD,
          '\n\nclass BoundedStore(ReadingStore):\n'
          '    """ReadingStore that keeps only the newest ``capacity`` readings per sensor."""\n'
          '\n'
          '    def __init__(self, capacity):\n'
          '        super().__init__()\n'
          '        self.capacity = capacity\n'
          '\n'
          '    def add(self, reading):\n'
          '        added = super().add(reading)\n'
          '        if added:\n'
          '            items = self._data[reading.sensor_id]\n'
          '            while len(items) > self.capacity:\n'
          '                oldest = min(items, key=lambda item: item.timestamp)\n'
          '                items.remove(oldest)\n'
          '                self._keys.discard(oldest.key())\n'
          '        return added\n'),
        N("tests/test_bounded_store.py", HELP + '''from stationkit.store import BoundedStore


def test_bounded_store_drops_oldest():
    store = BoundedStore(capacity=2)
    for ts in (10, 30, 20, 40):
        store.add(r(float(ts), ts=ts))
    assert [x.timestamp for x in store.readings("t1")] == [30, 40]
    assert len(store) == 2
'''),
    ]),
    HELP + '''from stationkit.store import BoundedStore


def test_capacity_holds_for_single_adds():
    store = BoundedStore(capacity=2)
    for ts in (10, 30, 20, 40):
        store.add(r(float(ts), ts=ts))
    assert [x.timestamp for x in store.readings("t1")] == [30, 40]


def test_capacity_holds_for_batches():
    store = BoundedStore(capacity=2)
    store.add_many([r(float(ts), ts=ts) for ts in (1, 2, 3, 4, 5)])
    assert [x.timestamp for x in store.readings("t1")] == [4, 5]
    assert len(store) == 2
''',
)

pair(
    "method_add_overwrite", True, "method behaviour changed + caller relies on it",
    "One PR makes ReadingStore.add replace a duplicate and return True; the other adds "
    "ingest_report() in the same file counting duplicates through add() returning False. After "
    "the merge duplicates are always reported as 0. Merged repo suite still green.",
    dict(title="Let a re-sent reading replace the stored one", edits=[
        R(STO,
          '        """Store a reading; returns False (keeping the old one) for a duplicate."""\n'
          '        if reading.key() in self._keys:\n'
          '            return False\n'
          '        self._keys.add(reading.key())\n'
          '        self._data.setdefault(reading.sensor_id, []).append(reading)\n'
          '        return True\n',
          '        """Store a reading; one with the same sensor and timestamp replaces the old one."""\n'
          '        items = self._data.setdefault(reading.sensor_id, [])\n'
          '        if reading.key() in self._keys:\n'
          '            for index, existing in enumerate(items):\n'
          '                if existing.timestamp == reading.timestamp:\n'
          '                    items[index] = reading\n'
          '            return True\n'
          '        self._keys.add(reading.key())\n'
          '        items.append(reading)\n'
          '        return True\n'),
        R(STO, '"""Store several readings; returns how many were new."""', '"""Store several readings; returns how many were stored."""'),
        R(T_STO,
          'def test_add_rejects_duplicates():\n'
          '    store = ReadingStore()\n'
          '    assert store.add(r(20.0, ts=100)) is True\n'
          '    assert store.add(r(25.0, ts=100)) is False\n'
          '    assert len(store) == 1\n'
          '    assert store.latest("t1").value == 20.0\n',
          'def test_add_replaces_duplicates():\n'
          '    store = ReadingStore()\n'
          '    assert store.add(r(20.0, ts=100)) is True\n'
          '    assert store.add(r(25.0, ts=100)) is True\n'
          '    assert len(store) == 1\n'
          '    assert store.latest("t1").value == 25.0\n'),
        R(T_STO,
          'def test_add_many_counts_new_readings():\n'
          '    store = ReadingStore()\n'
          '    assert store.add_many([r(1.0, ts=1), r(2.0, ts=2), r(3.0, ts=2)]) == 2\n',
          'def test_add_many_counts_stored_readings():\n'
          '    store = ReadingStore()\n'
          '    assert store.add_many([r(1.0, ts=1), r(2.0, ts=2), r(3.0, ts=2)]) == 3\n'
          '    assert len(store) == 2\n'),
        R(T_STO, "assert ingest(LINES, store, registry) == 2", "assert ingest(LINES, store, registry) == 3"),
        R(T_STO, "assert ingest(LINES, store) == 3", "assert ingest(LINES, store) == 4"),
    ]),
    dict(title="Report duplicates when ingesting", edits=[
        A(STO, END_STO,
          '\n\ndef ingest_report(lines, store):\n'
          '    """Ingest ``lines`` and report how many were stored and how many were duplicates."""\n'
          '    report = {"stored": 0, "duplicates": 0}\n'
          '    for reading in parse_batch(lines):\n'
          '        if store.add(normalize(reading)):\n'
          '            report["stored"] += 1\n'
          '        else:\n'
          '            report["duplicates"] += 1\n'
          '    return report\n'),
    ]),
    HELP + '''from stationkit.store import ReadingStore, ingest_report

LINES = ["t1,temp,21.5,100", "t1,temp,22.5,200"]


def test_first_ingest_stores_everything():
    assert ingest_report(LINES, ReadingStore()) == {"stored": 2, "duplicates": 0}


def test_second_ingest_reports_duplicates():
    store = ReadingStore()
    ingest_report(LINES, store)
    assert ingest_report(LINES, store)["duplicates"] == 2


def test_resent_reading_replaces_old_one():
    store = ReadingStore()
    store.add(r(20.0, ts=1))
    store.add(r(25.0, ts=1))
    assert store.latest("t1").value == 25.0
''',
)

pair(
    "default_strict", True, "default argument changed",
    "One PR flips parse_batch's default to strict=True; the other adds parse_text() in the same "
    "file calling parse_batch(lines) and promising that malformed lines are skipped -> ParseError.",
    dict(title="Make parse_batch strict by default", edits=[
        R(PA, "def parse_batch(lines, strict=False):", "def parse_batch(lines, strict=True):"),
        R(PA,
          "    Malformed lines are skipped unless ``strict`` is true, in which case the\n"
          "    first one raises ParseError with its line number.\n",
          "    The first malformed line raises ParseError with its line number; pass\n"
          "    ``strict=False`` to skip malformed lines instead.\n"),
        R(T_PA,
          'def test_parse_batch_skips_bad_lines_by_default():\n'
          '    lines = ["# header", "", "t1,temp,21.5,100", "garbage", "t1,temp,22.0,200"]\n'
          '    assert [x.value for x in parse_batch(lines)] == [21.5, 22.0]\n',
          'def test_parse_batch_can_skip_bad_lines():\n'
          '    lines = ["# header", "", "t1,temp,21.5,100", "garbage", "t1,temp,22.0,200"]\n'
          '    assert [x.value for x in parse_batch(lines, strict=False)] == [21.5, 22.0]\n'
          '\n'
          '\n'
          'def test_parse_batch_is_strict_by_default():\n'
          '    with pytest.raises(ParseError):\n'
          '        parse_batch(["garbage"])\n'),
    ]),
    dict(title="Add parse_text helper for multi-line strings", edits=[
        A(PA, END_PA,
          '\n\ndef parse_text(text):\n'
          '    """Parse a block of text, one reading per line; malformed lines are skipped."""\n'
          '    return parse_batch(text.splitlines())\n'),
        N("tests/test_parse_text.py", '''from stationkit.parser import parse_text


def test_parse_text():
    text = "t1,temp,21.5,100\\nnot a reading\\n\\nt1,temp,22.0,200\\n"
    assert [x.value for x in parse_text(text)] == [21.5, 22.0]
'''),
    ]),
    '''import pytest

from stationkit.errors import ParseError
from stationkit.parser import parse_batch, parse_text


def test_parse_text_skips_malformed_lines():
    text = "t1,temp,21.5,100\\nnot a reading\\n\\nt1,temp,22.0,200\\n"
    assert [x.value for x in parse_text(text)] == [21.5, 22.0]


def test_parse_batch_strict_by_default():
    with pytest.raises(ParseError):
        parse_batch(["garbage"])
''',
)

pair(
    "default_active_only", True, "default argument changed",
    "One PR flips SensorRegistry.find's default to active_only=True; the other adds inventory() "
    "in stats.py that calls registry.find() expecting every sensor, so inactive sensors vanish "
    "from the totals. Different modules.",
    dict(title="List only active sensors by default in find", edits=[
        R(MO, "def find(self, kind=None, active_only=False):", "def find(self, kind=None, active_only=True):"),
        R(MO, '"""Sensors sorted by id, optionally filtered by kind and activity."""',
          '"""Active sensors sorted by id, optionally filtered by kind.\n\n        Pass ``active_only=False`` to include deactivated sensors.\n        """'),
        R(T_MO, "registry.find()]", "registry.find(active_only=False)]"),
        R(T_MO, 'registry.find("temp")] == ["t1", "t2"]', 'registry.find("temp", active_only=False)] == ["t1", "t2"]'),
        R(T_MO, 'registry.find("temp", active_only=True)] == ["t1"]', 'registry.find("temp")] == ["t1"]'),
    ]),
    dict(title="Add sensor inventory counts", edits=[
        A(ST, AFTER_COMPLETENESS,
          '\n\ndef inventory(registry):\n'
          '    """Per kind: how many sensors are registered and how many of them are active."""\n'
          '    counts = {}\n'
          '    for sensor in registry.find():\n'
          '        entry = counts.setdefault(sensor.kind, {"total": 0, "active": 0})\n'
          '        entry["total"] += 1\n'
          '        if sensor.active:\n'
          '            entry["active"] += 1\n'
          '    return counts\n'),
        N("tests/test_inventory.py", '''from stationkit.models import Sensor, SensorRegistry
from stationkit.stats import inventory


def test_inventory_counts_inactive_sensors():
    registry = SensorRegistry([Sensor("t1", "temp"), Sensor("t2", "temp"), Sensor("w1", "wind")])
    registry.deactivate("t2")
    assert inventory(registry) == {
        "temp": {"total": 2, "active": 1},
        "wind": {"total": 1, "active": 1},
    }
'''),
    ]),
    '''from stationkit.models import Sensor, SensorRegistry
from stationkit.stats import inventory


def make():
    registry = SensorRegistry([Sensor("t1", "temp"), Sensor("t2", "temp"), Sensor("w1", "wind")])
    registry.deactivate("t2")
    return registry


def test_inventory_counts_inactive_sensors():
    assert inventory(make())["temp"] == {"total": 2, "active": 1}


def test_find_defaults_to_active():
    assert [s.sensor_id for s in make().find()] == ["t1", "w1"]
''',
)

pair(
    "exc_unknown_sensor", True, "exception type changed + caller catches the old one",
    "One PR makes SensorRegistry.get raise UnknownSensorError (not a KeyError subclass) instead "
    "of KeyError; the other adds alert_location() in alerts.py that catches KeyError, so the new "
    "exception escapes. Different modules.",
    dict(title="Raise UnknownSensorError for unknown sensor ids", edits=[
        A(ER, 'class ValidationError(StationError):\n    """A value or object failed validation."""\n',
          '\n\nclass UnknownSensorError(StationError):\n    """A sensor id is not present in the registry."""\n'),
        R(MO, "from .errors import ValidationError", "from .errors import UnknownSensorError, ValidationError"),
        R(MO,
          '        """Return the sensor with this id; raises ``KeyError`` if it is unknown."""\n'
          '        return self._sensors[sensor_id]\n',
          '        """Return the sensor with this id; raises ``UnknownSensorError`` if it is unknown."""\n'
          '        try:\n'
          '            return self._sensors[sensor_id]\n'
          '        except KeyError:\n'
          '            raise UnknownSensorError(f"unknown sensor {sensor_id!r}") from None\n'),
        R(T_MO, "from stationkit.errors import ValidationError", "from stationkit.errors import UnknownSensorError, ValidationError"),
        R(T_MO, "    with pytest.raises(KeyError):\n        make_registry().get(\"zz\")",
          "    with pytest.raises(UnknownSensorError):\n        make_registry().get(\"zz\")"),
    ]),
    dict(title="Add helper to look up an alert's location", edits=[
        A(AL, END_AL,
          '\n\ndef alert_location(alert, registry):\n'
          '    """Location of the sensor behind ``alert``, or "unknown" if it is not registered."""\n'
          '    try:\n'
          '        return registry.get(alert.sensor_id).location\n'
          '    except KeyError:\n'
          '        return "unknown"\n'),
        N("tests/test_alert_location.py", '''from stationkit.alerts import Alert, alert_location
from stationkit.models import Sensor, SensorRegistry


def test_alert_location():
    registry = SensorRegistry([Sensor("t1", "temp", "roof")])
    assert alert_location(Alert("warning", "t1", "hot"), registry) == "roof"
    assert alert_location(Alert("warning", "zz", "hot"), registry) == "unknown"
'''),
    ]),
    '''import pytest

from stationkit import errors
from stationkit.alerts import Alert, alert_location
from stationkit.models import Sensor, SensorRegistry


def test_alert_location_for_unknown_sensor():
    registry = SensorRegistry([Sensor("t1", "temp", "roof")])
    assert alert_location(Alert("warning", "t1", "hot"), registry) == "roof"
    assert alert_location(Alert("warning", "zz", "hot"), registry) == "unknown"


def test_registry_raises_domain_error():
    with pytest.raises(errors.UnknownSensorError):
        SensorRegistry().get("zz")
''',
)

pair(
    "exc_unit_error", True, "exception type changed + caller catches the old one",
    "One PR makes convert() raise UnitError instead of KeyError; the other adds can_convert() in "
    "the same file that catches KeyError, so can_convert raises instead of returning False. "
    "Merged repo suite still green.",
    dict(title="Raise UnitError for unsupported unit conversions", edits=[
        A(ER, 'class ValidationError(StationError):\n    """A value or object failed validation."""\n',
          '\n\nclass UnitError(StationError):\n    """A conversion between two units is not supported."""\n'),
        R(UN, "from .errors import ValidationError", "from .errors import UnitError, ValidationError"),
        R(UN,
          '    """Convert between units; raises ``KeyError`` for an unsupported pair."""\n'
          '    if from_unit == to_unit:\n'
          '        return value\n'
          '    return _CONVERSIONS[(from_unit, to_unit)](value)\n',
          '    """Convert between units; raises ``UnitError`` for an unsupported pair."""\n'
          '    if from_unit == to_unit:\n'
          '        return value\n'
          '    try:\n'
          '        converter = _CONVERSIONS[(from_unit, to_unit)]\n'
          '    except KeyError:\n'
          '        raise UnitError(f"cannot convert {from_unit} to {to_unit}") from None\n'
          '    return converter(value)\n'),
        R(STO, "from .errors import StorageError", "from .errors import StorageError, UnitError"),
        R(STO, "            except KeyError:\n                continue", "            except UnitError:\n                continue"),
        R(T_UN, "from stationkit.errors import ValidationError", "from stationkit.errors import UnitError, ValidationError"),
        R(T_UN, "    with pytest.raises(KeyError):\n        convert(1.0, \"C\", \"furlongs\")",
          "    with pytest.raises(UnitError):\n        convert(1.0, \"C\", \"furlongs\")"),
    ]),
    dict(title="Add can_convert check", edits=[
        A(UN, END_UN,
          '\n\ndef can_convert(from_unit, to_unit):\n'
          '    """True if ``convert`` supports this pair of units."""\n'
          '    try:\n'
          '        convert(1.0, from_unit, to_unit)\n'
          '    except KeyError:\n'
          '        return False\n'
          '    return True\n'),
    ]),
    '''import pytest

from stationkit import errors
from stationkit.units import can_convert, convert


def test_can_convert():
    assert can_convert("C", "F")
    assert can_convert("C", "C")
    assert can_convert("C", "furlongs") is False


def test_convert_raises_domain_error():
    with pytest.raises(errors.UnitError):
        convert(1.0, "C", "furlongs")
''',
)

pair(
    "conflict_temp_range", True, "same lines edited differently (textual conflict)",
    "Both PRs edit the temp entry of VALID_RANGES in config.py with different values "
    "((-90, 60) vs (-60, 70)); git merge reports a conflict.",
    dict(title="Widen temperature range for polar stations", edits=[
        R(CF, '"temp": (-60.0, 60.0),', '"temp": (-90.0, 60.0),'),
        R(T_UN, '    assert in_range(Reading("t1", "temp", -60.0, 0))\n',
          '    assert in_range(Reading("t1", "temp", -60.0, 0))\n    assert in_range(Reading("t1", "temp", -89.2, 0))\n'),
    ]),
    dict(title="Allow desert readings up to 70 C", edits=[
        R(CF, '"temp": (-60.0, 60.0),', '"temp": (-60.0, 70.0),'),
        R(T_UN, 'assert in_range(Reading("t1", "temp", 60.0, 0))', 'assert in_range(Reading("t1", "temp", 70.0, 0))'),
        R(T_UN, 'assert not in_range(Reading("t1", "temp", 60.1, 0))', 'assert not in_range(Reading("t1", "temp", 70.1, 0))'),
    ]),
    '''from stationkit.models import Reading
from stationkit.units import in_range


def test_both_extremes_are_valid():
    assert in_range(Reading("t1", "temp", -80.0, 0))
    assert in_range(Reading("t1", "temp", 65.0, 0))
''',
)

pair(
    "conflict_mean", True, "same lines edited differently (textual conflict)",
    "Both PRs rewrite the return line of stats.mean (math.fsum vs rounding); git merge reports "
    "a conflict inside the same function.",
    dict(title="Use fsum for a numerically stable mean", edits=[
        R(ST, "    return sum(values) / len(values)\n", "    return math.fsum(values) / len(values)\n"),
        N("tests/test_mean_precision.py", '''from stationkit.stats import mean


def test_mean_of_many_small_values():
    assert mean([0.1] * 10) == 0.1
'''),
    ]),
    dict(title="Round mean to hide float noise", edits=[
        R(ST, "    return sum(values) / len(values)\n", "    return round(sum(values) / len(values), 9)\n"),
        N("tests/test_mean_rounding.py", '''from stationkit.stats import mean


def test_mean_has_no_float_noise():
    assert mean([0.1, 0.2, 0.3]) == 0.2
'''),
    ]),
    '''from stationkit.stats import mean


def test_mean():
    assert mean([0.1] * 10) == 0.1
    assert mean([0.1, 0.2, 0.3]) == 0.2
''',
)

pair(
    "removed_import", True, "import removed + new code relies on it",
    "One PR removes the unused 'convert' import from alerts.py; the other adds UnitThresholdRule "
    "in alerts.py that uses convert without touching the import line -> NameError when the rule "
    "is checked. Clean merge, merged repo suite still green.",
    dict(title="Remove unused imports", edits=[
        R(AL, "from .units import convert, normalize", "from .units import normalize"),
        R(PA, "import re\n", ""),
    ]),
    dict(title="Add threshold rule with a custom unit", edits=[
        A(AL, AFTER_STALE,
          '\n\nclass UnitThresholdRule(Rule):\n'
          '    """Fires when a reading, converted to ``unit``, is above ``limit``."""\n'
          '\n'
          '    def __init__(self, kind, limit, unit, level="warning"):\n'
          '        self.kind = kind\n'
          '        self.limit = limit\n'
          '        self.unit = unit\n'
          '        self.level = level\n'
          '\n'
          '    def triggered(self, reading):\n'
          '        return convert(reading.value, reading.unit, self.unit) > self.limit\n'),
    ]),
    HELP + '''from stationkit.alerts import UnitThresholdRule


def test_limit_in_fahrenheit():
    rule = UnitThresholdRule("temp", 90.0, "F")
    assert rule.check(r(35.0)) is not None
    assert rule.check(r(30.0)) is None
''',
)

pair(
    "frozen_reading", True, "class made immutable + new code mutates instances",
    "One PR makes Reading a frozen dataclass; the other adds Sensor.calibrate() in the same file "
    "that assigns reading.value -> FrozenInstanceError.",
    dict(title="Make Reading immutable and hashable", edits=[
        R(MO, "@dataclass\nclass Reading:", "@dataclass(frozen=True)\nclass Reading:"),
        R(MO, 'self.unit = config.DEFAULT_UNITS.get(self.kind, "")',
          'object.__setattr__(self, "unit", config.DEFAULT_UNITS.get(self.kind, ""))'),
        N("tests/test_reading_hash.py", '''from stationkit.models import Reading


def test_readings_can_be_deduplicated_in_a_set():
    assert len({Reading("t1", "temp", 20.0, 1), Reading("t1", "temp", 20.0, 1)}) == 1
'''),
    ]),
    dict(title="Add per-sensor calibration offset", edits=[
        R(MO, '    location: str = ""\n    active: bool = True\n',
          '    location: str = ""\n    active: bool = True\n    offset: float = 0.0\n'
          '\n'
          '    def calibrate(self, reading):\n'
          '        """Apply this sensor\'s calibration offset to one of its readings."""\n'
          '        reading.value = round(reading.value + self.offset, 3)\n'
          '        return reading\n'),
        N("tests/test_calibration.py", '''from stationkit.models import Reading, Sensor


def test_calibrate_applies_offset():
    sensor = Sensor("t1", "temp", offset=-0.4)
    assert sensor.calibrate(Reading("t1", "temp", 20.0, 1)).value == 19.6
'''),
    ]),
    '''from stationkit.models import Reading, Sensor


def test_calibrate_applies_offset():
    sensor = Sensor("t1", "temp", offset=-0.4)
    assert sensor.calibrate(Reading("t1", "temp", 20.0, 1)).value == 19.6


def test_readings_are_hashable():
    assert len({Reading("t1", "temp", 20.0, 1), Reading("t1", "temp", 20.0, 1)}) == 1
''',
)

pair(
    "aliasing_sorted", True, "return value changed from copy to internal reference + new caller mutates it",
    "One PR keeps readings sorted on insert and makes ReadingStore.readings() return the internal "
    "list; the other adds trimmed_mean() in stats.py that sorts the returned list by value in "
    "place. After the merge trimmed_mean silently reorders the store. Both PRs' tests pass merged.",
    dict(title="Keep readings sorted on insert", edits=[
        R(STO, "import json\n", "import bisect\nimport json\n"),
        R(STO,
          "        self._keys.add(reading.key())\n"
          "        self._data.setdefault(reading.sensor_id, []).append(reading)\n"
          "        return True\n",
          "        self._keys.add(reading.key())\n"
          "        items = self._data.setdefault(reading.sensor_id, [])\n"
          "        stamps = [item.timestamp for item in items]\n"
          "        items.insert(bisect.bisect_right(stamps, reading.timestamp), reading)\n"
          "        return True\n"),
        R(STO, "        return sorted(self._data.get(sensor_id, []), key=lambda reading: reading.timestamp)\n",
          "        return self._data.get(sensor_id, [])\n"),
    ]),
    dict(title="Add trimmed mean", edits=[
        A(ST, AFTER_COMPLETENESS,
          '\n\ndef trimmed_mean(store, sensor_id):\n'
          '    """Mean value for a sensor, ignoring its single lowest and highest reading."""\n'
          '    items = store.readings(sensor_id)\n'
          '    if len(items) < 3:\n'
          '        return mean(item.value for item in items)\n'
          '    items.sort(key=lambda item: item.value)\n'
          '    return mean(item.value for item in items[1:-1])\n'),
        N("tests/test_trimmed_mean.py", HELP + '''from stationkit.stats import trimmed_mean
from stationkit.store import ReadingStore


def test_trimmed_mean_ignores_extremes():
    store = ReadingStore()
    store.add_many([r(50.0, ts=1), r(10.0, ts=2), r(12.0, ts=3), r(11.0, ts=4), r(-40.0, ts=5)])
    assert trimmed_mean(store, "t1") == 11.0
'''),
    ]),
    HELP + '''from stationkit.stats import trimmed_mean
from stationkit.store import ReadingStore


def make():
    store = ReadingStore()
    store.add_many([r(50.0, ts=1), r(10.0, ts=2), r(12.0, ts=3), r(11.0, ts=4), r(-40.0, ts=5)])
    return store


def test_trimmed_mean_value():
    assert trimmed_mean(make(), "t1") == 11.0


def test_trimmed_mean_leaves_store_untouched():
    store = make()
    trimmed_mean(store, "t1")
    assert [x.timestamp for x in store.readings("t1")] == [1, 2, 3, 4, 5]
    assert store.latest("t1").value == -40.0
''',
)

pair(
    "same_func_summarize", True, "local invariant changed inside the same function (clean merge)",
    "Both PRs edit summarize(). One sorts the values to add a median; the other adds "
    "'last': values[-1] meaning the most recent reading. Different lines, clean merge, but after "
    "it 'last' is the maximum. Both PRs' own tests pass merged.",
    dict(title="Add median to summaries", edits=[
        R(ST, "    values = [reading.value for reading in readings]\n", "    values = sorted(reading.value for reading in readings)\n"),
        R(ST, '        "min": min(values),\n', '        "min": values[0],\n        "median": values[len(values) // 2],\n'),
        N("tests/test_median.py", HELP + '''from stationkit.stats import summarize


def test_summary_has_median():
    assert summarize([r(9.0), r(1.0), r(4.0)])["median"] == 4.0
'''),
    ]),
    dict(title="Include the most recent value in summaries", edits=[
        R(ST, '        "mean": round(mean(values), config.SUMMARY_DIGITS),\n',
          '        "mean": round(mean(values), config.SUMMARY_DIGITS),\n        "last": values[-1],\n'),
        N("tests/test_summary_last.py", HELP + '''from stationkit.stats import summarize


def test_summary_has_last_value():
    readings = [r(1.0, ts=10), r(2.0, ts=20), r(5.0, ts=30)]
    assert summarize(readings)["last"] == 5.0
'''),
    ]),
    HELP + '''from stationkit.stats import summarize

READINGS = [r(3.0, ts=10), r(9.0, ts=20), r(1.0, ts=30)]


def test_last_is_most_recent():
    assert summarize(READINGS)["last"] == 1.0


def test_median():
    assert summarize(READINGS)["median"] == 3.0
''',
)

# ------------------------------------------------------------------------------- safe

pair(
    "safe_exc_subclass", False, "exception type changed, but to a subclass of the one the new caller catches",
    "One PR makes parse_timestamp raise ParseError instead of ValueError; the other adds "
    "parse_range() catching ValueError. ParseError subclasses ValueError, so the handler still works.",
    dict(title="Raise ParseError for malformed timestamps", edits=[
        R(PA, "    Raises ``ValueError`` for anything else.\n", "    Raises ``ParseError`` for anything else.\n"),
        R(PA, '    moment = datetime.strptime(text, "%Y-%m-%d %H:%M:%S")\n',
          '    try:\n'
          '        moment = datetime.strptime(text, "%Y-%m-%d %H:%M:%S")\n'
          '    except ValueError:\n'
          '        raise ParseError(f"unrecognised timestamp: {text!r}") from None\n'),
        R(T_PA, "    with pytest.raises(ValueError):\n        parse_timestamp(\"yesterday\")",
          "    with pytest.raises(ParseError):\n        parse_timestamp(\"yesterday\")"),
    ]),
    dict(title="Add time range parser", edits=[
        A(PA, END_PA,
          '\n\ndef parse_range(text):\n'
          '    """Parse ``start..end`` into a pair of epoch seconds; None if either side is invalid."""\n'
          '    start, _, end = text.partition("..")\n'
          '    try:\n'
          '        return parse_timestamp(start), parse_timestamp(end)\n'
          '    except ValueError:\n'
          '        return None\n'),
        N("tests/test_parse_range.py", '''from stationkit.parser import parse_range


def test_parse_range():
    assert parse_range("100..200") == (100, 200)
    assert parse_range("2023-11-14 22:13:20..1700000060") == (1700000000, 1700000060)
    assert parse_range("100..soon") is None
    assert parse_range("100") is None
'''),
    ]),
    '''import pytest

from stationkit.errors import ParseError
from stationkit.parser import parse_range, parse_timestamp


def test_parse_range():
    assert parse_range("100..200") == (100, 200)
    assert parse_range("100..soon") is None
    assert parse_range("100") is None


def test_timestamp_error_type():
    with pytest.raises(ParseError):
        parse_timestamp("soon")
''',
)

pair(
    "safe_rename_alias", False, "function renamed, but the old name is kept as an alias",
    "One PR renames group_by_sensor to by_sensor and keeps group_by_sensor as an alias; the other "
    "adds sensor_means() calling the old name, which still resolves.",
    dict(title="Rename group_by_sensor to by_sensor", edits=[
        R(ST, "def group_by_sensor(readings):", "def by_sensor(readings):"),
        A(ST, "        groups.setdefault(reading.sensor_id, []).append(reading)\n    return groups\n",
          "\n\ngroup_by_sensor = by_sensor  # previous name\n"),
        RA(T_ST, "group_by_sensor", "by_sensor"),
    ]),
    dict(title="Add per-sensor means", edits=[
        A(ST, AFTER_COMPLETENESS,
          '\n\ndef sensor_means(readings):\n'
          '    """Mean value per sensor id."""\n'
          '    groups = group_by_sensor(readings)\n'
          '    return {sensor_id: mean(item.value for item in items) for sensor_id, items in groups.items()}\n'),
        N("tests/test_sensor_means.py", HELP + '''from stationkit.stats import sensor_means


def test_sensor_means():
    readings = [r(1.0, sid="a"), r(2.0, sid="b"), r(3.0, sid="a")]
    assert sensor_means(readings) == {"a": 2.0, "b": 2.0}
'''),
    ]),
    HELP + '''from stationkit import stats


def test_sensor_means():
    readings = [r(1.0, sid="a"), r(2.0, sid="b"), r(3.0, sid="a")]
    assert stats.sensor_means(readings) == {"a": 2.0, "b": 2.0}


def test_new_name():
    assert list(stats.by_sensor([r(1.0, sid="a")])) == ["a"]
''',
)

pair(
    "safe_optional_param", False, "signature extended with an optional argument",
    "One PR adds an optional digits argument to summarize(); the other adds "
    "ReadingStore.summary() calling summarize(readings) with one argument, which is still valid.",
    dict(title="Allow choosing summary precision", edits=[
        R(ST, "def summarize(readings):", "def summarize(readings, digits=None):"),
        R(ST, "    values = [reading.value for reading in readings]\n",
          "    if digits is None:\n        digits = config.SUMMARY_DIGITS\n    values = [reading.value for reading in readings]\n"),
        R(ST, "round(mean(values), config.SUMMARY_DIGITS)", "round(mean(values), digits)"),
        N("tests/test_summary_digits.py", HELP + '''from stationkit.stats import summarize


def test_summary_digits():
    readings = [r(1.0), r(2.0), r(4.0)]
    assert summarize(readings, digits=0)["mean"] == 2.0
    assert summarize(readings, digits=4)["mean"] == 2.3333
'''),
    ]),
    dict(title="Add summary method to ReadingStore", edits=[
        R(STO, "from .parser import parse_batch\n", "from .parser import parse_batch\nfrom .stats import summarize\n"),
        A(STO, "        return [r for r in self.readings(sensor_id) if start <= r.timestamp <= end]\n",
          '\n    def summary(self, sensor_id):\n'
          '        """Count, min, max and mean of one sensor\'s readings."""\n'
          '        return summarize(self.readings(sensor_id))\n'),
        N("tests/test_store_summary.py", HELP + '''from stationkit.store import ReadingStore


def test_store_summary():
    store = ReadingStore()
    store.add_many([r(1.0, ts=1), r(2.0, ts=2), r(4.0, ts=3)])
    assert store.summary("t1")["mean"] == 2.33
    assert store.summary("nope") == {"count": 0}
'''),
    ]),
    HELP + '''from stationkit.stats import summarize
from stationkit.store import ReadingStore


def test_store_summary():
    store = ReadingStore()
    store.add_many([r(1.0, ts=1), r(2.0, ts=2), r(4.0, ts=3)])
    assert store.summary("t1")["mean"] == 2.33
    assert store.summary("t1")["count"] == 3


def test_digits():
    assert summarize([r(1.0), r(2.0), r(4.0)], digits=4)["mean"] == 2.3333
''',
)

pair(
    "safe_identical_edit", False, "same line edited identically by both PRs",
    "Both PRs change the wind entry of VALID_RANGES to exactly the same value (0.0, 115.0); git "
    "merges identical changes cleanly. Their other changes (knots conversions, a new test) do "
    "not interact.",
    dict(title="Raise wind limit and add knots conversion", edits=[
        R(CF, '"wind": (0.0, 75.0),', '"wind": (0.0, 115.0),'),
        A(UN, '    ("km/h", "m/s"): lambda v: v / 3.6,\n',
          '    ("kn", "m/s"): lambda v: v * 0.514444,\n    ("m/s", "kn"): lambda v: v / 0.514444,\n'),
        N("tests/test_knots.py", '''import pytest

from stationkit.models import Reading
from stationkit.units import convert, normalize


def test_knots():
    assert convert(100.0, "kn", "m/s") == pytest.approx(51.4444)
    assert normalize(Reading("w1", "wind", 10.0, 0, "kn")).unit == "m/s"
'''),
    ]),
    dict(title="Raise wind limit to cover tropical cyclones", edits=[
        R(CF, '"wind": (0.0, 75.0),', '"wind": (0.0, 115.0),'),
        N("tests/test_cyclone_wind.py", '''from stationkit.models import Reading
from stationkit.units import in_range


def test_cyclone_gusts_are_valid():
    assert in_range(Reading("w1", "wind", 100.0, 0))
    assert not in_range(Reading("w1", "wind", 116.0, 0))
'''),
    ]),
    '''import pytest

from stationkit.models import Reading
from stationkit.units import convert, in_range, normalize


def test_cyclone_gusts_are_valid():
    assert in_range(Reading("w1", "wind", 100.0, 0))
    assert not in_range(Reading("w1", "wind", 116.0, 0))


def test_knots():
    assert convert(100.0, "kn", "m/s") == pytest.approx(51.4444)
    assert in_range(normalize(Reading("w1", "wind", 200.0, 0, "kn")))
''',
)

pair(
    "safe_const_symbolic", False, "shared constant changed, other PR uses it only by name",
    "One PR raises MAX_BATCH_SIZE from 100 to 250; the other adds batch_count() which reads "
    "config.MAX_BATCH_SIZE at call time and never assumes its value.",
    dict(title="Raise maximum batch size to 250", edits=[
        R(CF, "MAX_BATCH_SIZE = 100", "MAX_BATCH_SIZE = 250"),
    ]),
    dict(title="Add batch_count helper", edits=[
        R(STO, "import json\n", "import json\nimport math\n"),
        A(STO, "    return [items[index:index + size] for index in range(0, len(items), size)]\n",
          '\n\ndef batch_count(lines):\n'
          '    """How many batches ``ingest`` will split ``lines`` into."""\n'
          '    return math.ceil(len(lines) / config.MAX_BATCH_SIZE)\n'),
        N("tests/test_batch_count.py", '''from stationkit import config
from stationkit.store import batch_count, batched


def test_batch_count_matches_batched():
    lines = ["x"] * (config.MAX_BATCH_SIZE * 2 + 1)
    assert batch_count(lines) == 3 == len(batched(lines))
    assert batch_count([]) == 0
'''),
    ]),
    '''from stationkit import config
from stationkit.store import batch_count, batched


def test_batch_count_matches_batched():
    for size in (0, 1, 100, 101, 250, 251, 501):
        lines = ["x"] * size
        assert batch_count(lines) == len(batched(lines))


def test_new_batch_size():
    assert config.MAX_BATCH_SIZE == 250
    assert batch_count(["x"] * 251) == 2
''',
)

pair(
    "safe_ret_tuple", False, "return type changed, but the new caller only uses what both types support",
    "One PR makes ReadingStore.readings() return a tuple instead of a list; the other adds "
    "rate_of_change() which only uses len() and indexing on the result.",
    dict(title="Return readings as an immutable tuple", edits=[
        R(STO, "        return sorted(self._data.get(sensor_id, []), key=lambda reading: reading.timestamp)\n",
          "        items = sorted(self._data.get(sensor_id, []), key=lambda reading: reading.timestamp)\n        return tuple(items)\n"),
        R(STO, '"""All readings for one sensor, oldest first."""', '"""All readings for one sensor, oldest first, as a tuple."""'),
        R(T_STO, 'assert store.readings("nope") == []', 'assert store.readings("nope") == ()'),
    ]),
    dict(title="Add rate of change helper", edits=[
        A(ST, AFTER_COMPLETENESS,
          '\n\ndef rate_of_change(store, sensor_id):\n'
          '    """Change in value per second between a sensor\'s oldest and newest reading."""\n'
          '    items = store.readings(sensor_id)\n'
          '    if len(items) < 2:\n'
          '        return 0.0\n'
          '    first, last = items[0], items[-1]\n'
          '    return (last.value - first.value) / (last.timestamp - first.timestamp)\n'),
        N("tests/test_rate_of_change.py", HELP + '''from stationkit.stats import rate_of_change
from stationkit.store import ReadingStore


def test_rate_of_change():
    store = ReadingStore()
    assert rate_of_change(store, "t1") == 0.0
    store.add_many([r(10.0, ts=0), r(99.0, ts=50), r(16.0, ts=120)])
    assert rate_of_change(store, "t1") == 0.05
'''),
    ]),
    HELP + '''from stationkit.stats import rate_of_change
from stationkit.store import ReadingStore


def test_rate_of_change():
    store = ReadingStore()
    assert rate_of_change(store, "t1") == 0.0
    store.add_many([r(10.0, ts=0), r(99.0, ts=50), r(16.0, ts=120)])
    assert rate_of_change(store, "t1") == 0.05


def test_readings_is_a_tuple():
    assert ReadingStore().readings("t1") == ()
''',
)

pair(
    "safe_default_explicit", False, "default argument changed, but the new caller passes the argument explicitly",
    "One PR changes format_reading's default precision from 1 to 2; the other adds format_table() "
    "which calls format_reading(reading, precision=1) explicitly.",
    dict(title="Show two decimals in formatted readings by default", edits=[
        R(ST, "def format_reading(reading, precision=1):", "def format_reading(reading, precision=2):"),
        R(T_ST,
          '    assert format_reading(r(21.46)) == "t1 21.5 C"\n'
          '    assert format_reading(r(21.46), precision=2) == "t1 21.46 C"\n',
          '    assert format_reading(r(21.46)) == "t1 21.46 C"\n'
          '    assert format_reading(r(21.46), precision=1) == "t1 21.5 C"\n'),
    ]),
    dict(title="Add plain-text table of readings", edits=[
        A(ST, AFTER_FORMAT_READING,
          '\n\ndef format_table(readings):\n'
          '    """One line per reading, values shown with one decimal."""\n'
          '    return "\\n".join(format_reading(reading, precision=1) for reading in readings)\n'),
        N("tests/test_format_table.py", HELP + '''from stationkit.stats import format_table


def test_format_table():
    assert format_table([r(21.46), r(19.0, sid="t2")]) == "t1 21.5 C\\nt2 19.0 C"
    assert format_table([]) == ""
'''),
    ]),
    HELP + '''from stationkit.stats import format_reading, format_table


def test_format_table():
    assert format_table([r(21.46), r(19.0, sid="t2")]) == "t1 21.5 C\\nt2 19.0 C"


def test_default_precision():
    assert format_reading(r(21.46)) == "t1 21.46 C"
''',
)

pair(
    "safe_subclass_override", False, "method behaviour changed, but the new subclass does not rely on it",
    "One PR rewrites ReadingStore.add_many to insert directly instead of calling self.add; the "
    "other adds CountingStore, which overrides add_many itself and only uses the returned count, "
    "so it does not depend on add being called.",
    dict(title="Speed up add_many", edits=FAST_ADD_MANY),
    dict(title="Add CountingStore that tracks batch statistics", edits=[
        A(STO, AFTER_LOAD,
          '\n\nclass CountingStore(ReadingStore):\n'
          '    """ReadingStore that remembers how many batch readings were offered and rejected."""\n'
          '\n'
          '    def __init__(self):\n'
          '        super().__init__()\n'
          '        self.offered = 0\n'
          '        self.rejected = 0\n'
          '\n'
          '    def add_many(self, readings):\n'
          '        readings = list(readings)\n'
          '        added = super().add_many(readings)\n'
          '        self.offered += len(readings)\n'
          '        self.rejected += len(readings) - added\n'
          '        return added\n'),
        N("tests/test_counting_store.py", HELP + '''from stationkit.store import CountingStore


def test_counting_store():
    store = CountingStore()
    assert store.add_many([r(1.0, ts=1), r(2.0, ts=2), r(3.0, ts=2)]) == 2
    assert store.add_many([r(1.0, ts=1), r(4.0, ts=4)]) == 1
    assert (store.offered, store.rejected) == (5, 2)
'''),
    ]),
    HELP + '''from stationkit.store import CountingStore


def test_counting_store():
    store = CountingStore()
    assert store.add_many([r(1.0, ts=1), r(2.0, ts=2), r(3.0, ts=2)]) == 2
    assert store.add_many([r(1.0, ts=1), r(4.0, ts=4)]) == 1
    assert (store.offered, store.rejected) == (5, 2)
    assert [x.timestamp for x in store.readings("t1")] == [1, 2, 4]
    assert len(store) == 3
''',
)

pair(
    "safe_convert_strip", False, "callee changed compatibly + new caller",
    "One PR makes convert() ignore whitespace around unit names; the other adds as_fahrenheit() "
    "which calls convert() with clean unit names. Behaviour for the new caller is unchanged.",
    dict(title="Ignore whitespace around unit names in convert", edits=[
        R(UN, "    if from_unit == to_unit:\n        return value\n",
          "    from_unit, to_unit = from_unit.strip(), to_unit.strip()\n    if from_unit == to_unit:\n        return value\n"),
        N("tests/test_convert_whitespace.py", '''from stationkit.units import convert


def test_convert_ignores_whitespace():
    assert convert(100.0, " C", "F ") == 212.0
    assert convert(5.0, "C ", "C") == 5.0
'''),
    ]),
    dict(title="Add Fahrenheit display helper", edits=[
        A(UN, END_UN,
          '\n\ndef as_fahrenheit(reading):\n'
          '    """Copy of a temperature reading expressed in degrees Fahrenheit."""\n'
          '    value = round(convert(reading.value, reading.unit, "F"), 1)\n'
          '    return replace(reading, value=value, unit="F")\n'),
        N("tests/test_as_fahrenheit.py", '''from stationkit.models import Reading
from stationkit.units import as_fahrenheit


def test_as_fahrenheit():
    shown = as_fahrenheit(Reading("t1", "temp", 21.5, 0))
    assert (shown.value, shown.unit) == (70.7, "F")
    assert as_fahrenheit(Reading("t1", "temp", 0.0, 0)).value == 32.0
'''),
    ]),
    '''from stationkit.models import Reading
from stationkit.units import as_fahrenheit, convert


def test_as_fahrenheit():
    shown = as_fahrenheit(Reading("t1", "temp", 21.5, 0))
    assert (shown.value, shown.unit) == (70.7, "F")


def test_convert_ignores_whitespace():
    assert convert(100.0, " C", "F ") == 212.0
''',
)

pair(
    "safe_param_rename_positional", False, "parameter renamed, but the new caller passes it positionally",
    "One PR renames percentile's second parameter from p to percent; the other adds iqr() in the "
    "same file calling percentile(values, 75) positionally, so the rename does not matter.",
    dict(title="Rename percentile argument p to percent", edits=[
        R(ST, 'def percentile(values, p):\n    """Nearest-rank percentile; ``p`` is between 0 and 100."""',
          'def percentile(values, percent):\n    """Nearest-rank percentile; ``percent`` is between 0 and 100."""'),
        R(ST, "math.ceil(p / 100 * len(ordered))", "math.ceil(percent / 100 * len(ordered))"),
    ]),
    dict(title="Add interquartile range", edits=[
        A(ST, AFTER_COMPLETENESS,
          '\n\ndef iqr(values):\n'
          '    """Interquartile range: 75th minus 25th percentile."""\n'
          '    values = list(values)\n'
          '    return percentile(values, 75) - percentile(values, 25)\n'),
        N("tests/test_iqr.py", '''from stationkit.stats import iqr


def test_iqr():
    assert iqr([1, 2, 3, 4, 5, 6, 7, 8]) == 4
'''),
    ]),
    '''from stationkit.stats import iqr, percentile


def test_iqr():
    assert iqr([1, 2, 3, 4, 5, 6, 7, 8]) == 4


def test_percent_keyword():
    assert percentile([5, 1, 4, 2, 3], percent=50) == 3
''',
)
