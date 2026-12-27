"""Tests for AlpacaServer."""

from typing import List

from fastapi.testclient import TestClient

from python_alpaca_server.api.management import Description
from python_alpaca_server.app import AlpacaServer
from python_alpaca_server.device import StateValue
from python_alpaca_server.devices.focuser import Focuser
from python_alpaca_server.devices.observingconditions import ObservingConditions
from python_alpaca_server.devices.safetymonitor import SafetyMonitor


def _server_description() -> Description:
    """Create a test server description."""
    return Description(
        ServerName="Test Server",
        Manufacturer="Test",
        ManufacturerVersion="1.0.0",
        Location="Test Location",
    )


# Minimal concrete implementations for testing


class MockSafetyMonitor(SafetyMonitor):
    """Minimal SafetyMonitor implementation for testing."""

    def __init__(self):
        super().__init__("test-safety-monitor")

    def put_action(self, req):
        return ""

    def put_command_blind(self, req):
        pass

    def put_command_bool(self, req):
        return False

    def put_command_string(self, req):
        return ""

    def get_connected(self, req):
        return True

    def put_connected(self, req):
        pass

    def get_description(self, req):
        return "Test SafetyMonitor"

    def get_driverinfo(self, req):
        return "Test Driver"

    def get_driverversion(self, req):
        return "1.0"

    def get_interfaceversion(self, req):
        return 1

    def get_name(self, req):
        return "Test SafetyMonitor"

    def get_supportedactions(self, req):
        return []

    def get_issafe(self, req):
        return True

    def put_connect(self, req):
        pass

    def put_disconnect(self, req):
        pass

    def get_connecting(self, req):
        return False

    def get_devicestate(self, req) -> List[StateValue]:
        return [StateValue(Name="IsSafe", Value=True)]


class MockObservingConditions(ObservingConditions):
    """Minimal ObservingConditions implementation for testing."""

    def __init__(self):
        super().__init__("test-observing-conditions")

    def put_action(self, req):
        return ""

    def put_command_blind(self, req):
        pass

    def put_command_bool(self, req):
        return False

    def put_command_string(self, req):
        return ""

    def get_connected(self, req):
        return True

    def put_connected(self, req):
        pass

    def get_description(self, req):
        return "Test ObservingConditions"

    def get_driverinfo(self, req):
        return "Test Driver"

    def get_driverversion(self, req):
        return "1.0"

    def get_interfaceversion(self, req):
        return 1

    def get_name(self, req):
        return "Test ObservingConditions"

    def get_supportedactions(self, req):
        return []

    def get_averageperiod(self, req):
        return 0.0

    def put_averageperiod(self, req):
        pass

    def get_cloudcover(self, req):
        return 0.0

    def get_dewpoint(self, req):
        return 0.0

    def get_humidity(self, req):
        return 50.0

    def get_pressure(self, req):
        return 1013.25

    def get_rainrate(self, req):
        return 0.0

    def get_skybrightness(self, req):
        return 0.0

    def get_skyquality(self, req):
        return 0.0

    def get_skytemperature(self, req):
        return 0.0

    def get_starfwhm(self, req):
        return 0.0

    def get_temperature(self, req):
        return 20.0

    def get_winddirection(self, req):
        return 0.0

    def get_windgust(self, req):
        return 0.0

    def get_windspeed(self, req):
        return 0.0

    def put_refresh(self, req):
        pass

    def get_sensordescription(self, req):
        return "Test Sensor"

    def get_timesincelastupdate(self, req):
        return 0.0

    def put_connect(self, req):
        pass

    def put_disconnect(self, req):
        pass

    def get_connecting(self, req):
        return False

    def get_devicestate(self, req) -> List[StateValue]:
        return [StateValue(Name="Temperature", Value=20.0)]


class MockFocuser(Focuser):
    """Minimal Focuser implementation for testing."""

    def __init__(self):
        super().__init__("test-focuser")

    def put_action(self, req):
        return ""

    def put_command_blind(self, req):
        pass

    def put_command_bool(self, req):
        return False

    def put_command_string(self, req):
        return ""

    def get_connected(self, req):
        return True

    def put_connected(self, req):
        pass

    def get_description(self, req):
        return "Test Focuser"

    def get_driverinfo(self, req):
        return "Test Driver"

    def get_driverversion(self, req):
        return "1.0"

    def get_interfaceversion(self, req):
        return 1

    def get_name(self, req):
        return "Test Focuser"

    def get_supportedactions(self, req):
        return []

    def get_absolute(self, req):
        return True

    def get_ismoving(self, req):
        return False

    def get_maxincrement(self, req):
        return 10000

    def get_maxstep(self, req):
        return 50000

    def get_position(self, req):
        return 25000

    def get_stepsize(self, req):
        return 1

    def get_tempcomp(self, req):
        return False

    def put_tempcomp(self, req):
        pass

    def get_tempcompavailable(self, req):
        return False

    def get_temperature(self, req):
        return 20.0

    def put_halt(self, req):
        pass

    def put_move(self, req):
        pass

    def put_connect(self, req):
        pass

    def put_disconnect(self, req):
        pass

    def get_connecting(self, req):
        return False

    def get_devicestate(self, req) -> List[StateValue]:
        return [StateValue(Name="Position", Value=25000)]


def test_devices_are_numbered_separately_for_each_type():
    """configureddevices restarts device numbers at 0 for each device type."""
    server = AlpacaServer(
        _server_description(),
        [MockSafetyMonitor(), MockFocuser(), MockSafetyMonitor()],
    )
    client = TestClient(server.create_app(5555))

    response = client.get("/management/v1/configureddevices")

    assert response.status_code == 200
    assert [(d["DeviceType"], d["DeviceNumber"]) for d in response.json()["Value"]] == [
        ("SafetyMonitor", 0),
        ("Focuser", 0),
        ("SafetyMonitor", 1),
    ]


class TestRouterRegistrationWithTestClient:
    """Integration tests using TestClient to verify routes work end-to-end."""

    def test_observingconditions_endpoint_accessible(self):
        """ObservingConditions endpoint is accessible via HTTP when device is present."""
        server = AlpacaServer(_server_description(), [MockObservingConditions()])
        app = server.create_app(5555)
        client = TestClient(app, raise_server_exceptions=False)

        response = client.get("/api/v1/observingconditions/0/temperature")

        assert response.status_code == 200
        data = response.json()
        assert "Value" in data
        assert data["Value"] == 20.0

    def test_observingconditions_endpoint_not_found_when_absent(self):
        """ObservingConditions endpoint returns 404 when no device is present."""
        server = AlpacaServer(_server_description(), [MockSafetyMonitor()])
        app = server.create_app(5555)
        client = TestClient(app, raise_server_exceptions=False)

        response = client.get("/api/v1/observingconditions/0/temperature")

        # Route shouldn't exist at all, so 404
        assert response.status_code == 404

    def test_safetymonitor_endpoint_accessible(self):
        """SafetyMonitor endpoint is accessible via HTTP when device is present."""
        server = AlpacaServer(_server_description(), [MockSafetyMonitor()])
        app = server.create_app(5555)
        client = TestClient(app, raise_server_exceptions=False)

        response = client.get("/api/v1/safetymonitor/0/issafe")

        assert response.status_code == 200
        data = response.json()
        assert "Value" in data
        assert data["Value"] is True


class TestCommandEndpoints:
    """Tests for the command* endpoints (commandblind, commandbool, commandstring)."""

    def test_commandblind_endpoint_accessible(self):
        """commandblind endpoint is accessible via HTTP when device is present."""
        server = AlpacaServer(_server_description(), [MockSafetyMonitor()])
        app = server.create_app(5555)
        client = TestClient(app, raise_server_exceptions=False)

        response = client.put(
            "/api/v1/safetymonitor/0/commandblind",
            data={"Command": "test", "Raw": "false"},
        )

        assert response.status_code == 200
        data = response.json()
        # ErrorNumber is excluded from response when None (no error)
        assert "ErrorNumber" not in data or data["ErrorNumber"] == 0

    def test_commandbool_endpoint_accessible(self):
        """commandbool endpoint is accessible via HTTP when device is present."""
        server = AlpacaServer(_server_description(), [MockSafetyMonitor()])
        app = server.create_app(5555)
        client = TestClient(app, raise_server_exceptions=False)

        response = client.put(
            "/api/v1/safetymonitor/0/commandbool",
            data={"Command": "test", "Raw": "false"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "Value" in data
        assert data["Value"] is False

    def test_commandstring_endpoint_accessible(self):
        """commandstring endpoint is accessible via HTTP when device is present."""
        server = AlpacaServer(_server_description(), [MockSafetyMonitor()])
        app = server.create_app(5555)
        client = TestClient(app, raise_server_exceptions=False)

        response = client.put(
            "/api/v1/safetymonitor/0/commandstring",
            data={"Command": "test", "Raw": "false"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "Value" in data
        assert data["Value"] == ""

    def test_command_endpoints_work_with_common_router(self):
        """Command endpoints work via the common router for any device type."""
        server = AlpacaServer(_server_description(), [MockFocuser()])
        app = server.create_app(5555)
        client = TestClient(app, raise_server_exceptions=False)

        # Test commandblind via focuser device
        response = client.put(
            "/api/v1/focuser/0/commandblind",
            data={"Command": "test", "Raw": "false"},
        )
        assert response.status_code == 200

        # Test commandbool via focuser device
        response = client.put(
            "/api/v1/focuser/0/commandbool",
            data={"Command": "test", "Raw": "false"},
        )
        assert response.status_code == 200

        # Test commandstring via focuser device
        response = client.put(
            "/api/v1/focuser/0/commandstring",
            data={"Command": "test", "Raw": "false"},
        )
        assert response.status_code == 200
