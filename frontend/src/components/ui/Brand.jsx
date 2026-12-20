import { ScanLine } from "lucide-react";
import { Link } from "react-router-dom";
export default function Brand() {
  return (
    <Link to="/" className="brand" aria-label="CodeLens AI home">
      <span className="brand-mark">
        <ScanLine size={23} />
      </span>
      <span>
        CodeLens<span className="brand-ai"> AI</span>
      </span>
    </Link>
  );
}
