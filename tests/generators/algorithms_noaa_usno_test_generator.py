import pandas as pd
from datetime import datetime
from get_solar_data_usno_api import query_usno

data = pd.read_excel("../data/algorithms_NOAA.xlsx")

# Testing Event Time
cases = "Solar Azimuth: NOAA vs USNO"
print(f"-> Generating cases for module: {cases}")


with open("../algorithms/noaa/cases/cases_solar_azimuth_usno.py", "w") as file:
    file.write("from pandas import DatetimeIndex, Timestamp\n")
    file.write("from numpy import array as numpy_array\n\n")
    file.write("from math import radians\n")
    file.write("from zoneinfo import ZoneInfo\n")
    file.write("from pvgis import SolarAzimuth\n")
    file.write("from pvgis.constants import DATA_TYPE_DEFAULT\n")
    file.write("from pvgis.constants import ARRAY_BACKEND_DEFAULT\n")
    file.write("from pvgis import Latitude\n")
    file.write("from pvgis import Longitude\n")
    file.write("from pvgis.constants import RADIANS\n")
    file.write("from pvgis.constants import MINUTES\n\n")

    target_list = []
    file.write("cases = [\n")
    for _, row in data.iterrows():
        year = int(row["YEAR"])
        month = int(row["MONTH"])
        day = int(row["DAY"])
        hour = int(row["HOUR"])
        minutes = int(row["MINUTES"])
        seconds = int(row["SECONDS"])
        latitude = float(row["LATITUDE [RADIANS]"])
        longitude = float(row["LONGITUDE [RADIANS]"])
        timezone = str(row["TIMEZONE"])
        
        latitude_degrees = float(row["LATITUDE [DEGREES]"])
        longitude_degrees = float(row["LONGITUDE [DEGREES]"])

        date = datetime.strptime(f"{year}-{month}-{day} {hour}:{minutes}:{seconds}", "%Y-%m-%d %H:%M:%S")
        target, _, _, _ = query_usno(longitude=longitude_degrees, latitude=latitude_degrees, date=date)
        target_list.append(target)
        if target is not None:
            file.write("    ({\n")
            file.write(f"        \"longitude\": Longitude(value={round(longitude,4)}, unit=RADIANS),\n")
            file.write(f"        \"latitude\": Latitude(value={round(latitude, 4)} , unit=RADIANS),\n")
            file.write(f"        \"timestamps\": DatetimeIndex([Timestamp(year={year}, month={month}, day={day}, hour={hour}, minute={minutes}, second={seconds})]),\n")
            file.write(f"        \"timezone\": ZoneInfo('{timezone}'),\n")
            file.write("        \"apply_atmospheric_refraction\": True,\n")
            file.write("        \"dtype\": DATA_TYPE_DEFAULT,\n")
            file.write("        \"array_backend\": 'ARRAY_BACKEND_DEFAULT',\n")
            file.write("        \"verbose\": 0,\n")
            file.write("        \"log\": 0,\n")
            file.write("    },\n")

            file.write(f"     numpy_array([{round(target,3)}], dtype='float32')),\n")
    file.write("]\n")

    file.write("cases_ids = [\n")
    for (_, row), target in zip(data.iterrows(), target_list):
        if target is not None:
            year = int(row["YEAR"])
            month = int(row["MONTH"])
            day = int(row["DAY"])
            hour = int(row["HOUR"])
            minutes = int(row["MINUTES"])
            seconds = int(row["SECONDS"])
            latitude = float(row["LATITUDE [DEGREES]"])
            longitude = float(row["LONGITUDE [DEGREES]"])

            file.write(f"    'Input: Latitude, Longitude:{latitude:.2f}-{longitude:.2f}_{year}-{month}-{day}T{hour}:{minutes}:{seconds}',\n")
    file.write("]\n")