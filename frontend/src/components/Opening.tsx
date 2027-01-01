import { ArrowDownRight, MoveUpRight } from "lucide-react";

export function ZenithMark({ animated = false }: { animated?: boolean }) {
  return <svg aria-hidden="true" className={animated ? "zenith-mark animated" : "zenith-mark"} viewBox="0 0 64 64" fill="none">
    <path d="M12 51V13l40 38V13M12 40l40-23M12 47l40-23" stroke="currentColor" strokeWidth="2.2" strokeLinejoin="round"/>
    <circle cx="12" cy="13" r="3" fill="currentColor"/><circle cx="52" cy="51" r="3" fill="currentColor"/>
  </svg>;
}

export default function Opening({ demo, onTour }: { demo: boolean; onTour: () => void }) {
  return <section className="opening" aria-labelledby="opening-title">
    <div className="opening-copy">
      <span className="design-kicker"><i/> COMMERCIAL INTELLIGENCE / TEAM ZENITH</span>
      <h1 id="opening-title">Intelligence beyond<br/><em>incomplete information.</em></h1>
      <p>Rank new products with the evidence you have. Trace the recommendation, examine what’s missing, and record the decision.</p>
      <div className="opening-actions">
        <a className="design-primary" href="#universe">Enter the workspace <ArrowDownRight size={17}/></a>
        {demo && <button className="design-text-button" onClick={onTour}>Judge walkthrough <MoveUpRight size={14}/></button>}
      </div>
    </div>
    <div className="opening-art" aria-hidden="true"
      onPointerMove={event => {
        if (event.pointerType !== "mouse" || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
        const { left, top, width, height } = event.currentTarget.getBoundingClientRect();
        event.currentTarget.style.setProperty("--tilt-x", `${(event.clientY - top - height / 2) / -14}deg`);
        event.currentTarget.style.setProperty("--tilt-y", `${(event.clientX - left - width / 2) / 14}deg`);
      }}
      onPointerLeave={event => {
        event.currentTarget.style.removeProperty("--tilt-x");
        event.currentTarget.style.removeProperty("--tilt-y");
      }}>
      <div className="opening-orbit">
        <div className="orbit-grid"/>
        {[0,1,2].map(index => <div key={index} className={`orbit-track orbit-${index}`}/>)}
        <div className="orbit-core"><ZenithMark animated/></div>
      </div>
      <span className="art-label">NOVARITHM / EVIDENCE ADAPTATION</span>
    </div>
  </section>;
}
