import { type ThemeConfigModel } from '@lib/config/theme/theme.models';
import { type THEME_COLOR } from '@lib/frontend/style/style.constants';
import { type ImageStyle, type TextStyle, type ViewStyle } from 'react-native';

type TransformStyleModel = {
  rotate?: string;
  rotateX?: string;
  rotateY?: string;
  rotateZ?: string;
  scale?: number;
};

export type ViewStyleModel = ViewStyle & TransformStyleModel;

export type TextStyleModel = TextStyle & TransformStyleModel;

export type ImageStyleModel = ImageStyle;

export type StyleModel = ViewStyleModel | TextStyleModel | ImageStyleModel;

export type StylePropsModel<TType extends StyleModel = ViewStyleModel> = {
  style?: TType | Array<TType> | null;
};

export type ThemeModel = ThemeConfigModel;

export type ThemeColorPropsModel = {
  color?: THEME_COLOR;
};

export type ThemePresetsModel = {
  shapePrimaryMainStyle?: ViewStyleModel;

  shapeSecondaryMainStyle?: ViewStyleModel;

  textMainStyle?: TextStyleModel;
};
