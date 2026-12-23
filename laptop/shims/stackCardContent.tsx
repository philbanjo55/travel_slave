// Web stand-in for @react-navigation/stack's CardContent (laptop version).
// The library's own, when the app fills the browser window, lets each screen grow
// as tall as its content and expects the page itself to scroll. This app's page
// does not scroll (as on the phone, each screen scrolls its own lists), so nothing
// could be scrolled at all. Here every screen is held to the window's height.
import * as React from 'react';
import { StyleSheet, View } from 'react-native';

export function CardContent({ enabled: _enabled, layout: _layout, style, ...rest }: any) {
  return <View {...rest} pointerEvents="box-none" style={[styles.card, style]} />;
}

const styles = StyleSheet.create({
  card: { flex: 1, overflow: 'hidden' },
});
