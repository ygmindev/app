from os.path import join

from lib_shared.core.utils.base_model import BaseModel

from lib_config.file import file_config


class DatasetsConfigModel(BaseModel):
    path: str


datasets_config = DatasetsConfigModel(
    path=join(file_config.cacheDir, "datasets"),
)
