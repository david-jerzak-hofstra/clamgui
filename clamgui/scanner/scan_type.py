from enum import Enum


class ScanType(Enum):
    CLAMAV = 0
    VIRUSTOTAL = 1
    BOTH = 2