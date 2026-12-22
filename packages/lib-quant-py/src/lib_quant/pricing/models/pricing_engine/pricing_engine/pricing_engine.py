from lib_quant.datetime.models.calendar.calendar import Calendar
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field


class PricingEngine(BaseModel):
    calendar: Calendar = Field(default_factory=Calendar)
