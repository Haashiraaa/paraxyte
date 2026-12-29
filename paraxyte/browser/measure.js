// Runs inside the page being checked. It only measures, and the decisions are made in probes/design.py.
() => {
  const start = (element) => element.outerHTML.slice(0, 200);
  const shown = (element) => element.checkVisibility({ opacityProperty: true, visibilityProperty: true });
  const count = (counts, key) => { counts[key] = (counts[key] || 0) + 1; };
  const facts = {
    width: window.innerWidth,
    needed: document.documentElement.scrollWidth,
    made_for_phones: Boolean(document.querySelector('meta[name="viewport"]')),
    small: [], broken: [], wide: [], fonts: {}, sizes: {}, colors: {},
  };

  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let seen = 0; seen < 5000 && walker.nextNode(); seen += 1) {
    const element = walker.currentNode.parentElement;
    if (!walker.currentNode.data.trim() || !shown(element)) continue;
    const style = getComputedStyle(element);
    count(facts.fonts, style.fontFamily.split(",")[0].replace(/["']/g, ""));
    count(facts.sizes, style.fontSize);
    count(facts.colors, style.color);
    if (parseFloat(style.fontSize) < 12) facts.small.push(start(element));
  }
  for (const element of [...document.body.querySelectorAll("*")].slice(0, 5000)) {
    if (!shown(element)) continue;
    const background = getComputedStyle(element).backgroundColor;
    if (!background.endsWith(", 0)")) count(facts.colors, background);
    if (element.getBoundingClientRect().right > window.innerWidth + 1) facts.wide.push(start(element));
    if (element.tagName === "IMG" && element.complete && element.currentSrc && !element.naturalWidth) {
      facts.broken.push(start(element));
    }
  }
  return facts;
}
