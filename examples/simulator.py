"""Simulated devices for every device type the server supports.

Run it with ``python examples/simulator.py [port]``. The port defaults to 8000.
State is kept in memory, and moves take a few seconds to finish.
"""

import sys
import time
from datetime import datetime, timezone

import uvicorn

from python_alpaca_server.api.management import Description
from python_alpaca_server.app import AlpacaServer
from python_alpaca_server.device import StateValue
from python_alpaca_server.devices.covercalibrator import (
    CalibratorState,
    CoverCalibrator,
    CoverState,
)
from python_alpaca_server.devices.dome import Dome, ShutterState
from python_alpaca_server.devices.filterwheel import FilterWheel
from python_alpaca_server.devices.focuser import Focuser
from python_alpaca_server.devices.observingconditions import ObservingConditions
from python_alpaca_server.devices.rotator import Rotator
from python_alpaca_server.devices.safetymonitor import SafetyMonitor
from python_alpaca_server.devices.switch import Switch
from python_alpaca_server.errors import (
    ActionNotImplemented,
    InvalidOperationError,
    InvalidValueError,
    NotConnectedError,
    NotImplementedError,
)


class Motion:
    """A number that moves to its target at a steady speed."""

    def __init__(self, value):
        self.start = self.target = value
        self.started = 0.0
        self.seconds = 0.0

    @property
    def moving(self):
        return time.monotonic() < self.started + self.seconds

    @property
    def value(self):
        if not self.moving:
            return self.target
        done = (time.monotonic() - self.started) / self.seconds
        return self.start + (self.target - self.start) * done

    def move(self, target, seconds):
        self.start = self.value
        self.target = target
        self.started = time.monotonic()
        self.seconds = seconds

    def stop(self):
        self.target = self.value
        self.seconds = 0.0


def constant(value):
    """Create a getter that returns a fixed value while connected."""

    def getter(self, req):
        self.check_connected(req)
        return value

    return getter


class SimulatedDevice:
    """The members every device type shares."""

    interface_version = 1
    state_names = ()

    def __init__(self):
        self.name = f"Simulated {type(self).__name__[len('Simulated'):]}"
        super().__init__(self.name.lower().replace(" ", "-"))
        self.connected = False

    def check_connected(self, req):
        if not self.connected:
            raise NotConnectedError(req)

    def put_action(self, req):
        raise ActionNotImplemented(req)

    def put_command_blind(self, req):
        raise NotImplementedError(req)

    def put_command_bool(self, req):
        raise NotImplementedError(req)

    def put_command_string(self, req):
        raise NotImplementedError(req)

    def get_connected(self, req):
        return self.connected

    def put_connected(self, req):
        self.connected = req.Connected

    def put_connect(self, req):
        self.connected = True

    def put_disconnect(self, req):
        self.connected = False

    def get_connecting(self, req):
        return False

    def get_description(self, req):
        return self.name

    def get_driverinfo(self, req):
        return "python-alpaca-server simulator"

    def get_driverversion(self, req):
        return "1.0"

    def get_interfaceversion(self, req):
        return self.interface_version

    def get_name(self, req):
        return self.name

    def get_supportedactions(self, req):
        return []

    def get_devicestate(self, req):
        self.check_connected(req)
        states = [
            StateValue(Name=name, Value=getattr(self, f"get_{name.lower()}")(req))
            for name in self.state_names
        ]
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return states + [StateValue(Name="TimeStamp", Value=now)]


class SimulatedSafetyMonitor(SimulatedDevice, SafetyMonitor):
    interface_version = 3
    state_names = ("IsSafe",)

    def get_issafe(self, req):
        return self.connected


class SimulatedFocuser(SimulatedDevice, Focuser):
    interface_version = 4
    state_names = ("IsMoving", "Position", "Temperature")
    max_step = 50000

    get_absolute = constant(True)
    get_maxincrement = constant(max_step)
    get_maxstep = constant(max_step)
    get_stepsize = constant(1.5)
    get_tempcompavailable = constant(True)
    get_temperature = constant(12.5)

    def __init__(self):
        super().__init__()
        self.position = Motion(25000)
        self.tempcomp = False

    def get_ismoving(self, req):
        self.check_connected(req)
        return self.position.moving

    def get_position(self, req):
        self.check_connected(req)
        return round(self.position.value)

    def get_tempcomp(self, req):
        self.check_connected(req)
        return self.tempcomp

    def put_tempcomp(self, req):
        self.check_connected(req)
        self.tempcomp = req.TempComp

    def put_halt(self, req):
        self.check_connected(req)
        self.position.stop()

    def put_move(self, req):
        self.check_connected(req)
        self.position.move(min(max(req.Position, 0), self.max_step), seconds=1)


class SimulatedFilterWheel(SimulatedDevice, FilterWheel):
    interface_version = 3
    state_names = ("Position",)

    get_names = constant(["L", "R", "G", "B"])
    get_focusoffsets = constant([0, 10, 20, 30])

    def __init__(self):
        super().__init__()
        self.slot = Motion(0)

    def get_position(self, req):
        self.check_connected(req)
        return -1 if self.slot.moving else self.slot.value

    def put_position(self, req):
        self.check_connected(req)
        if not 0 <= req.Position < 4:
            raise InvalidValueError(req)
        self.slot.move(req.Position, seconds=1)


class SimulatedRotator(SimulatedDevice, Rotator):
    interface_version = 4
    state_names = ("IsMoving", "MechanicalPosition", "Position")

    get_canreverse = constant(True)
    get_stepsize = constant(0.1)

    def __init__(self):
        super().__init__()
        self.mechanical = Motion(0.0)
        self.sync_offset = 0.0
        self.target = 0.0
        self.reverse = False

    def get_ismoving(self, req):
        self.check_connected(req)
        return self.mechanical.moving

    def get_mechanicalposition(self, req):
        self.check_connected(req)
        return self.mechanical.value % 360

    def get_position(self, req):
        self.check_connected(req)
        return (self.mechanical.value + self.sync_offset) % 360

    def get_targetposition(self, req):
        self.check_connected(req)
        return self.target

    def get_reverse(self, req):
        self.check_connected(req)
        return self.reverse

    def put_reverse(self, req):
        self.check_connected(req)
        self.reverse = req.Reverse

    def put_halt(self, req):
        self.check_connected(req)
        self.mechanical.stop()

    def check_angle(self, req):
        self.check_connected(req)
        if not 0 <= req.Position < 360:
            raise InvalidValueError(req)

    def move_to(self, position):
        self.target = position % 360
        self.mechanical.move((self.target - self.sync_offset) % 360, seconds=1)

    def put_move(self, req):
        self.check_connected(req)
        if not -360 < req.Position < 360:
            raise InvalidValueError(req)
        self.move_to(self.mechanical.value + self.sync_offset + req.Position)

    def put_moveabsolute(self, req):
        self.check_angle(req)
        self.move_to(req.Position)

    def put_movemechanical(self, req):
        self.check_angle(req)
        self.move_to(req.Position + self.sync_offset)

    def put_sync(self, req):
        self.check_angle(req)
        self.sync_offset = req.Position - self.mechanical.value
        self.target = req.Position


class SimulatedCoverCalibrator(SimulatedDevice, CoverCalibrator):
    interface_version = 2
    state_names = (
        "Brightness",
        "CalibratorState",
        "CoverState",
        "CalibratorChanging",
        "CoverMoving",
    )
    max_brightness = 255

    get_maxbrightness = constant(max_brightness)
    get_calibratorchanging = constant(False)

    def __init__(self):
        super().__init__()
        self.cover = Motion(0)
        self.calibrator = CalibratorState.Off
        self.brightness = 0

    def get_brightness(self, req):
        self.check_connected(req)
        return self.brightness

    def get_calibratorstate(self, req):
        self.check_connected(req)
        return self.calibrator

    def get_covermoving(self, req):
        self.check_connected(req)
        return self.cover.moving

    def get_coverstate(self, req):
        self.check_connected(req)
        if self.cover.moving:
            return CoverState.Moving
        ends = {0: CoverState.Closed, 1: CoverState.Open}
        return ends.get(self.cover.value, CoverState.Unknown)

    def put_calibratoroff(self, req):
        self.check_connected(req)
        self.calibrator = CalibratorState.Off
        self.brightness = 0

    def put_calibratoron(self, req):
        self.check_connected(req)
        if not 0 <= req.Brightness <= self.max_brightness:
            raise InvalidValueError(req)
        self.calibrator = CalibratorState.Ready
        self.brightness = req.Brightness

    def put_opencover(self, req):
        self.check_connected(req)
        self.cover.move(1, seconds=3)

    def put_closecover(self, req):
        self.check_connected(req)
        self.cover.move(0, seconds=3)

    def put_haltcover(self, req):
        self.check_connected(req)
        self.cover.stop()


class SimulatedDome(SimulatedDevice, Dome):
    interface_version = 3
    state_names = (
        "Altitude",
        "AtHome",
        "AtPark",
        "Azimuth",
        "ShutterStatus",
        "Slewing",
    )

    get_canfindhome = constant(True)
    get_canpark = constant(True)
    get_cansetaltitude = constant(True)
    get_cansetazimuth = constant(True)
    get_cansetpark = constant(True)
    get_cansetshutter = constant(True)
    get_canslave = constant(False)
    get_cansyncazimuth = constant(True)
    get_slaved = constant(False)

    def __init__(self):
        super().__init__()
        self.azimuth = Motion(0.0)
        self.altitude = Motion(0.0)
        self.shutter = Motion(0)
        self.park_azimuth = 90.0
        self.parked = False
        self.homed = False

    def get_altitude(self, req):
        self.check_connected(req)
        return self.altitude.value

    def get_azimuth(self, req):
        self.check_connected(req)
        return self.azimuth.value

    def get_athome(self, req):
        self.check_connected(req)
        return self.homed and not self.azimuth.moving

    def get_atpark(self, req):
        self.check_connected(req)
        return self.parked and not self.azimuth.moving

    def get_slewing(self, req):
        self.check_connected(req)
        return self.azimuth.moving or self.altitude.moving or self.shutter.moving

    def get_shutterstatus(self, req):
        self.check_connected(req)
        if self.shutter.moving:
            return ShutterState.Opening if self.shutter.target else ShutterState.Closing
        ends = {0: ShutterState.Closed, 1: ShutterState.Open}
        return ends.get(self.shutter.value, ShutterState.Error)

    def put_slaved(self, req):
        self.check_connected(req)
        if req.Slaved:
            raise NotImplementedError(req)

    def put_abortslew(self, req):
        self.check_connected(req)
        self.azimuth.stop()
        self.altitude.stop()
        self.shutter.stop()

    def put_openshutter(self, req):
        self.check_connected(req)
        self.shutter.move(1, seconds=1)

    def put_closeshutter(self, req):
        self.check_connected(req)
        self.shutter.move(0, seconds=1)

    def slew(self, azimuth, parked=False, homed=False):
        self.azimuth.move(azimuth, seconds=5)
        self.parked = parked
        self.homed = homed

    def put_findhome(self, req):
        self.check_connected(req)
        self.slew(0.0, homed=True)

    def put_park(self, req):
        self.check_connected(req)
        self.slew(self.park_azimuth, parked=True)

    def put_setpark(self, req):
        self.check_connected(req)
        self.park_azimuth = self.azimuth.value
        self.parked = True

    def put_slewtoaltitude(self, req):
        self.check_connected(req)
        if not 0 <= req.Altitude <= 90:
            raise InvalidValueError(req)
        if self.shutter.value != 1:
            raise InvalidOperationError(req)
        self.altitude.move(req.Altitude, seconds=5)

    def check_azimuth(self, req):
        self.check_connected(req)
        if not 0 <= req.Azimuth < 360:
            raise InvalidValueError(req)

    def put_slewtoazimuth(self, req):
        self.check_azimuth(req)
        self.slew(req.Azimuth)

    def put_synctoazimuth(self, req):
        self.check_azimuth(req)
        self.azimuth = Motion(req.Azimuth)
        self.parked = self.homed = False


class SimulatedObservingConditions(SimulatedDevice, ObservingConditions):
    interface_version = 2
    state_names = (
        "CloudCover",
        "DewPoint",
        "Humidity",
        "Pressure",
        "RainRate",
        "SkyBrightness",
        "SkyQuality",
        "SkyTemperature",
        "StarFWHM",
        "Temperature",
        "WindDirection",
        "WindGust",
        "WindSpeed",
    )

    get_cloudcover = constant(10.0)
    get_dewpoint = constant(5.0)
    get_humidity = constant(60.0)
    get_pressure = constant(1013.0)
    get_rainrate = constant(0.0)
    get_skybrightness = constant(0.1)
    get_skyquality = constant(21.5)
    get_skytemperature = constant(-20.0)
    get_starfwhm = constant(2.0)
    get_temperature = constant(12.8)
    get_winddirection = constant(180.0)
    get_windgust = constant(4.0)
    get_windspeed = constant(2.0)

    def __init__(self):
        super().__init__()
        self.average_period = 0.0
        self.updated = time.monotonic()

    def get_averageperiod(self, req):
        self.check_connected(req)
        return self.average_period

    def put_averageperiod(self, req):
        self.check_connected(req)
        if req.AveragePeriod < 0:
            raise InvalidValueError(req)
        self.average_period = req.AveragePeriod

    def put_refresh(self, req):
        self.check_connected(req)
        self.updated = time.monotonic()

    def is_sensor(self, name):
        return name.lower() in (sensor.lower() for sensor in self.state_names)

    def get_sensordescription(self, req):
        self.check_connected(req)
        if not self.is_sensor(req.SensorName):
            raise InvalidValueError(req)
        return f"Simulated {req.SensorName}"

    def get_timesincelastupdate(self, req):
        self.check_connected(req)
        # An empty name asks for the most recent update of any sensor.
        if req.SensorName and not self.is_sensor(req.SensorName):
            raise InvalidValueError(req)
        return time.monotonic() - self.updated


class SwitchChannel:
    def __init__(self, name, maximum, step, value, writable=True):
        self.name = name
        self.minimum = 0.0
        self.maximum = maximum
        self.step = step
        self.output = Motion(value)
        self.writable = writable


class SimulatedSwitch(SimulatedDevice, Switch):
    interface_version = 3

    def __init__(self):
        super().__init__()
        self.channels = [
            SwitchChannel("Relay", maximum=1.0, step=1.0, value=0.0),
            SwitchChannel("Dimmer", maximum=100.0, step=1.0, value=50.0),
            SwitchChannel(
                "Voltage", maximum=15.0, step=0.1, value=12.0, writable=False
            ),
        ]

    def channel(self, req):
        self.check_connected(req)
        if not 0 <= req.Id < len(self.channels):
            raise InvalidValueError(req)
        return self.channels[req.Id]

    def writable_channel(self, req):
        channel = self.channel(req)
        if not channel.writable:
            raise NotImplementedError(req)
        return channel

    def get_maxswitch(self, req):
        self.check_connected(req)
        return len(self.channels)

    def get_canwrite(self, req):
        return self.channel(req).writable

    def get_canasync(self, req):
        return self.channel(req).writable

    def get_getswitch(self, req):
        channel = self.channel(req)
        return channel.output.value > channel.minimum

    def get_getswitchdescription(self, req):
        return f"{self.channel(req).name} switch"

    def get_getswitchname(self, req):
        return self.channel(req).name

    def get_getswitchvalue(self, req):
        return self.channel(req).output.value

    def get_minswitchvalue(self, req):
        return self.channel(req).minimum

    def get_maxswitchvalue(self, req):
        return self.channel(req).maximum

    def get_switchstep(self, req):
        return self.channel(req).step

    def get_statechangecomplete(self, req):
        return not self.channel(req).output.moving

    def set_state(self, req, seconds):
        channel = self.writable_channel(req)
        target = channel.maximum if req.State else channel.minimum
        channel.output.move(target, seconds)

    def set_value(self, req, seconds):
        channel = self.writable_channel(req)
        if not channel.minimum <= req.Value <= channel.maximum:
            raise InvalidValueError(req)
        channel.output.move(req.Value, seconds)

    def put_setswitch(self, req):
        self.set_state(req, seconds=0)

    def put_setswitchvalue(self, req):
        self.set_value(req, seconds=0)

    def put_setasync(self, req):
        self.set_state(req, seconds=2)

    def put_setasyncvalue(self, req):
        self.set_value(req, seconds=2)

    def put_cancelasync(self, req):
        self.writable_channel(req).output.stop()

    def put_setswitchname(self, req):
        self.channel(req).name = req.Name

    def get_devicestate(self, req):
        states = super().get_devicestate(req)
        for i, channel in enumerate(self.channels):
            value = channel.output.value
            states += [
                StateValue(Name=f"GetSwitch{i}", Value=value > channel.minimum),
                StateValue(Name=f"GetSwitchValue{i}", Value=value),
                StateValue(
                    Name=f"StateChangeComplete{i}", Value=not channel.output.moving
                ),
            ]
        return states


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    description = Description(
        ServerName="Simulator",
        Manufacturer="python-alpaca-server",
        ManufacturerVersion="1.0",
        Location="Memory",
    )
    devices = [
        SimulatedSafetyMonitor(),
        SimulatedFocuser(),
        SimulatedFilterWheel(),
        SimulatedRotator(),
        SimulatedCoverCalibrator(),
        SimulatedDome(),
        SimulatedObservingConditions(),
        SimulatedSwitch(),
    ]
    app = AlpacaServer(description, devices).create_app(port)
    uvicorn.run(app, host="0.0.0.0", port=port)
