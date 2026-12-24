// Laptop (web) only: RootNavigator hands every screen to this on the web, never on the phone.
// In a wide browser window an ordinary screen sits in a centred column instead of stretching edge to edge.
// The two Views are always there, only their width changes, so resizing the window never restarts a screen.
import * as React from 'react';
import { StyleSheet, View } from 'react-native';
import { colors } from '../theme';
import { COL_W, useWide } from '../utils/wide';

// screens that lay themselves out for the whole window
const FULL = new Set(['StopDetail', 'WeatherGrid']);

export function WideScreen({ children, route }: { children: React.ReactElement; route: { name: string } }) {
  const wide = useWide();
  return (
    <View style={styles.outer}>
      <View style={[styles.col, wide && !FULL.has(route.name) ? styles.held : null]}>{children}</View>
    </View>
  );
}

const styles = StyleSheet.create({
  outer: { flex: 1, alignItems: 'center', backgroundColor: colors.background },
  col: { flex: 1, width: '100%' },
  held: { maxWidth: COL_W },
});
