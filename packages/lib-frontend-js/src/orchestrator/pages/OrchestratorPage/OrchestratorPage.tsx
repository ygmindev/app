import { Tile } from '@lib/frontend/core/components/Tile/Tile';
import { Wrapper } from '@lib/frontend/core/components/Wrapper/Wrapper';
import { type LFCModel } from '@lib/frontend/core/core.models';
import { DataBoundary } from '@lib/frontend/data/components/DataBoundary/DataBoundary';
import { WorkflowTitle } from '@lib/frontend/orchestrator/components/WorkflowTitle/WorkflowTitle';
import { useWorkflowResource } from '@lib/frontend/orchestrator/hooks/useWorkflowResource/useWorkflowResource';
import { type OrchestratorPagePropsModel } from '@lib/frontend/orchestrator/pages/OrchestratorPage/OrchestratorPage.models';
import { useLayoutStyles } from '@lib/frontend/style/hooks/useLayoutStyles/useLayoutStyles';

export const OrchestratorPage: LFCModel<OrchestratorPagePropsModel> = ({ ...props }) => {
  const { wrapperProps } = useLayoutStyles({ props });
  const { getMany } = useWorkflowResource();
  return (
    <DataBoundary
      {...wrapperProps}
      id="workflows"
      p
      query={getMany}>
      {(result) => (
        <Wrapper s>
          {result?.data?.result?.items?.map((v) => (
            <Tile key={v._id}>
              <WorkflowTitle workflow={v} />
            </Tile>
          ))}
        </Wrapper>
      )}
    </DataBoundary>
  );
};
