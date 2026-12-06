(() => {
  "use strict";
  const buttons = Array.from(document.querySelectorAll("[data-pwa-install]"));
  if (!buttons.length) return;

  const isStandalone = () => window.matchMedia("(display-mode: standalone)").matches ||
    window.matchMedia("(display-mode: fullscreen)").matches ||
    window.navigator.standalone === true;
  const isIOS = /iphone|ipad|ipod/i.test(window.navigator.userAgent) ||
    (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  const isAndroid = /android/i.test(window.navigator.userAgent);
  let installPrompt = null;

  const setVisible = visible => buttons.forEach(button => {
    button.hidden = !visible;
    button.setAttribute("aria-hidden", String(!visible));
  });

  const showInstallHelp = () => {
    if (isIOS) {
      window.alert("Install AREEJ Academy:\n\n1. Open this page in Safari.\n2. Tap the Share button.\n3. Choose “Add to Home Screen”.\n4. Tap “Add”.");
    } else if (isAndroid) {
      window.alert("Install AREEJ Academy:\n\nOpen your browser menu (⋮), then choose “Install app” or “Add to Home screen”. If you are using Firefox, open its menu and choose “Install”.");
    } else {
      window.alert("To install AREEJ Academy on a computer, open this website in Google Chrome or Microsoft Edge. Use the install icon in the address bar, or open the browser menu and choose “Install AREEJ Virtual Islamic Academy”.");
    }
  };

  // Keep the install option visible in browsers that do not support
  // beforeinstallprompt (including Firefox and iOS Safari).
  setVisible(!isStandalone());

  window.addEventListener("beforeinstallprompt", event => {
    event.preventDefault();
    installPrompt = event;
    if (!isStandalone()) setVisible(true);
  });

  buttons.forEach(button => button.addEventListener("click", async () => {
    if (isStandalone()) {
      setVisible(false);
      return;
    }
    if (!installPrompt) {
      showInstallHelp();
      return;
    }
    installPrompt.prompt();
    const choice = await installPrompt.userChoice;
    installPrompt = null;
    if (choice && choice.outcome === "accepted") setVisible(false);
  }));

  window.addEventListener("appinstalled", () => {
    installPrompt = null;
    setVisible(false);
  });

  const displayMode = window.matchMedia("(display-mode: standalone)");
  displayMode.addEventListener?.("change", event => {
    if (event.matches) setVisible(false);
  });
})();