(() => {
  "use strict";
  const buttons = Array.from(document.querySelectorAll("[data-pwa-install]"));
  if (!buttons.length) return;
  const isStandalone = () => window.matchMedia("(display-mode: standalone)").matches ||
    window.matchMedia("(display-mode: fullscreen)").matches || window.navigator.standalone === true;
  let installPrompt = null;
  const isIOS = /iphone|ipad|ipod/i.test(window.navigator.userAgent) ||
    (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  const setVisible = visible => buttons.forEach(button => {
    button.hidden = !visible;
    button.setAttribute("aria-hidden", String(!visible));
  });
  const showIOSInstructions = () => window.alert(
    "To install AREEJ Academy on your iPhone or iPad:\\n\\n1. Tap the Share button in Safari.\\n2. Choose “Add to Home Screen”.\\n3. Tap “Add”."
  );
  if (isStandalone()) setVisible(false);
  else if (isIOS) setVisible(true);
  else setVisible(false);
  window.addEventListener("beforeinstallprompt", event => {
    event.preventDefault();
    installPrompt = event;
    if (!isStandalone()) setVisible(true);
  });
  buttons.forEach(button => button.addEventListener("click", async () => {
    if (isIOS && !installPrompt) { showIOSInstructions(); return; }
    if (!installPrompt) return;
    installPrompt.prompt();
    const choice = await installPrompt.userChoice;
    installPrompt = null;
    if (choice && choice.outcome === "accepted") setVisible(false);
  }));
  window.addEventListener("appinstalled", () => { installPrompt = null; setVisible(false); });
  window.matchMedia("(display-mode: standalone)").addEventListener?.("change", event => {
    if (event.matches) setVisible(false);
  });
})();