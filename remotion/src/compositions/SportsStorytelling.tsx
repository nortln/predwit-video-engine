import React from 'react';
import { AbsoluteFill, Sequence, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { DESIGN_SYSTEM, VideoCompositionProps } from '../theme/designSystem';
import { BroadcastBackdrop } from '../components/BroadcastBackdrop';
import { ProgressBar } from '../components/ProgressBar';
import { KineticSubtitles } from '../components/KineticSubtitles';
import { HookBanner } from '../components/HookBanner';
import { MatchHeader } from '../components/MatchHeader';
import { BrandOutro } from '../components/BrandOutro';

export const SportsStorytelling: React.FC<VideoCompositionProps> = ({
  hook,
  sport,
  timedSegments,
  keyStats,
  payload,
  platformVariant = 'youtube_shorts',
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const match = payload?.match || {};
  const conclusion = match?.prediction?.conclusion || '';
  const isTikTok = platformVariant === 'tiktok';
  const outroStart = Math.max(fps * 4, durationInFrames - Math.round(fps * 4.5));
  const reveal = spring({ frame: Math.max(0, frame - 24), fps, config: { damping: 16, stiffness: 100 } });

  return (
    <AbsoluteFill>
      <BroadcastBackdrop sport={sport} />
      <ProgressBar />

      <div
        style={{
          position: 'absolute',
          top: DESIGN_SYSTEM.safeZone.top,
          left: DESIGN_SYSTEM.safeZone.left,
          right: DESIGN_SYSTEM.safeZone.left,
          display: 'flex',
          flexDirection: 'column',
          gap: 28,
        }}
      >
        <HookBanner hook={hook} badge="MATCH STORYLINE" />

        <MatchHeader
          homeTeam={match.home_team || 'Home'}
          awayTeam={match.away_team || 'Away'}
          homeLogo={match.home_logo}
          awayLogo={match.away_logo}
          league={match.league || 'Featured League'}
        />

        <Sequence from={Math.round(fps * 1.4)} durationInFrames={outroStart - Math.round(fps * 1.4)} layout="none">
          <div
            style={{
              backgroundColor: DESIGN_SYSTEM.colors.bgCard,
              border: `1px solid ${DESIGN_SYSTEM.colors.bgCardBorder}`,
              borderRadius: 28,
              padding: '30px',
              display: 'flex',
              flexDirection: 'column',
              gap: 20,
              opacity: reveal,
            }}
          >
            <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap' }}>
              {keyStats.slice(0, 3).map((st, idx) => (
                <div
                  key={idx}
                  style={{
                    flex: '1 1 220px',
                    backgroundColor: 'rgba(255,255,255,0.04)',
                    borderRadius: 18,
                    padding: '18px 20px',
                    border: `1px solid ${st.accent ? DESIGN_SYSTEM.colors.accent : DESIGN_SYSTEM.colors.bgCardBorder}`,
                  }}
                >
                  <div style={{ color: DESIGN_SYSTEM.colors.textSecondary, fontSize: 20, fontWeight: 600 }}>
                    {st.label}
                  </div>
                  <div style={{ color: DESIGN_SYSTEM.colors.textPrimary, fontSize: 34, fontWeight: 900, marginTop: 6 }}>
                    {st.value}
                  </div>
                </div>
              ))}
            </div>
            {conclusion && (
              <p style={{ margin: 0, color: DESIGN_SYSTEM.colors.textSecondary, fontSize: 26, lineHeight: 1.45 }}>
                {conclusion.slice(0, 200)}
              </p>
            )}
          </div>
        </Sequence>

        <Sequence from={outroStart} layout="none">
          <BrandOutro showDomain={!isTikTok} />
        </Sequence>
      </div>

      <KineticSubtitles segments={timedSegments} />
    </AbsoluteFill>
  );
};
