"use client";
import { useEffect } from "react";

export default function ConsoleFilter() {
  useEffect(() => {
    if (typeof window === "undefined") return;

    const originalWarn = console.warn;
    const originalError = console.error;
    
    // Override console.warn
    console.warn = (...args) => {
      const msg = typeof args[0] === 'string' ? args[0] : args.join(" ");
      if (
        msg.includes("width(-1)") || 
        msg.includes("height(-1)") ||
        msg.includes("THREE.") ||
        msg.includes("PCFSoftShadowMap") ||
        msg.includes("deprecated")
      ) {
        return; // Silently drop the warning
      }
      originalWarn(...args);
    };

    // Override console.error
    console.error = (...args) => {
      const msg = typeof args[0] === 'string' ? args[0] : args.join(" ");
      if (
        msg.includes("width(-1)") || 
        msg.includes("height(-1)") ||
        msg.includes("THREE.")
      ) {
        return; // Silently drop the error
      }
      originalError(...args);
    };
  }, []);
  
  return null;
}
