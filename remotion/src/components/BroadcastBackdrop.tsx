import React from 'react';
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import { DESIGN_SYSTEM } from '../theme/designSystem';

export const BroadcastBackdrop: React.FC<{ sport?: string }> = ({ sport }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const drift = interpolate(frame, [0, durationInFrames], [0, -80]);

  return (
    <AbsoluteFill
      style={{
        background: `radial-gradient(circle at 50% 18%, rgba(0,230,118,0.14) 0%, ${DESIGN_SYSTEM.colors.bgPrimary} 58%)`,
        overflow: 'hidden',
        fontFamily: DESIGN_SYSTEM.typography.fontFamily,
      }}
    >
      {/* Subtle animated broadcast grid */}
      <svg
        width="1080"
        height="1920"
        style={{ position: 'absolute', inset: 0, opacity: 0.08, transform: `translateY(${drift}px)` }}
      >
        <defs>
          <pattern id="grid" width="72" height="72" patternUnits="userSpaceOnUse">
            <path d="M 72 0 L 0 0 0 72" fill="none" stroke="#FFFFFF" strokeWidth="1" />
          </pattern>
        </defs>
        <rect width="1080" height="2100" fill="url(#grid)" />
      </svg>

      {/* Top Brand Bar */}
      <div
        style={{
          position: 'absolute',
          top: 52,
          left: DESIGN_SYSTEM.safeZone.left,
          right: DESIGN_SYSTEM.safeZone.left,
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
          <div
            style={{
              width: 14,
              height: 14,
              borderRadius: 99,
              backgroundColor: DESIGN_SYSTEM.colors.accent,
              boxShadow: `0 0 18px ${DESIGN_SYSTEM.colors.accent}`,
            }}
          />
          <span
            style={{
              color: DESIGN_SYSTEM.colors.textPrimary,
              fontSize: 28,
              fontWeight: 800,
              letterSpacing: 3,
            }}
          >
            PREDWIT
          </span>
          <span
            style={{
              color: DESIGN_SYSTEM.colors.accent,
              fontSize: 20,
              fontWeight: 700,
              backgroundColor: DESIGN_SYSTEM.colors.accentDim,
              padding: '4px 12px',
              borderRadius: 8,
              letterSpacing: 1.5,
            }}
          >
            SPORTS INTEL
          </span>
        </div>
        {sport && (
          <span
            style={{
              color: DESIGN_SYSTEM.colors.textSecondary,
              fontSize: 20,
              fontWeight: 700,
              textTransform: 'uppercase',
              letterSpacing: 2,
            }}
          >
            {sport}
          </span>
        )}
      </div>
    </AbsoluteFill>
  );
};
