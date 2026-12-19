import React from 'react';
import { spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { DESIGN_SYSTEM } from '../theme/designSystem';

export const HookBanner: React.FC<{ hook: string; badge?: string }> = ({ hook, badge = 'DATA BRIEF' }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 14, stiffness: 130 } });

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        gap: 14,
        transform: `translateY(${(1 - enter) * 28}px)`,
        opacity: enter,
      }}
    >
      <div
        style={{
          alignSelf: 'flex-start',
          backgroundColor: DESIGN_SYSTEM.colors.accentDim,
          border: `1px solid ${DESIGN_SYSTEM.colors.accent}`,
          color: DESIGN_SYSTEM.colors.accent,
          fontSize: 20,
          fontWeight: 800,
          letterSpacing: 2,
          padding: '6px 16px',
          borderRadius: 99,
          textTransform: 'uppercase',
        }}
      >
        {badge}
      </div>
      <h1
        style={{
          margin: 0,
          color: DESIGN_SYSTEM.colors.textPrimary,
          fontSize: 52,
          fontWeight: 900,
          lineHeight: 1.15,
          letterSpacing: -0.5,
        }}
      >
        {hook}
      </h1>
    </div>
  );
};
