import { useEffect, useRef } from 'react';
import type { ComponentRef } from 'react';
import type { LayoutChangeEvent, ScrollView } from 'react-native';

// A horizontal day strip that keeps the chosen day on screen (sweep 2, C-5: on the last evening the Plans and Map tabs
// opened on Thu with Thu off the right edge). Give each chip onLayout={at(date)}; the strip scrolls to the chosen one,
// a little in from the left edge, whenever it changes or its chip is first laid out.
export function useStripScroll(selected: string | null | undefined) {
  const ref = useRef<ComponentRef<typeof ScrollView>>(null);
  const xs = useRef(new Map<string, number>());
  const go = () => {
    const x = selected ? xs.current.get(selected) : undefined;
    if (x != null) ref.current?.scrollTo({ x: Math.max(0, x - 24), animated: false });
  };
  useEffect(go, [selected]);
  const at = (date: string) => (e: LayoutChangeEvent) => {
    xs.current.set(date, e.nativeEvent.layout.x);
    if (date === selected) go();
  };
  return { ref, at };
}
