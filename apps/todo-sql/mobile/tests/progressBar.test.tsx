import { render, screen } from '@testing-library/react-native';

import { ProgressBar } from '../src/components/ProgressBar';

const bar = () => screen.getByRole('progressbar');

test('is a progress bar with its label and the rounded percentage', async () => {
  await render(<ProgressBar percent={33.4} label="Alpha: 33% done" />);
  expect(screen.getByRole('progressbar', { name: 'Alpha: 33% done' })).toBeTruthy();
  expect(bar().props.accessibilityValue).toEqual({ min: 0, max: 100, now: 33 });
});

test('limits the value to 0..100', async () => {
  await render(<ProgressBar percent={150} label="over" />);
  expect(bar().props.accessibilityValue.now).toBe(100);
  await render(<ProgressBar percent={-5} label="under" />);
  expect(screen.getByRole('progressbar', { name: 'under' }).props.accessibilityValue.now).toBe(0);
});
