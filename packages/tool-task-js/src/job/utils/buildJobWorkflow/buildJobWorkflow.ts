import {
  type BuildJobWorkflowModel,
  type BuildJobWorkflowParamsModel,
} from '@tool/task/job/utils/buildJobWorkflow/buildJobWorkflow.models';
import uniq from 'lodash/uniq';
import { Document, Scalar } from 'yaml';

const CHECKOUT = 'actions/checkout@11d5960a326750d5838078e36cf38b85af677262';

export const buildJobWorkflow = ({
  jobs,
  timezone,
}: BuildJobWorkflowParamsModel): BuildJobWorkflowModel => {
  const checkoutUses = new Scalar(CHECKOUT);
  checkoutUses.comment = ' v4';

  const doc = new Document({
    concurrency: {
      'cancel-in-progress': false,
      group: "jobs-${{ github.event.schedule || inputs.jobs || 'all' }}",
    },
    jobs: {
      run: {
        'runs-on': 'ubuntu-latest',
        steps: [
          { uses: checkoutUses, with: { 'persist-credentials': false } },
          { uses: './.github/actions/setup' },
          {
            env: {
              JOBS: '${{ inputs.jobs }}',
              SCHEDULE: '${{ github.event.schedule }}',
              SERVER_APP_OPENROUTER_SECRET: '${{ secrets.SERVER_APP_OPENROUTER_SECRET }}',
              SERVER_DB_MONGO_NAME: '${{ secrets.SERVER_DB_MONGO_NAME }}',
              SERVER_DB_MONGO_PASSWORD: '${{ secrets.SERVER_DB_MONGO_PASSWORD }}',
              SERVER_DB_MONGO_URL: '${{ secrets.SERVER_DB_MONGO_URL }}',
              SERVER_DB_MONGO_USERNAME: '${{ secrets.SERVER_DB_MONGO_USERNAME }}',
              SERVER_FRED_API_KEY: '${{ secrets.SERVER_FRED_API_KEY }}',
            },
            name: 'Run jobs',
            run: [
              'pnpm run run jobDispatch \\',
              '  --jobs="$JOBS" \\',
              '  --schedule="$SCHEDULE" \\',
              '  --environment=production \\',
              '  --no-interactive',
              '',
            ].join('\n'),
          },
        ],
        'timeout-minutes': 30,
      },
    },
    name: 'jobs',
    on: {
      schedule: uniq(jobs.map(({ cron }) => cron)).map((cron) => ({
        cron: Object.assign(new Scalar(cron), { type: Scalar.QUOTE_SINGLE }),
        timezone,
      })),
      workflow_dispatch: {
        inputs: {
          jobs: {
            description: 'Comma-separated jobs (leave blank to run all)',
            required: false,
            type: 'string',
          },
        },
      },
    },
    permissions: { contents: 'read' },
  });

  return doc.toString({ lineWidth: 0 });
};
