from enum import Enum


class PhotovoltaicModulePerformanceModel(str, Enum):
    none = None
    iv = "IV"
    king = "Huld 2011"


class AnalysisLevel(str, Enum):
    Minimal = "Minimal"
    Simple = "Simple"
    Advanced = "Advanced"
    Extended = "Extended"
    NoneValue = "None"


class Frequency(str, Enum):
    Yearly = "Yearly"
    Monthly = "Monthly"
    Weekly = "Weekly"
    Daily = "Daily"
    Hourly = "Hourly"
    Minutely = "Minutely"
