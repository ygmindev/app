from lib_quant.market.models.field_definition.date_field import DateField

AS_OF_DATE_FIELD = DateField(
    name="as_of_date",
    description="quote date string, or null",
    synonyms=(
        "as_of",
        "date",
        "new_date",
        "previousdaydate",
        "effective_date",
        "effectivedate",
        "last_time",
        "updated_at",
        "price_date",
        "timestamp",
    ),
)
