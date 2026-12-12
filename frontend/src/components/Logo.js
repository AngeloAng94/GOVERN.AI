import React from "react";

/**
 * GOVERN.AI brand logo (vector, served from /brand, no external CDN).
 *
 * variant: "full"    -> mark + wordmark + "by ANTHERA" (signature)
 *          "compact" -> mark + wordmark (small sizes: headers, sidebar)
 *          "icon"    -> shield mark only
 *          "wordmark" -> "GOVERN.AI" only
 * tone:    "dark"  -> for dark backgrounds (default)
 *          "light" -> for light backgrounds
 * size:    "xs" | "sm" | "md" | "lg" | "xl" (height in px), or a number
 */
const HEIGHTS = { xs: 22, sm: 28, md: 36, lg: 48, xl: 64 };

const SOURCES = {
  full: { dark: "/brand/governai-logo.svg", light: "/brand/governai-logo-light.svg" },
  compact: { dark: "/brand/governai-logo-compact.svg", light: "/brand/governai-logo-compact-light.svg" },
  icon: { dark: "/brand/governai-mark.svg", light: "/brand/governai-mark-light.svg" },
  wordmark: { dark: "/brand/governai-wordmark.svg", light: "/brand/governai-wordmark-light.svg" },
};

const Logo = ({ size = "md", variant = "full", tone = "dark", showTagline = false, className = "" }) => {
  const height = typeof size === "number" ? size : HEIGHTS[size] || HEIGHTS.md;
  const src = (SOURCES[variant] || SOURCES.full)[tone === "light" ? "light" : "dark"];
  const alt = variant === "full" ? "GOVERN.AI by ANTHERA" : "GOVERN.AI";

  const img = (
    <img
      src={src}
      alt={alt}
      style={{ height: `${height}px`, width: "auto" }}
      className={showTagline ? "block" : `block ${className}`}
      data-testid={variant === "icon" ? "logo-icon" : "logo-full"}
      draggable="false"
    />
  );

  if (!showTagline) return img;
  return (
    <div className={`flex flex-col items-center ${className}`}>
      {img}
      <span className="font-mono-brand text-[10px] tracking-[0.3em] uppercase text-[#6FC3F6] mt-3">
        Sovereign Control Plane
      </span>
    </div>
  );
};

export default Logo;
