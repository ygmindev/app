import { type OtpImplementationModel } from '@lib/model/auth/Otp/OtpImplementation/OtpImplementation.models';

export type OtpResolverModel = Omit<OtpImplementationModel, 'verify'>;
