from lib_shared.core.constants import DataType
from torch.nn import MSELoss

from lib_ai.data.matrix_data.matrix_data import MatrixData
from lib_ai.scoring.utils.scorable.scorable import scorable


@scorable(name="mse", is_loss=True)
def _mse_scorer(
    y_pred: MatrixData,
    y: MatrixData,
) -> float:
    loss_function = MSELoss()
    loss = loss_function(
        y_pred.to_tensor(dtype=DataType.FLOAT).reshape((-1, 1)),
        y.to_tensor(dtype=DataType.FLOAT).reshape((-1, 1)),
    )
    try:
        loss.backward()
    except Exception:
        ...
    return loss.item()


mse_scorer = _mse_scorer
