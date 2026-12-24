// Laptop (web) layout only. On the phone every helper here answers exactly what the code used before
// (the window's own width, never "wide"), so the phone's screens are unchanged.
//   wide      = the browser window is at least WIDE_MIN px across
//   page      = an ordinary screen: held to a centred column COL_W px wide (navigation/WideScreen)
//   stop page = two columns: the details in a STOP_LEFT_W px column, Sun & Moon in the rest
import { Dimensions, Platform, useWindowDimensions } from 'react-native';

export const WIDE_MIN = 1000;
export const COL_W = 760;
export const STOP_LEFT_W = 520;

const WEB = Platform.OS === 'web';
const isWide = (w: number) => WEB && w >= WIDE_MIN;

/** Follows the window as it is resized. Always false on the phone. */
export function useWide(): boolean {
  const { width } = useWindowDimensions();
  return isWide(width);
}

/** Width of an ordinary screen: the window's, or the centred column's in a wide browser window. */
export function usePageW(): number {
  const { width } = useWindowDimensions();
  return isWide(width) ? Math.min(width, COL_W) : width;
}

/** The same, read once (for sizes worked out when a file loads). */
export function pageW(): number {
  const w = Dimensions.get('window').width;
  return isWide(w) ? Math.min(w, COL_W) : w;
}

/** Width of the stop page's details column, read once. */
export function stopColW(): number {
  const w = Dimensions.get('window').width;
  return isWide(w) ? STOP_LEFT_W : w;
}
