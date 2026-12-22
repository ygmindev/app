from lib_shared.core.utils.base_model import BaseModel
from lib_shared.path.utils.from_working import from_working


class FileConfigModel(BaseModel):
    cacheDir: str  # noqa: N815


file_config = FileConfigModel(
    cacheDir=from_working("_cache"),
)
