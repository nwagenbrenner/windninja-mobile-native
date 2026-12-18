"""Prepare a private HRRR integration test using a server-owned DEM."""
import argparse
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


def config(dem, zone, output, forecast=None, valid=None):
    ZoneInfo(zone)
    if (forecast is None) != (valid is None):
        raise ValueError("Provide both a cached forecast and UTC valid hour")
    options = dict(num_threads=4, elevation_file=Path(dem).resolve(strict=True),
                   initialization_method="wxModelInitialization", time_zone=zone,
                   output_wind_height=20, units_output_wind_height="ft",
                   momentum_flag="true", diurnal_winds="true", mesh_choice="coarse",
                   output_speed_units="mph",
                   write_ascii_output="true", output_path=Path(output).resolve())
    if forecast is None:
        options.update(wx_model_type="NOMADS-HRRR-CONUS-3-KM", forecast_duration=18)
    else:
        instant = datetime.strptime(valid, "%Y-%m-%dT%HZ")
        options.update(forecast_filename=Path(forecast).resolve(strict=True),
                       forecast_time=instant.strftime("%Y%m%dT%H%M%S"))
    if any(c in str(v) for v in options.values() for c in "\r\n"):
        raise ValueError("Invalid configuration value")
    return "".join(f"{k} = {v}\n" for k, v in options.items())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dem", type=Path)
    p.add_argument("zone")
    p.add_argument("output", type=Path)
    p.add_argument("--forecast", type=Path)
    p.add_argument("--valid", help="UTC hour, e.g. 2026-06-01T18Z")
    args = p.parse_args()
    contents = config(**vars(args))
    args.output.mkdir(parents=True, exist_ok=False)
    path = args.output / "hrrr.cfg"
    path.write_text(contents)
    print(path)
