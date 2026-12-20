import { Menu, PanelRight, Sun, Moon } from "lucide-react";
import { IconButton } from "../ui/Button";
export default function Topbar({
  title,
  health,
  onMenu,
  onEvidence,
  theme,
  toggleTheme,
}) {
  return (
    <header className="topbar">
      <div className="topbar-leading">
        <IconButton label="Toggle navigation" onClick={onMenu}>
          <Menu size={19} />
        </IconButton>
        <span className="breadcrumb">
          Workspace <span>/</span> <strong>{title}</strong>
        </span>
      </div>
      <div className="topbar-actions">
        <span className="model-pill">
          {health ? health.llm_model : "Awaiting model configuration"}
        </span>
        <IconButton label="Toggle color theme" onClick={toggleTheme}>
          {theme === "dark" ? <Sun size={17} /> : <Moon size={17} />}
        </IconButton>
        {onEvidence && (
          <IconButton label="Toggle evidence panel" onClick={onEvidence}>
            <PanelRight size={18} />
          </IconButton>
        )}
      </div>
    </header>
  );
}
