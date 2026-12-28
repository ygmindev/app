from enum import StrEnum


class DerivativeLogicSection(StrEnum):
    SHORT_TERM = "Short Term Rates"
    SWAP_ANNUAL = "SOFR Swap Rates (Annual)"
    TREASURY = "Treasuries"
