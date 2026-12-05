import type { ReactElement } from 'react';

export function InkSculpture(props: {
  seed: number;
  colors: { ink: string; bg: string };
  reduced: boolean;
  onReforge: () => void;
}): ReactElement;
