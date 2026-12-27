from enum import StrEnum

MARKET_DATASET_RESOURCE_NAME = "Dataset"


class DatasetRunStatus(StrEnum):
    FAILURE = "FAILURE"
    SUCCESS = "SUCCESS"
