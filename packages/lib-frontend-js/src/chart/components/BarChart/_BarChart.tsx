import { type _BarChartPropsModel } from '@lib/frontend/chart/components/BarChart/_BarChart.models';
import { type SFCPropsModel } from '@lib/frontend/core/core.models';
import { type CSSProperties, type ReactElement } from 'react';
import { Bar, BarChart } from 'recharts';

export const _BarChart = <TType,>({
  components,
  data,
  height,
  series,
  textStyles,
  width,
}: SFCPropsModel<_BarChartPropsModel<TType>>): ReactElement<
  SFCPropsModel<_BarChartPropsModel<TType>>
> => (
  <BarChart
    data={data}
    height={height}
    style={textStyles as CSSProperties}
    width={width}>
    {components}

    {series?.map(({ color, id }) => (
      <Bar
        dataKey={id}
        fill={color}
        key={id}
        type="monotone"
      />
    ))}
  </BarChart>
);
