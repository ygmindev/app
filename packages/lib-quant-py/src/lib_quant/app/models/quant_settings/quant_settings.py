from lib_quant.datetime.models.calendar.calendar import Calendar
from lib_shared.core.utils.field.field import Field
from lib_shared.settings.utils.settings.settings import Settings


class QuantSettings(Settings):
    calendar: Calendar = Field(default_factory=Calendar)
