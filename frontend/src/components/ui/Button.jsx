import { LoaderCircle } from "lucide-react";
export function Button({
  variant = "secondary",
  loading = false,
  disabled = false,
  children,
  className = "",
  ...props
}) {
  return (
    <button
      type="button"
      className={"button " + variant + " " + className}
      disabled={disabled || loading}
      {...props}
    >
      {loading && <LoaderCircle size={16} className="spin" />}
      {children}
    </button>
  );
}
export const PrimaryButton = (props) => <Button variant="primary" {...props} />;
export const SecondaryButton = (props) => <Button {...props} />;
export const GhostButton = (props) => <Button variant="ghost" {...props} />;
export const DangerButton = (props) => <Button variant="danger" {...props} />;
export const LoadingButton = (props) => <Button loading {...props} />;
export function IconButton({ label, children, className = "", ...props }) {
  return (
    <Button
      variant="ghost"
      className={"icon-button " + className}
      title={label}
      aria-label={label}
      {...props}
    >
      {children}
    </Button>
  );
}
