"""Fixed browser operations. No site text or model output is evaluated as code."""

# Sample scrolling lists *before* advancing: a virtual list can remove rows from
# the DOM as soon as the viewport moves. Keep the final HTML as the main source.
STEP = r"""({expand, opened, advance}) => {
    const body = document.body;
    if (!body) return null;
    const visible = el => el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden';
    for (const d of document.querySelectorAll('details:not([open])')) d.open = true;
    const root = document.scrollingElement || document.documentElement;
    const scrollers = [root];
    for (const el of [...body.querySelectorAll('main, [role], section, ul, div')].slice(0, 900)) {
        if (el !== root && el.clientHeight >= 60 && el.scrollHeight > el.clientHeight + 2 &&
            /scroll|auto/.test(getComputedStyle(el).overflowY) && visible(el)) scrollers.push(el);
        if (scrollers.length >= 5) break;
    }
    const rows = new Set();
    function collect(el) {
        if (rows.size >= 120 || !visible(el)) return;
        const text = (el.innerText || '').trim().replace(/\s+/g,' ');
        if (text && text.length <= 1500) rows.add(text);
    }
    for (const el of body.querySelectorAll(
        '[aria-rowindex],[aria-posinset],[role=row],[role=listitem],[role=tabpanel]')) {
        collect(el);
        if (rows.size >= 120) break;
    }
    for (const panel of scrollers.slice(1)) {
        for (const child of [...panel.children].slice(0,120)) collect(child);
    }
    const busy = [...body.querySelectorAll('[aria-busy=true], [role=progressbar], .loading, .spinner')]
        .some(visible);
    const extent = scrollers.map(el => [el.scrollHeight, Math.round(el.scrollTop)]);
    const atEnd = scrollers.every(el => el.scrollTop + el.clientHeight >= el.scrollHeight - 3);
    const text = body.innerText;
    const signature = [text.length, text.slice(-100), extent, document.readyState];
    let openedId = null, clicked = false;
    if (expand) {
        const more = /^(?:(?:voir|afficher|lire|charger|montrer) (?:plus|la suite|davantage)|(?:read|show|load|view) more|expand all|tout déplier|plus de (?:commentaires|résultats)|more (?:comments|results))(?: (?:de |les )?(?:\d+ )?(?:articles?|résultats?|commentaires?|items?|results?|comments?))?\s*[…\.›»]*$/i;
        for (const el of body.querySelectorAll('button, [role=button], [role=tab]')) {
            if (el.disabled || el.closest('form,a,[contenteditable=true]') || el.getAttribute('aria-disabled') === 'true'
                || el.hasAttribute('aria-haspopup') || !visible(el)) continue;
            const key = el.getAttribute('aria-controls');
            const panel = key && document.getElementById(key);
            const tab = panel && el.getAttribute('role') === 'tab' && panel.getAttribute('role') === 'tabpanel';
            if (tab && el.getAttribute('aria-selected') === 'true') continue;
            const disclosure = panel && el.getAttribute('aria-expanded') === 'false'
                && ['region', 'tabpanel'].includes(panel.getAttribute('role'));
            const label = (el.getAttribute('aria-label') || el.innerText || '').trim().replace(/\s+/g,' ');
            if (tab || disclosure) {
                if (opened.includes(key) || key.length > 200) continue;
                openedId = key;
            } else if (!more.test(label)) continue;
            el.click();
            clicked = true;
            break;
        }
    }
    if (advance && !clicked) {
        for (const el of scrollers) {
            el.scrollBy({top:Math.max(el.clientHeight * 0.9, el.scrollHeight/12), behavior:'instant'});
        }
    }
    return {signature, busy, atEnd, clicked, openedId, rows:[...rows]};
}"""

SNAPSHOT = """() => {
    const copy = document.documentElement.cloneNode(true);
    function walk(original, target) {
        const children = [...original.querySelectorAll("*")];
        const clones = [...target.querySelectorAll("*")];
        children.forEach((element, index) => {
            if (element.shadowRoot && clones[index]) {
                const section = document.createElement('section');
                section.innerHTML = element.shadowRoot.innerHTML;
                walk(element.shadowRoot, section);
                clones[index].append(section);
            }
        });
    }
    walk(document.documentElement, copy);
    copy.querySelectorAll("script,style,noscript,template,[hidden]").forEach(el => el.remove());
    const html = copy.outerHTML;
    return html.length <= 10000000 ? html : null;
}"""
