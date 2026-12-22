import { Carousel } from '@lib/frontend/animation/components/Carousel/Carousel';
import { type CarouselPropsModel } from '@lib/frontend/animation/components/Carousel/Carousel.models';
import { type LibraryPropsModel } from '@lib/frontend/library/components/Library/Library.models';

export const props: LibraryPropsModel<CarouselPropsModel> = {
  Component: Carousel,
  defaultProps: {},
  variants: [],
};
