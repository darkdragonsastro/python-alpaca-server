## 3.0.0 (2026-12-27)

### BREAKING CHANGE

- Python 3.8 and 3.9 are no longer supported. The fastapi[standard] extras, such as uvloop and the fastapi command, are no longer installed.
- connected, action and the command endpoints return 400 when a parameter name is missing or in the wrong case.

### Fix

- upgrade fastapi, starlette and python-multipart to patched versions (#26)

## 2.0.2 (2026-12-27)

### Fix

- read PUT parameters from the form body (#27)

## 2.0.1 (2026-12-26)

### Fix

- remove unused watchfiles constraint so Python 3.14 can install (#23)

## 2.0.0 (2026-01-09)

### BREAKING CHANGE

- Device implementations must now implement put_connect(),
put_disconnect(), get_connecting(), and get_devicestate() methods.

### Feat

- add Platform 7 common endpoints (connect, disconnect, connecting, devicestate)

## 1.3.0 (2026-01-09)

### Feat

- **switch**: add ISwitchV3 async endpoints
- **covercalibrator**: add ICoverCalibratorV2 async endpoints (#18)
- add command* router endpoints to common API (#17)

### Fix

- change Focuser.stepsize return type from int to float (#16)

## 1.2.0 (2026-01-09)

### Feat

- add switchstep property to Switch device (#7)

## 1.1.0 (2026-01-08)

### Feat

- add standardized Makefile targets and unit tests

### Fix

- register all device-type routers conditionally (#4)

## 1.0.4 (2024-10-07)

### Fix

- don't use "reuse_port" option

## 1.0.3 (2024-09-19)

### Fix

- update documentation in readme

## 1.0.2 (2024-09-19)

### Fix

- relax python requirements down to 3.8

## 1.0.1 (2024-09-18)

### Fix

- import in docs

## 1.0.0 (2024-09-18)

## 0.4.0 (2024-09-18)

### Feat

- switch api
- switch api
- rotator api
- observingconditions api
- focuser api
- filterwheel api
- dome api
- covercalibrator api

### Fix

- consistent naming
- consistent naming
- make commit
- code cleanup

## 0.3.0 (2024-09-18)

### Feat

- unfinished base classes fro Camera and Telescope
- add Switch base class
- add Rotator base class
- add ObservingConditions base class
- add Focuser base class
- add FilterWheel base class
- add FilterWheel base class
- add CoverCalibrator base class

### Fix

- linting
- return values for put requests
- make server description editable

### Refactor

- api routes
- move api code to its own package
- reuse validators
- moves devices to their own package

## 0.2.1 (2024-09-18)

### Fix

- path error handling
- update validation
- cleanup and fixing conformu issues

## 0.2.0 (2024-09-17)

### Feat

- initial creation of python-alpaca-server
