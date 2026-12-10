// Onthoudt de inlog: bewaart de Supabase-refresh-token in localStorage van deze browser.
// data.save: token om te bewaren · data.clear: vergeten (uitloggen) · data.want: geef de bewaarde token terug.
const KEY = "wiscondart_rt";

export default function (component) {
  const { data, setStateValue, parentElement } = component;
  const root = parentElement;
  try {
    if (data.clear) {
      localStorage.removeItem(KEY);
    } else if (data.save && localStorage.getItem(KEY) !== data.save) {
      localStorage.setItem(KEY, data.save);
    }
    if (data.want) {
      const v = localStorage.getItem(KEY) || "";
      if (root.__wdSent !== v) {
        root.__wdSent = v;
        setStateValue("stored", v);
      }
    }
  } catch (e) {
    // localStorage geblokkeerd (bv. privémodus): dan gewoon opnieuw inloggen.
    if (data.want && root.__wdSent !== "") { root.__wdSent = ""; setStateValue("stored", ""); }
  }
}
