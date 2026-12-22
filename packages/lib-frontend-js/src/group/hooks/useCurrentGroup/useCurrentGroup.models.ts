import { type GroupModel } from '@lib/model/group/Group/Group.models';
import { type PartialModel } from '@lib/shared/core/core.models';

export type UseCurrentGroupModel = PartialModel<GroupModel> | null | undefined;
