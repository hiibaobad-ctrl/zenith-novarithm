import { useEffect, useId, useRef, useState } from "react";
import { Box, Minus, Plus, RotateCcw, RotateCw, Rows3 } from "lucide-react";
import type { Product } from "../services/novarithm";

type Props = { products: Product[]; selectedId: string; onSelect: (id: string) => void };
const palette = ["#ff785f", "#e4bc83", "#a4c7bb", "#e5d4bc", "#91a3b8"];

export default function OpportunityMap({ products, selectedId, onSelect }: Props) {
  const [angle, setAngle] = useState(-0.34);
  const [zoom, setZoom] = useState(1);
  const [flat, setFlat] = useState(false);
  const [hover, setHover] = useState("");
  const id = useId();
  const categories = [...new Set(products.map(product => product.category))];
  const scored = products.filter(product => product.prediction);
  const current = products.find(product => product.id === (hover || selectedId));
  const animation = useRef(0);
  useEffect(() => () => cancelAnimationFrame(animation.current), []);

  function rotate(delta: number) {
    cancelAnimationFrame(animation.current);
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
      setAngle(value => value + delta);
      return;
    }
    const from = angle;
    const started = performance.now();
    function frame(now: number) {
      const progress = Math.min(1, (now - started) / 280);
      setAngle(from + delta * (1 - (1 - progress) ** 3));
      if (progress < 1) animation.current = requestAnimationFrame(frame);
    }
    animation.current = requestAnimationFrame(frame);
  }

  function project(x: number, y: number, z: number) {
    if (flat) return [365 + x * zoom, 267 - y * zoom];
    const lx = Math.cos(angle) * x - Math.sin(angle) * z;
    const lz = Math.sin(angle) * x + Math.cos(angle) * z;
    const scale = 650 / (650 - lz) * zoom;
    return [365 + lx * scale, 240 - y * scale + lz * .28 * scale];
  }

  const nodes = scored.map(product => {
    const category = categories.indexOf(product.category);
    const x = categories.length === 1 ? 0 : (category / (categories.length - 1) - .5) * 430;
    const siblings = scored.filter(item => item.category === product.category);
    const z = (siblings.indexOf(product) - (siblings.length - 1) / 2) * 100 / Math.max(1, siblings.length - 1);
    return { product, x: flat ? x + z * .3 : x, z, y: (product.prediction?.score ?? 0) * 175,
      color: palette[category % palette.length], size: 7 };
  });

  return (
    <section className="universe" id="universe" aria-label="Opportunity universe">
      <header className="universe-head">
        <div><span className="design-kicker">PRODUCT LANDSCAPE</span><h2>Opportunity universe</h2></div>
        <div className="plot-controls" aria-label="View controls">
          <button aria-label="Rotate left" disabled={flat} onClick={() => rotate(-Math.PI / 8)}><RotateCcw size={15} /></button>
          <button aria-label="Rotate right" disabled={flat} onClick={() => rotate(Math.PI / 8)}><RotateCw size={15} /></button>
          <button aria-label="Zoom out" disabled={zoom <= .7} onClick={() => setZoom(value => Math.max(.7, value - .15))}><Minus size={15} /></button>
          <button aria-label="Zoom in" disabled={zoom >= 1.45} onClick={() => setZoom(value => Math.min(1.45, value + .15))}><Plus size={15} /></button>
          <button aria-pressed={flat} onClick={() => { setFlat(value => !value); setZoom(1); }}>{flat ? <Box size={15} /> : <Rows3 size={15} />}{flat ? "3D" : "2D"}</button>
        </div>
      </header>
      <div className="universe-canvas">
        {nodes.length ? <svg viewBox="0 0 730 315" aria-label="Plot of product scores by category">
          <defs>
            <linearGradient id={`${id}-grid`} x2="0" y2="1"><stop stopColor="#43413d"/><stop offset="1" stopColor="#716052"/></linearGradient>
            <radialGradient id={`${id}-halo`}><stop stopColor="#ff785f" stopOpacity=".28"/><stop offset="1" stopColor="#ff785f" stopOpacity="0"/></radialGradient>
          </defs>
          {[0, .25, .5, .75, 1].map(value => {
            const [x1, y1] = project(-255, value * 175, -85);
            const [x2, y2] = project(255, value * 175, -85);
            return <g key={value}><line x1={x1} y1={y1} x2={x2} y2={y2} stroke="#52504d" opacity=".52" strokeDasharray="3 5" /><text x={x1 - 9} y={y1 + 4} textAnchor="end" fill="#b1a69a" fontSize="10">{value.toFixed(2)}</text></g>;
          })}
          {!flat && [-90,-45,0,45,90].map(z => {
            const [x1,y1] = project(-255,0,z);
            const [x2,y2] = project(255,0,z);
            return <line key={z} x1={x1} y1={y1} x2={x2} y2={y2} stroke={`url(#${id}-grid)`} />;
          })}
          {[-255,-170,-85,0,85,170,255].map(x => {
            const [x1,y1] = project(x,0,-90);
            const [x2,y2] = project(x,0,90);
            return <line key={x} x1={x1} y1={y1} x2={x2} y2={y2} stroke="#55504b" opacity=".62" />;
          })}
          {nodes.map(({ product, x, y, z, color, size }) => {
            const [px, py] = project(x,y,z);
            const [, floor] = project(x,0,z);
            const active = selectedId === product.id;
            return <g className="plot-point" key={product.id} role="button" tabIndex={0}
              aria-label={`${product.id}, ${product.category}, score ${product.prediction?.score.toFixed(4)}`}
              aria-pressed={active} onClick={() => onSelect(product.id)}
              onKeyDown={event => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); onSelect(product.id); } }}
              onPointerEnter={() => setHover(product.id)} onPointerLeave={() => setHover("")}
              onFocus={() => setHover(product.id)} onBlur={() => setHover("")}>
              <line x1={px} x2={px} y1={py} y2={floor} stroke={color} opacity={active ? ".8" : ".35"} strokeDasharray="4 4" />
              {active && <circle cx={px} cy={py} r="35" fill={`url(#${id}-halo)`} />}
              <circle className="node-hit" cx={px} cy={py} r="17" fill="transparent" />
              <circle cx={px} cy={py} r={size + (active ? 2 : 0)} fill={color} stroke={active ? "#fff1dc" : "#201b17"} strokeWidth="2" />
              {(active || hover === product.id) && <text x={px + 15} y={py - 10} fill="#f5e9df" fontSize="11">{product.id}</text>}
            </g>;
          })}
        </svg> : <p className="plot-empty">Scores appear when the catalog provides predictions.</p>}
        {current && <div className="plot-readout"><span>{current.category}</span><strong>{current.id} · {current.prediction?.score.toFixed(4) ?? "Score unavailable"}</strong></div>}
      </div>
      <div className="plot-legend">
        {categories.map((category, index) => <span key={category}><i style={{ color: palette[index % palette.length] }}>●</i>{category}</span>)}
        <span>Height = score · color and horizontal grouping = category · depth = layout spacing · node size = constant</span>
      </div>
      <div className="plot-list" aria-label="Product list fallback">
        {products.map(product => <button key={product.id} className="op-filter" aria-pressed={product.id === selectedId} onClick={() => onSelect(product.id)}>{product.id}</button>)}
      </div>
    </section>
  );
}
