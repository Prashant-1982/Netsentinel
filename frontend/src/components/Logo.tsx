import { useState } from "react";
import { Radar } from "lucide-react";

interface LogoProps {
  size?: number;
  showWordmark?: boolean;
  className?: string;
}

/**
 * Renders the user-provided logo at /public/logo.png.
 * Falls back to a simple icon + wordmark if the image hasn't been
 * dropped in yet, so the shell never looks broken during setup.
 */
export function Logo({ size = 32, showWordmark = true, className = "" }: LogoProps) {
  const [imgFailed, setImgFailed] = useState(false);

  return (
    <div className={`flex items-center gap-2 ${className}`}>
      {!imgFailed ? (
        <img
          src="/logo.png"
          alt="NetSentinel logo"
          style={{ height: size, width: "auto" }}
          className="object-contain"
          onError={() => setImgFailed(true)}
        />
      ) : (
        <Radar size={size} className="text-accent-500" strokeWidth={1.75} />
      )}
      {showWordmark && (
        <span className="font-semibold tracking-wide text-slate-100">NetSentinel</span>
      )}
    </div>
  );
}
