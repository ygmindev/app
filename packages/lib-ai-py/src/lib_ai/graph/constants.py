from enum import StrEnum


class GraphNodeType(StrEnum):
    START = "START"
    END = "END"


class ChildTopology(StrEnum):
    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
