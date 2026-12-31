function n(t) {
  const o = () => {
    try {
      t.overlay.remove();
    } catch {
    }
  };
  return o(), o;
}
export {
  n as mountBootAnimation
};
