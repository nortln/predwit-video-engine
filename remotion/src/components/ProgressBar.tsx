import React from 'react';
import { useCurrentFrame, useVideoConfig } from 'remotion';
import { DESIGN_SYSTEM } from '../theme/designSystem';

export const ProgressBar: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const pct = Math.min(100, Math.max(0, (frame / Math.max(1, durationInFrames - 1)) * 100));

  return (
    <div
      style={{
        position: 'absolute',
        top: 0,
        left: 0,
        right: 0,
        height: 8,
        backgroundColor: 'rgba(255,255,255,0.08)',
        zIndex: 50,
      }}
    >
      <div
        style={{
          width: `${pct}%`,
          height: '100%',
          background: `linear-gradient(90deg, ${DESIGN_SYSTEM.colors.accent}, ${DESIGN_SYSTEM.colors.secondaryAccent})`,
          boxShadow: `0 0 16px ${DESIGN_SYSTEM.colors.accentGlow}`,
        }}
      />
    </div>
  );
};
