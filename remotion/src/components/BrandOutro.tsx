import React from 'react';
import { spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { DESIGN_SYSTEM } from '../theme/designSystem';

export const BrandOutro: React.FC<{ subtitle?: string; showDomain?: boolean }> = ({
  subtitle = 'Data-first sports intelligence. Follow for daily breakdowns.',
  showDomain = true,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame, fps, config: { damping: 16, stiffness: 100 } });

  return (
    <div
      style={{
        backgroundColor: DESIGN_SYSTEM.colors.bgCard,
        border: `1.5px solid ${DESIGN_SYSTEM.colors.accent}`,
        borderRadius: 28,
        padding: '36px 32px',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        gap: 14,
        transform: `scale(${0.92 + 0.08 * s})`,
        opacity: s,
        boxShadow: `0 0 40px ${DESIGN_SYSTEM.colors.accentDim}`,
      }}
    >
      <div style={{ color: DESIGN_SYSTEM.colors.accent, fontSize: 38, fontWeight: 900, letterSpacing: 4 }}>
        PREDWIT
      </div>
      <div
        style={{
          color: DESIGN_SYSTEM.colors.textSecondary,
          fontSize: 26,
          fontWeight: 600,
          textAlign: 'center',
          lineHeight: 1.35,
        }}
      >
        {subtitle}
      </div>
      {showDomain && (
        <div style={{ color: DESIGN_SYSTEM.colors.textMuted, fontSize: 20, fontWeight: 600 }}>
          predwit.com
        </div>
      )}
    </div>
  );
};
