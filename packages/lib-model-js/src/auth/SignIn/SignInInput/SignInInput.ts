import { withEntity } from '@lib/backend/resource/utils/withEntity/withEntity';
import { ENTITY_SCHEMA_TYPE } from '@lib/backend/resource/utils/withEntity/withEntity.constants';
import { withField } from '@lib/backend/resource/utils/withField/withField';
import { SIGN_IN_RESOURCE } from '@lib/model/auth/SignIn/SignInInput/SignInInput.constants';
import { type SignInInputModel } from '@lib/model/auth/SignIn/SignInInput/SignInInput.models';

@withEntity({ name: SIGN_IN_RESOURCE, schemaType: ENTITY_SCHEMA_TYPE.INPUT })
export class SignInInput implements SignInInputModel {
  @withField({ isOptional: true })
  callingCode?: string;

  @withField({ isOptional: true })
  email?: string;

  @withField()
  otp!: string;

  @withField({ isOptional: true })
  phone?: string;
}
