"""Inspect browser-rendered figures only. No desktop or phone capture."""
from __future__ import annotations

import asyncio

from ..disclosure import redact_data
from ..local_image import WindowsImageReader
from .transport import ReadError

# Never evaluate model-supplied code or selectors. Prefer exact values exposed
# by the chart to geometry. Sample positions are not data-axis values.
FIGURES = """({number}) => {
    const clean = (x) => String(x ?? '').replace(/\\s+/g,' ').slice(0,200);
    const candidates = Array.from(document.querySelectorAll(
        '.js-plotly-plot, .highcharts-container, canvas, svg, img'))
        .filter(el => {
            const rect = el.getBoundingClientRect();
            const parent = el.parentElement?.closest('.js-plotly-plot,.highcharts-container,svg');
            return !parent && rect.width >= 95 && rect.height >= 62;
        }).slice(0,80);
    const caption = el => clean([el.getAttribute('aria-label'),el.getAttribute('alt'),
        el.querySelector('title')?.textContent, el.querySelector('desc')?.textContent,
        el.closest('figure')?.querySelector('figcaption')?.innerText].filter(Boolean).join(" · "));
    const list = candidates.map((el,i) => [i+1,el.tagName,caption(el)]);
    const element = candidates[number-1];
    if (!element) return {figures:list};
    element.setAttribute('data-jade-visual-target', 'active');
    element.scrollIntoView({block:'center'});
    const values = [];
    function series(label, xs, ys) {
        if (!ys?.length || values.length >= 8) return;
        const pairs = [];
        for (let i=0;i<Math.min(ys.length, 32);i++) {
            const y = ys[i];
            const x = xs?.[i] ?? y?.x ?? (Array.isArray(y) ? y[0] : i);
            const v = y?.y ?? (Array.isArray(y) ? y[1] : y);
            pairs.push([clean(x).slice(0,60), clean(v).slice(0,48)]);
        }
        values.push({nom:clean(label), total:ys.length, valeurs:pairs});
    }
    try {
        const c = window.Chart?.getChart?.(element);
        for (const s of c?.data?.datasets?.slice(0,8) ?? []) series(s.label,c.data.labels,s.data);
        if (element.classList.contains('js-plotly-plot')) {
            for (const s of element.data?.slice(0,8) ?? []) series(s.name,s.x,s.y);
        }
        for (const chart of window.Highcharts?.charts ?? []) {
            if (chart?.container !== element) continue;
            for (const s of chart.series.slice(0,8)) series(s.name,chart.xAxis[0]?.categories,s.options.data);
        }
    } catch {}
    const labels = [...element.querySelectorAll('text,[aria-label]')].slice(0,40)
        .map(n=>clean(n.getAttribute('aria-label')||n.textContent)).filter(Boolean);
    const strokes = [...element.querySelectorAll("polyline,path[fill='none']")].slice(0,8);
    const curves = [];
    for (const item of strokes) {
        try {
            const length = item.getTotalLength(), b = item.getBoundingClientRect();
            if (b.width<80 || b.height<8 || !Number.isFinite(length)) continue;
            const points = [];
            for (let i=0;i<=12;i++) {
                const p=item.getPointAtLength(i*length/12).matrixTransform(item.getScreenCTM());
                points.push([Math.round(100*(p.x-b.left)/b.width),Math.round(100*(b.bottom-p.y)/b.height)]);
            }
            curves.push(points);
        } catch {}
    }
    return {figures:list, caption:caption(element), labels, series:values, curves};
}"""


async def observe(page, scroll, index):
    await page.evaluate("y => window.scrollTo(0, y)", scroll)
    await page.wait_for_timeout(260)
    info = await page.evaluate(FIGURES, {"number": index})
    figures = info.get("figures", [])
    if index and index > len(figures):
        raise ReadError("Visuel inconnu. Demande d’abord la liste avec le numéro 0.")
    target = page
    if index:
        candidate = page.locator('[data-jade-visual-target="active"]').last
        box = await candidate.bounding_box()
        if box and 0 < box["width"] <= 1650 and 0 < box["height"] <= 1650:
            target = candidate
        else:
            info["cadre"] = "Seule la zone visible est capturée."
    png = await target.screenshot(type="png", animations="disabled", timeout=2500)
    info["défilement"] = await page.evaluate("() => [Math.round(scrollY), document.body.scrollHeight]")
    if info.get("curves"):
        info["coordonnées"] = "Forme relative de 0 à 100, bas vers haut. Pas des valeurs d’axe."
    info["nombre_visuels"] = len(figures)
    info["figures"] = figures[:20]
    return redact_data(info), png


async def describe(png):
    reader = WindowsImageReader.available()
    if reader:
        try:
            return await reader.describe_png(png, "")
        except (RuntimeError, ValueError, TimeoutError, OSError, asyncio.QueueFull):
            pass
    return "OCR local indisponible. Seules les annotations et séries accessibles sont analysées."
