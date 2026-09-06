import { CircleHelp, Cpu, Menu } from "lucide-react";

export default function Topbar({ title, subtitle, model, onMenu }) {
  return (
    <header className="topbar">
      <button className="mobile-menu" onClick={onMenu} aria-label="Open navigation"><Menu size={19} /></button>
      <div>
        <div className="topbar-title">{title}</div>
        <div className="topbar-subtitle">{subtitle}</div>
      </div>
      <div className="topbar-actions">
        <div className="model-pill"><Cpu size={15} /><span>{model}</span></div>
        <button className="icon-button" title="About CodeLens AI"><CircleHelp size={17} /></button>
      </div>
    </header>
  );
}
