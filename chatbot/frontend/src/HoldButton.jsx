import { useRef, useState } from "react";

// Nothing shows for the first 0.5s (a normal click); the bar then fills for 1.5s.
const HOLD_MS = 2000;

// A button that does one thing on click and another when held down.
export default function HoldButton({ onClick, onHold, className = "", children, ...props }) {
  const [holding, setHolding] = useState(false);
  const timer = useRef(null);
  const held = useRef(false);

  const cancel = () => {
    clearTimeout(timer.current);
    setHolding(false);
  };

  const start = (event) => {
    if (event.button !== 0) return;
    held.current = false;
    setHolding(true);
    timer.current = setTimeout(() => {
      held.current = true;
      setHolding(false);
      onHold();
    }, HOLD_MS);
  };

  return (
    <button
      {...props}
      className={`hold ${holding ? "holding" : ""} ${className}`}
      onPointerDown={start}
      onPointerUp={cancel}
      onPointerLeave={cancel}
      onPointerCancel={cancel}
      onContextMenu={(event) => event.preventDefault()}
      onClick={() => {
        if (!held.current) onClick?.();
        held.current = false;
      }}
    >
      {children}
    </button>
  );
}
