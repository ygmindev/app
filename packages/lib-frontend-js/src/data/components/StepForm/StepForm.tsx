import { Slides } from '@lib/frontend/animation/components/Slides/Slides';
import { NavigationHeader } from '@lib/frontend/app/components/NavigationHeader/NavigationHeader';
import { AsyncText } from '@lib/frontend/core/components/AsyncText/AsyncText';
import { Button } from '@lib/frontend/core/components/Button/Button';
import { BUTTON_TYPE } from '@lib/frontend/core/components/Button/Button.constants';
import { SCROLL_TYPE } from '@lib/frontend/core/components/ScrollView/ScrollView.constants';
import { Wrapper } from '@lib/frontend/core/components/Wrapper/Wrapper';
import { type WrapperRefModel } from '@lib/frontend/core/components/Wrapper/Wrapper.models';
import { AsyncBoundary } from '@lib/frontend/core/containers/AsyncBoundary/AsyncBoundary';
import { ELEMENT_STATE } from '@lib/frontend/core/core.constants';
import { type LFCPropsModel, type RefPropsModel } from '@lib/frontend/core/core.models';
import { FormContainer } from '@lib/frontend/data/components/FormContainer/FormContainer';
import { type FormContainerRefModel } from '@lib/frontend/data/components/FormContainer/FormContainer.models';
import {
  type FormStepPropsModel,
  type StepFormPropsModel,
} from '@lib/frontend/data/components/StepForm/StepForm.models';
import { type FormErrorModel, type FormValidatorsModel } from '@lib/frontend/data/data.models';
import { useForm } from '@lib/frontend/data/hooks/useForm/useForm';
import { useStore } from '@lib/frontend/state/hooks/useStore/useStore';
import { useLayoutStyles } from '@lib/frontend/style/hooks/useLayoutStyles/useLayoutStyles';
import { useTheme } from '@lib/frontend/style/hooks/useTheme/useTheme';
import { THEME_COLOR } from '@lib/frontend/style/style.constants';
import { FONT_STYLE } from '@lib/frontend/style/utils/styler/fontStyler/fontStyler.constants';
import { SHAPE_POSITION } from '@lib/frontend/style/utils/styler/shapeStyler/shapeStyler.constants';
import { filterNil } from '@lib/shared/core/utils/filterNil/filterNil';
import { isEmpty } from '@lib/shared/core/utils/isEmpty/isEmpty';
import { sleep } from '@lib/shared/core/utils/sleep/sleep';
import { type ReactElement, useEffect, useRef } from 'react';
import { cloneElement, useState } from 'react';

export const StepForm = <TType, TResult = void>({
  errorContextGet,
  ...props
}: LFCPropsModel<StepFormPropsModel<TType, TResult>>): ReactElement<
  LFCPropsModel<StepFormPropsModel<TType, TResult>>
> => (
  <AsyncBoundary
    errorContextGet={errorContextGet}
    flex>
    <StepFormF {...props} />
  </AsyncBoundary>
);

export const StepFormF = <TType, TResult = void>({
  elementState,
  initialValues,
  isProgress,
  onElementStateChange,
  onError,
  onSubmit,
  onSuccess,
  redirect,
  steps,
  successMessage,
  topElement,
  validators,
  ...props
}: LFCPropsModel<StepFormPropsModel<TType, TResult>>): ReactElement<
  LFCPropsModel<StepFormPropsModel<TType, TResult>>
> => {
  const { wrapperProps } = useLayoutStyles({ props });
  const [width] = useStore('app.dimension.width');

  const theme = useTheme();
  const [current, currentSet] = useState<number>(0);
  const [isLoading, isLoadingSet] = useState<boolean>(false);
  const [isValid, isValidSet] = useState<Record<string, boolean>>({});
  const isLastStep = current === steps.length - 1;
  const isProgressF = isProgress && steps.length > 2;

  const {
    handleSubmit,
    isLoading: isLoadingF,
    values,
    valuesSet,
  } = useForm<TType, TResult>({
    initialValues,
    onError,
    onSubmit,
    onSuccess,
    redirect,
    successMessage,
  });

  const handleCurrentSet = async (value: number): Promise<void> => {
    currentSet(value);
  };

  const barRef = useRef<WrapperRefModel>(null);
  useEffect(() => {
    void handleCurrentSet(0);
  }, [width]);

  const isLoadingFF = isLoadingF || isLoading;
  const stepRefs = useRef<Record<string, FormContainerRefModel<Partial<TType>>>>({});

  return (
    <Wrapper
      {...wrapperProps}
      flex
      isFullWidth
      s>
      {isProgressF && (
        <Wrapper
          backgroundColor={theme.color.border}
          height={7}
          isFullWidth
          round>
          <Wrapper
            animation={{
              animate: width ? { width: (width / (steps.length + 1)) * (current + 1) } : undefined,
              states: { [ELEMENT_STATE.INACTIVE]: { width: 0 } },
            }}
            backgroundColor={THEME_COLOR.PRIMARY}
            bottom={0}
            left={0}
            position={SHAPE_POSITION.ABSOLUTE}
            ref={barRef}
            round
            top={0}
            width={0}
            zIndex
          />
        </Wrapper>
      )}

      {isProgressF && (
        <Wrapper
          isAlign
          isCenter
          isHorizontalScrollable
          isRow
          scrollType={SCROLL_TYPE.BUTTON}>
          {steps.map((step, i) => {
            const isActive = i === current;
            const isValidPrevious = isValid[steps[i - 1]?.id];
            const isValidCurrent = isValid[step.id];
            return (
              <Button
                color={isValidCurrent ? THEME_COLOR.SUCCESS : undefined}
                elementState={
                  elementState ??
                  (isActive || isValidCurrent || isValidPrevious
                    ? undefined
                    : ELEMENT_STATE.DISABLED)
                }
                icon={isValidCurrent ? 'checkCircle' : 'dotsCircle'}
                key={step.id}
                onPress={() => {
                  void handleCurrentSet(i);
                }}
                type={isActive ? BUTTON_TYPE.FILLED : BUTTON_TYPE.TRANSPARENT}>
                {step.title}
              </Button>
            );
          })}
        </Wrapper>
      )}

      {steps?.[current] && (
        <NavigationHeader
          elementState={ELEMENT_STATE.ACTIVE}
          onBack={
            current > 0
              ? async () => {
                  const currentId = steps?.[current]?.id;
                  if (currentId) {
                    const stepValues = stepRefs.current?.[currentId]?.values;
                    const valuesF = { ...values, ...stepValues };
                    await valuesSet(valuesF);
                  }
                  void handleCurrentSet(current - 1);
                }
              : undefined
          }
          title={isProgressF ? steps?.[current].title : undefined}
        />
      )}

      {topElement}

      <Slides
        current={current}
        slides={filterNil(
          steps.map(({ element, fields, id, message, title, validators }, i) => {
            const elementF:
              | ReactElement<
                  FormStepPropsModel<TType, Partial<TType>, TResult> &
                    RefPropsModel<FormContainerRefModel<Partial<TType>>>
                >
              | undefined = fields ? (
              <FormContainer
                elementState={elementState}
                fields={fields}
                flex
                isValidateChanged
                isValidateOnChange
                isVerticalCenter
                onElementStateChange={onElementStateChange}
                validators={validators}
              />
            ) : (
              element
            );
            return (
              elementF && {
                element: (
                  <Wrapper flex>
                    {message && <AsyncText fontStyle={FONT_STYLE.HEADLINE}>{message}</AsyncText>}

                    {cloneElement(elementF, {
                      data: values as Partial<TType>,
                      elementState:
                        elementState ?? (isLoadingFF ? ELEMENT_STATE.LOADING : undefined),
                      initialValues: { ...initialValues, ...values } as Partial<TType>,
                      key: id,
                      onBack: async () => {
                        const stepValues = stepRefs.current?.[id]?.values;
                        const valuesF = { ...values, ...stepValues };
                        await valuesSet(valuesF);
                        void handleCurrentSet(current - 1);
                        await elementF.props.onBack?.();
                      },
                      onComplete: () => {
                        isLoadingSet(false);
                        elementF.props.onComplete?.();
                      },
                      onError: (error: Error) => {
                        elementF.props.onError?.(error);
                      },
                      onSubmit: async (stepValues) => {
                        isLoadingSet(true);
                        await elementF.props.onSubmit?.(stepValues);
                        const valuesF = { ...values, ...stepValues };
                        await valuesSet(valuesF);
                        await sleep();
                        isLastStep && handleSubmit?.();
                        return null;
                      },
                      onSuccess: async (stepValues: Partial<TType>) => {
                        await elementF.props.onSuccess?.(stepValues);
                        !isLastStep && void handleCurrentSet(current + 1);
                        isValidSet({ ...isValid, [id]: true });
                      },
                      onValidate: (e?: FormErrorModel<Partial<TType>>) =>
                        !isEmpty(e) && isValidSet({ ...isValid, [id]: false }),
                      ref: ((v: FormContainerRefModel<Partial<TType>> | null) => {
                        v && stepRefs.current && (stepRefs.current[id] = v);
                      }) as never,
                      validators: {
                        ...elementF.props.validators,
                        ...validators,
                      } as FormValidatorsModel<Partial<TType>>,
                    })}
                  </Wrapper>
                ),
                id,
                title,
              }
            );
          }),
        )}
      />
    </Wrapper>
  );
};
