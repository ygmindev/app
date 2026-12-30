const mockClient = { run: jest.fn(), stop: jest.fn() };
const mockRepository = { create: jest.fn(), get: jest.fn(), remove: jest.fn(), update: jest.fn() };

jest.mock('@lib/backend/orchestrator/utils/getClient/getClient', () => ({
  getClient: async () => mockClient,
}));

import { DATABASE_TYPE } from '@lib/backend/database/database.constants';
import { Database } from '@lib/backend/database/utils/Database/Database';
import { JOB_STATUS, JOB_TYPE } from '@lib/model/orchestrator/Job/Job.constants';
import { JobImplementation } from '@lib/model/orchestrator/Job/JobImplementation/JobImplementation';
import { Container } from '@lib/shared/core/utils/Container/Container';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ JobImplementation });

describe(displayName, () => {
  const name = 'pingWorkflow';
  const type = JOB_TYPE.WORKFLOW;
  let jobs: JobImplementation;

  beforeAll(() => {
    Container.set(
      Database,
      { getRepository: () => mockRepository } as unknown as Database,
      DATABASE_TYPE.MONGO,
    );
    jobs = Container.get(JobImplementation);
  });

  beforeEach(() => {
    jest.resetAllMocks();
    mockRepository.create.mockImplementation(async ({ form }) => ({
      result: { ...form, _id: 'id' },
    }));
    mockRepository.update.mockResolvedValue({ result: {} });
  });

  test('saves a job before starting it, and ignores other fields of the caller', async () => {
    mockClient.run.mockImplementation(async () => {
      expect(mockRepository.create).toHaveBeenCalledTimes(1);
    });
    await jobs.create({
      form: {
        _id: '6448881dd34cb0fcb6734acf',
        name,
        params: { a: 1 },
        status: JOB_STATUS.SUCCESS,
        type,
      },
    });
    expect(mockRepository.create.mock.calls[0][0]).toStrictEqual({
      form: { name, params: { a: 1 }, status: JOB_STATUS.STARTED, type },
    });
    expect(mockClient.run).toHaveBeenCalledWith({
      id: 'id',
      params: { a: 1 },
      workflow: name,
    });
  });

  test('marks a job that cannot be started as failed', async () => {
    mockClient.run.mockRejectedValue(new Error('offline'));
    await expect(jobs.create({ form: { name, type } })).rejects.toThrow('offline');
    expect(mockRepository.update).toHaveBeenCalledWith({
      id: 'id',
      update: { error: 'offline', status: JOB_STATUS.FAIL },
    });
  });

  test('rejects unknown workflows and bulk changes', async () => {
    await expect(jobs.create({ form: { name: 'other', type } })).rejects.toThrow('unknown');
    await expect(jobs.createMany({ form: [{ name, type }] })).rejects.toThrow('one by one');
    await expect(jobs.updateMany({ update: {} })).rejects.toThrow('one by one');
    expect(mockRepository.create).not.toHaveBeenCalled();
  });

  test('stops a running job when it is cancelled, and keeps it', async () => {
    mockRepository.get.mockResolvedValue({ result: { name, status: JOB_STATUS.RUNNING, type } });
    await jobs.update({ id: 'id', update: { status: JOB_STATUS.CANCELLED } });
    expect(mockClient.stop).toHaveBeenCalledWith({ id: 'id', workflow: name });
    expect(mockRepository.update.mock.calls[0][0]).toStrictEqual({
      id: 'id',
      update: { status: JOB_STATUS.CANCELLED },
    });
    expect(mockRepository.remove).not.toHaveBeenCalled();
  });

  test('does not let callers set another status, or cancel a finished job', async () => {
    mockRepository.get.mockResolvedValue({ result: { name, status: JOB_STATUS.SUCCESS, type } });
    await expect(jobs.update({ id: 'id', update: { status: JOB_STATUS.SUCCESS } })).rejects.toThrow(
      'only be cancelled',
    );
    await expect(
      jobs.update({ id: 'id', update: { status: JOB_STATUS.CANCELLED } }),
    ).rejects.toThrow('has finished');
    expect(mockClient.stop).not.toHaveBeenCalled();
  });
});
