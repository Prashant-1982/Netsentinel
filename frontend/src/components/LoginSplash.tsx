import { useEffect, useState } from "react";
import { Radar } from "lucide-react";

interface LoginSplashProps {
  onComplete: () => void;
}

const REVOLVE_DURATION_MS = 1100;
const ZOOM_FADE_DURATION_MS = 850;

export function LoginSplash({ onComplete }: LoginSplashProps) {
  const [zooming, setZooming] = useState(false);
  const [imgFailed, setImgFailed] = useState(false);

  useEffect(() => {
    const startZoom = setTimeout(() => setZooming(true), REVOLVE_DURATION_MS);
    const finish = setTimeout(onComplete, REVOLVE_DURATION_MS + ZOOM_FADE_DURATION_MS);
    return () => {
      clearTimeout(startZoom);
      clearTimeout(finish);
    };
  }, [onComplete]);

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-base-950">
      <div
        className="relative flex items-center justify-center h-40 w-40"
        style={zooming ? { animation: `ns-zoom-fade ${ZOOM_FADE_DURATION_MS}ms ease-in forwards` } : undefined}
      >
        {/* Revolving glow ring - a light band sweeping around the shield */}
        <div
          className="absolute h-40 w-40 rounded-full pointer-events-none"
          style={{
            background: "conic-gradient(from 0deg, transparent 0%, rgba(34,211,238,0.85) 15%, transparent 45%)",
            animation: `ns-revolve ${REVOLVE_DURATION_MS}ms linear infinite`,
            filter: "blur(5px)",
          }}
        />
        <div className="absolute h-32 w-32 rounded-full border border-accent-500/20" />

        {!imgFailed ? (
          <img
            src="/logo.png"
            alt="NetSentinel"
            className="relative h-24 w-24 object-contain drop-shadow-[0_0_18px_rgba(34,211,238,0.5)]"
            onError={() => setImgFailed(true)}
          />
        ) : (
          <Radar size={72} className="relative text-accent-500" strokeWidth={1.5} />
        )}
      </div>
    </div>
  );
}
