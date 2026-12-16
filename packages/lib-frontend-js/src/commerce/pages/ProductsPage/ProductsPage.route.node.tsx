// import { ProductImplementation } from '@lib/model/commerce/Product/ProductImplementation/ProductImplementation';
// import { Container } from '@lib/shared/core/utils/Container/Container';
import { productsRoute as productsRouteBase } from '@lib/frontend/commerce/pages/ProductsPage/ProductsPage.route.base';

export const productsRoute = {
  ...productsRouteBase,
  // loaders: () => ({
  //   products: async (context) => Container.get(ProductImplementation).getConnection({}, context),
  // }),
};
