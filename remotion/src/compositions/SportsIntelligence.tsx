import React from 'react';
import { AbsoluteFill, Sequence, useVideoConfig } from 'remotion';
import { DESIGN_SYSTEM, VideoCompositionProps } from '../theme/designSystem';
import { BroadcastBackdrop } from '../components/BroadcastBackdrop';
import { ProgressBar } from '../components/ProgressBar';
import { KineticSubtitles } from '../components/KineticSubtitles';
import { HookBanner } from '../components/HookBanner';
import { MatchHeader } from '../components/MatchHeader';
import { AnimatedStatBar } from '../components/AnimatedStatBar';
import { BrandOutro } from '../components/BrandOutro';

export const SportsIntelligence: React.FC<VideoCompositionProps> = ({
  hook,
  sport,
  timedSegments,
  keyStats,
  payload,
  platformVariant = 'youtube_shorts',
}) => {
  const { fps, durationInFrames } = useVideoConfig();
  const match = payload?.match || {};
  const pred = match.prediction || {};
  const implied = match.implied_probabilities || {};
  const isTikTok = platformVariant === 'tiktok';
  const outroStart = Math.max(fps * 4, durationInFrames - Math.round(fps * 4.5));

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
        <HookBanner hook={hook} badge="MATCH INTELLIGENCE" />

        <Sequence from={Math.round(fps * 0.6)} layout="none">
          <MatchHeader
            homeTeam={match.home_team || 'Home'}
            awayTeam={match.away_team || 'Away'}
            homeLogo={match.home_logo}
            awayLogo={match.away_logo}
            league={match.league || 'Featured League'}
          />
        </Sequence>

        <Sequence from={Math.round(fps * 2.2)} durationInFrames={outroStart - Math.round(fps * 2.2)} layout="none">
          <div
            style={{
              backgroundColor: DESIGN_SYSTEM.colors.bgCard,
              border: `1px solid ${DESIGN_SYSTEM.colors.bgCardBorder}`,
              borderRadius: 28,
              padding: '28px 30px',
              display: 'flex',
              flexDirection: 'column',
              gap: 22,
            }}
          >
            {!isTikTok && pred.winner_confidence ? (
              <AnimatedStatBar
                label="Predwit Model Confidence"
                valueText={`${pred.winner_confidence}%`}
                percent={Number(pred.winner_confidence)}
                delayFrames={6}
                accent
              />
            ) : null}
            {!isTikTok && implied.home_pct ? (
              <AnimatedStatBar
                label="Market Implied Home"
                valueText={`${implied.home_pct}%`}
                percent={Number(implied.home_pct)}
                delayFrames={16}
                accent={false}
              />
            ) : null}
            {keyStats.slice(0, 3).map((st, idx) => {
              const rawNum = parseFloat(st.value);
              const pct = st.value.includes('%') ? rawNum : Math.min(96, Math.max(28, (rawNum || 3) * 14));
              return (
                <AnimatedStatBar
                  key={idx}
                  label={st.label}
                  valueText={st.value}
                  percent={pct}
                  delayFrames={12 + idx * 10}
                  accent={Boolean(st.accent)}
                />
              );
            })}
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
