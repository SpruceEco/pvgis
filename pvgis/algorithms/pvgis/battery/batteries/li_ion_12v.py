"""Built-in 12 V Li-ion battery voltage grid (legacy charge matrix)."""

from pvgis.algorithms.pvgis.battery.batteries.battery_type import battery_type_table

# C-rate, before scaling by battery size. Negative values discharge.
LI_ION_12V_CURRENT = [-0.5, -0.3, -0.1, 0.1, 0.3, 0.5]

# State of charge as a fraction of battery size, before cutoff scaling.
LI_ION_12V_STATE_OF_CHARGE = [
    0.1,
    0.2,
    0.3,
    0.4,
    0.5,
    0.6,
    0.7,
    0.8,
    0.9,
    0.95,
    1.0,
]

# Pack terminal voltage (V) on a current × state-of-charge grid.
# Rows follow LI_ION_12V_CURRENT (C-rate; negative = discharge);
# columns follow LI_ION_12V_STATE_OF_CHARGE (fraction of battery size).
# Example: [0][0] = 12.3576 V at −0.5 C and 10 % SOC.
# scale_charge_matrix later turns the axes into amperes and ampere-hours.
LI_ION_12V_VOLTAGE = [
    [
        12.3576,
        12.6432,
        12.8072,
        12.9092,
        12.9432,
        12.9684,
        13.0144,
        13.0912,
        13.1408,
        13.1872,
        13.4256,
    ],
    [
        12.4816,
        12.7224,
        12.8652,
        12.9752,
        13.0092,
        13.0256,
        13.062,
        13.152,
        13.1992,
        13.2412,
        13.4828,
    ],
    [
        12.6784,
        12.8324,
        12.952,
        13.0708,
        13.086,
        13.1004,
        13.1364,
        13.2488,
        13.2748,
        13.2804,
        13.3024,
    ],
    [
        12.9376,
        13.1232,
        13.264,
        13.3136,
        13.3364,
        13.3408,
        13.3968,
        13.4652,
        13.4916,
        13.5376,
        13.73,
    ],
    [
        13.0224,
        13.2212,
        13.3572,
        13.4012,
        13.41,
        13.4264,
        13.5112,
        13.5496,
        13.6288,
        13.8288,
        14.2288,
    ],
    [
        13.0852,
        13.2644,
        13.406,
        13.464,
        13.476,
        13.4892,
        13.5648,
        13.6132,
        13.7144,
        14.1164,
        14.5988,
    ],
]

LI_ION_12V_BATTERY_TYPE = {
    "id": "LI-ION-12V",
    "nominal_voltage": 12.0,
    "current": LI_ION_12V_CURRENT,
    "state_of_charge": LI_ION_12V_STATE_OF_CHARGE,
    "voltage": LI_ION_12V_VOLTAGE,
}

# Long-form table used by scale_charge_matrix and tests.
LI_ION_12V = battery_type_table(LI_ION_12V_BATTERY_TYPE)
