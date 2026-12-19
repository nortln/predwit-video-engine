import React from 'react';
import { interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { DESIGN_SYSTEM } from '../theme/designSystem';

export const AnimatedStatBar: React.FC<{
  label: string;
  valueText: string;
  percent: number;
  delayFrames?: number;
  accent?: boolean;
}> = ({ label, valueText, percent, delayFrames = 10, accent = true }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const prog = spring({
    frame: Math.max(0, frame - delayFrames),
    fps,
    config: { damping: 18, stiffness: 90 },
  });
  const clamped = Math.min(100, Math.max(5, percent));
  const widthPct = interpolate(prog, [0, 1], [0, clamped]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline' }}>
        <span style={{ color: DESIGN_SYSTEM.colors.textSecondary, fontSize: 26, fontWeight: 600 }}>
          {label}
        </span>
        <span
          style={{
            color: accent ? DESIGN_SYSTEM.colors.accent : DESIGN_SYSTEM.colors.textPrimary,
            fontSize: 32,
            fontWeight: 800,
          }}
        >
          {valueText}
        </span>
      </div>
      <div
        style={{
          height: 16,
          borderRadius: 99,
          backgroundColor: 'rgba(255,255,255,0.08)',
          overflow: 'hidden',
        }}
      >
        <div
          style={{
            width: `${widthPct}%`,
            height: '100%',
            borderRadius: 99,
            background: accent
              ? `linear-gradient(90deg, ${DESIGN_SYSTEM.colors.accent}, ${DESIGN_SYSTEM.colors.secondaryAccent})`
              : 'rgba(255,255,255,0.55)',
          }}
        />
      </div>
    </div>
  );
};
