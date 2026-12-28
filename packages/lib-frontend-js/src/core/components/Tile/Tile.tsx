import { ANIMATION_STATES_SHADOWABLE } from '@lib/frontend/animation/animation.constants';
import { Activatable } from '@lib/frontend/core/components/Activatable/Activatable';
import { type TilePropsModel } from '@lib/frontend/core/components/Tile/Tile.models';
import { Title } from '@lib/frontend/core/components/Title/Title';
import { Wrapper } from '@lib/frontend/core/components/Wrapper/Wrapper';
import { DIRECTION, ELEMENT_STATE } from '@lib/frontend/core/core.constants';
import { type LFCModel } from '@lib/frontend/core/core.models';
import { useLayoutStyles } from '@lib/frontend/style/hooks/useLayoutStyles/useLayoutStyles';
import { useTheme } from '@lib/frontend/style/hooks/useTheme/useTheme';
import { THEME_COLOR_MORE } from '@lib/frontend/style/style.constants';
import { FONT_STYLE } from '@lib/frontend/style/utils/styler/fontStyler/fontStyler.constants';

export const Tile: LFCModel<TilePropsModel> = ({
  children,
  description,
  elementState,
  icon,
  image,
  onPress,
  p = true,
  rightElement,
  title,
  ...props
}) => {
  const theme = useTheme();
  const { wrapperProps } = useLayoutStyles({ props });
  return (
    <Activatable isDisabled={!onPress}>
      {(isActive) => (
        <Wrapper
          {...wrapperProps}
          animation={onPress && { states: ANIMATION_STATES_SHADOWABLE({ theme }) }}
          backgroundColor={onPress && THEME_COLOR_MORE.SURFACE}
          border
          elementState={elementState ?? (isActive ? ELEMENT_STATE.ACTIVE : ELEMENT_STATE.INACTIVE)}
          onPress={onPress}
          p={p}
          round
          s>
          {title && (
            <Title
              border={!!children && DIRECTION.BOTTOM}
              description={description}
              fontStyle={FONT_STYLE.TITLE}
              icon={icon}
              image={image}
              pVertical
              rightElement={rightElement}
              title={title}
            />
          )}

          {children}
        </Wrapper>
      )}
    </Activatable>
  );
};
