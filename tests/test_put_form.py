"""PUT endpoints read their parameters from the form body, as Alpaca clients send them."""

import pytest
from fastapi.testclient import TestClient

from python_alpaca_server.api.management import Description
from python_alpaca_server.app import AlpacaServer
from python_alpaca_server.devices.covercalibrator import CoverCalibrator
from python_alpaca_server.devices.dome import Dome
from python_alpaca_server.devices.filterwheel import FilterWheel
from python_alpaca_server.devices.focuser import Focuser
from python_alpaca_server.devices.observingconditions import ObservingConditions
from python_alpaca_server.devices.rotator import Rotator
from python_alpaca_server.devices.switch import Switch


def _recorder(device_class, calls):
    """Create a device that records the name and request of every method call."""

    def record(name):
        return lambda self, req: calls.append((name, req))

    methods = {name: record(name) for name in device_class.__abstractmethods__}
    return type("Recorder", (device_class,), methods)("id")


@pytest.mark.parametrize(
    "device_class, endpoint, form, expected",
    [
        (CoverCalibrator, "calibratoroff", {}, {}),
        (CoverCalibrator, "calibratoron", {"Brightness": "5"}, {"Brightness": 5}),
        (CoverCalibrator, "closecover", {}, {}),
        (CoverCalibrator, "haltcover", {}, {}),
        (CoverCalibrator, "opencover", {}, {}),
        (Dome, "slaved", {"Slaved": "True"}, {"Slaved": True}),
        (Dome, "abortslew", {}, {}),
        (Dome, "closeshutter", {}, {}),
        (Dome, "findhome", {}, {}),
        (Dome, "openshutter", {}, {}),
        (Dome, "park", {}, {}),
        (Dome, "setpark", {}, {}),
        (Dome, "slewtoaltitude", {"Altitude": "45.5"}, {"Altitude": 45.5}),
        (Dome, "slewtoazimuth", {"Azimuth": "90.5"}, {"Azimuth": 90.5}),
        (Dome, "synctoazimuth", {"Azimuth": "90.5"}, {"Azimuth": 90.5}),
        (FilterWheel, "position", {"Position": "2"}, {"Position": 2}),
        (Focuser, "tempcomp", {"TempComp": "True"}, {"TempComp": True}),
        (Focuser, "halt", {}, {}),
        (Focuser, "move", {"Position": "100"}, {"Position": 100}),
        (
            ObservingConditions,
            "averageperiod",
            {"AveragePeriod": "0.5"},
            {"AveragePeriod": 0.5},
        ),
        (ObservingConditions, "refresh", {}, {}),
        (Rotator, "reverse", {"Reverse": "True"}, {"Reverse": True}),
        (Rotator, "halt", {}, {}),
        (Rotator, "move", {"Position": "10.5"}, {"Position": 10.5}),
        (Rotator, "moveabsolute", {"Position": "10.5"}, {"Position": 10.5}),
        (Rotator, "movemechanical", {"Position": "10.5"}, {"Position": 10.5}),
        (Rotator, "sync", {"Position": "10.5"}, {"Position": 10.5}),
        (Switch, "setswitch", {"Id": "1", "State": "True"}, {"Id": 1, "State": True}),
        (Switch, "setswitchname", {"Id": "1", "Name": "a"}, {"Id": 1, "Name": "a"}),
        (
            Switch,
            "setswitchvalue",
            {"Id": "1", "Value": "2.5"},
            {"Id": 1, "Value": 2.5},
        ),
        (Switch, "cancelasync", {"Id": "1"}, {"Id": 1}),
        (Switch, "setasync", {"Id": "1", "State": "True"}, {"Id": 1, "State": True}),
        (Switch, "setasyncvalue", {"Id": "1", "Value": "2.5"}, {"Id": 1, "Value": 2.5}),
    ],
)
def test_put_reads_form_body(device_class, endpoint, form, expected):
    calls = []
    device = _recorder(device_class, calls)
    description = Description(
        ServerName="Test", Manufacturer="Test", ManufacturerVersion="1", Location="Test"
    )
    client = TestClient(AlpacaServer(description, [device]).create_app(5555))

    response = client.put(
        f"/api/v1/{device_class.__name__.lower()}/0/{endpoint}",
        data={**form, "ClientID": "3", "ClientTransactionID": "9"},
    )

    assert response.status_code == 200, response.text
    assert response.json()["ClientTransactionID"] == 9
    ((name, req),) = calls
    assert name == f"put_{endpoint}"
    assert {key: getattr(req, key) for key in expected} == expected
