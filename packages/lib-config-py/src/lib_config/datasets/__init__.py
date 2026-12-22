from os.path import join

from lib_config.file import file_config
from lib_shared.core.utils.base_model import BaseModel


class DatasetsConfigModel(BaseModel):
    path: str


datasets_config = DatasetsConfigModel(
    path=join(file_config.cacheDir, "datasets"),
)
