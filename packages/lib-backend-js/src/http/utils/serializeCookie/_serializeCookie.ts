import {
  type _SerializeCookieModel,
  type _SerializeCookieParamsModel,
} from '@lib/backend/http/utils/serializeCookie/_serializeCookie.models';
import { type SetCookie, stringifySetCookie } from 'cookie';

export const _serializeCookie = (
  ...[key, value, options]: _SerializeCookieParamsModel
): _SerializeCookieModel =>
  stringifySetCookie({
    domain: options?.domain,
    expires: options?.expires,
    httpOnly: options?.isHttpOnly,
    maxAge: options?.maxAge,
    name: key,
    path: options?.path,
    sameSite: options?.sameSite?.toLowerCase() as SetCookie['sameSite'],
    secure: options?.isSecure,
    value,
  });
