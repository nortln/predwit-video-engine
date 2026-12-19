import React from 'react';
import { Img, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { DESIGN_SYSTEM } from '../theme/designSystem';

const TeamBadge: React.FC<{ name: string; logo?: string }> = ({ name, logo }) => {
  const initials = name
    .split(' ')
    .slice(0, 2)
    .map((w) => w[0] || '')
    .join('')
    .toUpperCase();

  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', width: 280, gap: 14 }}>
      <div
        style={{
          width: 132,
          height: 132,
          borderRadius: 32,
          backgroundColor: 'rgba(255,255,255,0.06)',
          border: `1.5px solid ${DESIGN_SYSTEM.colors.bgCardBorder}`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          overflow: 'hidden',
          padding: 16,
        }}
      >
        {logo ? (
          <Img src={logo} style={{ width: '100%', height: '100%', objectFit: 'contain' }} />
        ) : (
          <span style={{ color: DESIGN_SYSTEM.colors.accent, fontSize: 42, fontWeight: 900 }}>
            {initials}
          </span>
        )}
      </div>
      <span
        style={{
          color: DESIGN_SYSTEM.colors.textPrimary,
          fontSize: 30,
          fontWeight: 800,
          textAlign: 'center',
          lineHeight: 1.2,
        }}
      >
        {name}
      </span>
    </div>
  );
};

export const MatchHeader: React.FC<{
  homeTeam: string;
  awayTeam: string;
  homeLogo?: string;
  awayLogo?: string;
  league: string;
}> = ({ homeTeam, awayTeam, homeLogo, awayLogo, league }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const scale = spring({ frame, fps, config: { damping: 16, stiffness: 120 } });

  return (
    <div
      style={{
        backgroundColor: DESIGN_SYSTEM.colors.bgCard,
        border: `1px solid ${DESIGN_SYSTEM.colors.bgCardBorder}`,
        borderRadius: 28,
        padding: '28px 24px',
        transform: `scale(${0.92 + 0.08 * scale})`,
        opacity: scale,
      }}
    >
      <div
        style={{
          textAlign: 'center',
          color: DESIGN_SYSTEM.colors.accent,
          fontSize: 22,
          fontWeight: 700,
          letterSpacing: 2,
          textTransform: 'uppercase',
          marginBottom: 22,
        }}
      >
        {league}
      </div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <TeamBadge name={homeTeam} logo={homeLogo} />
        <div
          style={{
            color: DESIGN_SYSTEM.colors.textSecondary,
            fontSize: 32,
            fontWeight: 900,
            padding: '10px 18px',
            borderRadius: 14,
            backgroundColor: 'rgba(255,255,255,0.05)',
          }}
        >
          VS
        </div>
        <TeamBadge name={awayTeam} logo={awayLogo} />
      </div>
    </div>
  );
};
