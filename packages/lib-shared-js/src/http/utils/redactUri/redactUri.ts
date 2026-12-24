import {
  type RedactUriModel,
  type RedactUriParamsModel,
} from '@lib/shared/http/utils/redactUri/redactUri.models';

export const redactUri = (value: RedactUriParamsModel): RedactUriModel =>
  value?.replace(/(:\/\/).*@/, '$1***@') ?? '';
